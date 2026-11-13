"""金币质感目验截图——静止帧（speed=8 准静止）多距离多场景，不暂停（pausefx 压暗会骗目验）
v340 二轮：定位跳过 sup 币（近景目验普通币 0.22 新尺寸）；sup=true 的 next 顺延到下一枚
跑法：python3 -I prw_coins_look.py；产物 artifacts/coins-look-*.png
"""
import time
from playwright.sync_api import sync_playwright

TS = int(time.time())
DIST = [("near", 14), ("mid", 45)]
SCENES = [("fu-dao", 150), ("ju-shu", 3500), ("rong-yan", 5500)]

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto(f"http://localhost:3120/index.html?s=1&v={TS}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride.coins", timeout=60000)
    page.wait_for_timeout(2500)
    for sname, sbase in SCENES:
        for tag, d in DIST:
            page.evaluate(f"""() => {{
              window.ride.setS({sbase});
              const r = window.ride.coins();
              const nx = r.next && r.next.sup ? {{ s: r.nextSup.s + 9, off: r.nextSup.off }} : r.next;   // next 撞上 sup 币则取 sup 后 9m 的串内下一枚（近似对齐串道）
              const st = window.ride._dbg.state;
              st.auto = false; st.paused = false; st.latVel = 0; st.lat = nx.off * 0.85; st.targetSpeed = 8; st.speed = 8;
              window.ride.setS(nx.s - {d}); }}""")
            page.wait_for_timeout(400)
            path = f"artifacts/coins-look-{sname}-{tag}.png"
            page.screenshot(path=path)
            print("SHOT", path)
    browser.close()
