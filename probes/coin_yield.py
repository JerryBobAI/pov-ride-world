# 金币产出实测（非断言探针=测量工具；SPEC 10.239）
# 用法：python3 probes/coin_yield.py   （约 6.5 分钟；60/120/180s 三组自动骑）
# 口径：coinTotal（总库）=解锁真实口径（掉落不清零、轮盘入场不扣币）；速率 ≈3 币/s（180s 后期气球密可达 4.7/s）
import threading, os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Q(SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), Q); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://localhost:{srv.server_port}/index.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    for dur in (60, 120, 180):
        ctx = b.new_context(viewport={"width": 844, "height": 390})
        pg = ctx.new_page()
        pg.goto(URL + '?nogate=1', wait_until='domcontentloaded')
        pg.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.ci", timeout=60000)
        pg.wait_for_timeout(300)
        pg.evaluate("()=>{ window.ride._dbg.state.auto = true; challenge.arm && challenge.arm(); }")   # state 是 let 块内声明不上 window，走 _dbg.state（SPEC 10.239 坑）
        pg.wait_for_timeout(dur * 1000)
        st = pg.evaluate("""()=>({
          run: document.getElementById('coinN').textContent,   // elCoinN 是 JS 变量名，DOM id=coinN
          bank: (localStorage.getItem('pov.coins')||'0'),
        })""")
        print(f'{dur}s: 本局分 {st["run"]} | 总库 {st["bank"]} 币', flush=True)
        ctx.close()
    b.close()
srv.shutdown()
