"""pov-ride-world v475 野生鹦鹉迎面近景截图（跑法 python3 -I prw_v475_parrot_shot.py）
 协议（v465 断言 16 先例）：petReset+setS+pet.tick 直驱一帧全同步链——padSync 只驱车辆物理不跑 petTick（3 帧实锤）；
 rAF 真帧在跑 camS 自动前进=lat 拉偏防撞（|lat-off|>2.2 不吃骑过窗）保展示窗持续 ~13s 到锚出窗。
 自检图纪律：只落盘贴路径，不 open。
"""
import atexit
import os
import subprocess
import time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shots")
os.makedirs(OUT, exist_ok=True)
PORT = 8162
srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", HERE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(srv.terminate)
time.sleep(0.8)
if srv.poll() is not None: raise SystemExit("http.server 启动失败（端口被占）——先查占用再重跑")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    page = browser.new_context(viewport={"width": 1280, "height": 800}).new_page()
    page.goto(f"http://127.0.0.1:{PORT}/index.html?nogate=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(1200)
    snap = page.evaluate("""(() => {
      const d = window.ride._dbg;
      let anchor = null;
      for (let i = 0; i < 1200; i++) { const o = d.pet.of(i); if (o && o.kind === 'parrot' && Math.abs(o.off) < 2.1 && o.s > 1000) { anchor = o; break; } }
      if (!anchor) return { err: 'no-anchor' };
      d.ci.petReset();
      window.ride.setS(anchor.s - 4);
      d.state.lat = 0.5; d.state.latVel = 0;   // 偏出骑过窗（|0.5−off|=2.48>2.2）=展示不被撞收；4m>3m 纵窗同不撞
      d.ci.pet.tick(1/60);   // petTick 直驱一帧=野生展示启动（vis+迎面+微晃）
      d.state.paused = true;   // 冻结主循环=rAF 真帧不再骑走，展示位定格给截图（渲染照常跑）
      document.querySelector('#pausefx').style.display = 'none';   // 暂停黑幕藏掉=画面干净（截图后不恢复，页面即弃）
      return { s: anchor.s, off: anchor.off, wild: d.pet.wild, st: d.pet.st };
    })()""")
    print('snap:', snap)
    assert snap.get('wild') and snap['wild']['vis'] and snap['wild']['k'] == 'parrot', f'野生展示未触发: {snap}'
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, "v475-parrot-wild.png"))
    print('-> shots/v475-parrot-wild.png')
    browser.close()
