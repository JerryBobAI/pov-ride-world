"""pov-ride-world v462 选种器 UI 自检——调试面板「宠物」行+选种器行两态截图（跑法 python3 -I prw_v462_shot.py，自带 127.0.0.1:8156 回环临时服务 serve 本 worktree）
 自检图纪律：只落盘贴路径，不 open。
 v465 审查修复：原版裸连外部 8159（不自起服务+无版本指纹断言=孤儿/异 worktree 服务占用时静默测错页面，
 8123 教训同类复发）——改同款自起 Popen+atexit+poll 存活预检+指纹 ≥462 断言；首图改名 v462-picker-top.png
 （原两图同名 v462-picker.png 第二张静默覆盖第一张=首态从未落盘）。"""
import atexit
import os
import subprocess
import time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shots")
os.makedirs(OUT, exist_ok=True)
PORT = 8156
srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", HERE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(srv.terminate)
time.sleep(0.8)
if srv.poll() is not None: raise SystemExit("http.server 启动失败（端口被占 EADDRINUSE 静默）——v465 审查修复：存活预检防骑异 docroot 陈旧服务")

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    pg.goto(f"http://127.0.0.1:{PORT}/index.html?nogate=1&stats=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    ver = pg.evaluate("window.__PRW_FACTORY_VER")
    assert ver >= 462, f"版本指纹 {ver} < 462（陈旧页面=测错代码）"
    pg.wait_for_timeout(2500)
    pg.screenshot(path=os.path.join(OUT, "v462-picker-top.png"))
    pg.evaluate("""(() => {
      const rows = [...document.querySelectorAll('.dbgItem')];
      const pet = rows.find(el => el.textContent === '宠物');
      pet.nextElementSibling.scrollIntoView({ block: 'center' });   // 选种器行=宠物 row 下一行
    })()""")
    pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(OUT, "v462-picker.png"))
    pg.evaluate("""(() => { [...document.querySelectorAll('span')].find(el => el.textContent === '朱迪' && el.style.cursor === 'pointer').click(); })()""")
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, "v462-picker-judy.png"))
    ctx.close()
    b.close()
print("done")
