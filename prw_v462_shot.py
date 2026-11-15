"""pov-ride-world v462 选种器 UI 自检——调试面板「宠物」行+选种器行两态截图（跑法 python3 -I prw_v462_shot.py，指 8159 worktree 服务）
 自检图纪律：只落盘贴路径，不 open。"""
import os
import time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shots")
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    pg.goto(f"http://127.0.0.1:8159/index.html?nogate=1&stats=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pg.wait_for_timeout(2500)
    pg.screenshot(path=os.path.join(OUT, "v462-picker.png"))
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
