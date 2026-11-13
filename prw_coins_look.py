"""金币质感目验截图——静止帧（speed=8 准静止）多距离，不暂停（pausefx 压暗会骗目验）
v342 三轮：blip/piano 两类段对照（piano 段=音符币 ♪ 近景目验）；段中央 s 由 ride.coinTones() 探针口给出
跑法：python3 -I prw_coins_look.py；产物 artifacts/coins-look-*.png
"""
import time
from playwright.sync_api import sync_playwright

TS = int(time.time())
DIST = [("near", 14), ("mid", 45)]

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto(f"http://localhost:3120/index.html?s=1&v={TS}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride.coins", timeout=60000)
    page.wait_for_timeout(2500)
    tones = page.evaluate("window.ride.coinTones()")
    for tname, key in [("blip", "ib"), ("piano", "ip")]:
        sbase = tones[key]
        for tag, d in DIST:
            page.evaluate(f"""() => {{
              window.ride.setS({sbase});
              const r = window.ride.coins();
              const nx = r.next && r.next.sup ? {{ s: r.nextSup.s + 9, off: r.nextSup.off }} : r.next;   // next 撞上 sup 币则取 sup 后 9m 的串内下一枚（近似对齐串道）
              const st = window.ride._dbg.state;
              st.auto = false; st.paused = false; st.latVel = 0; st.lat = nx.off * 0.85; st.targetSpeed = 8; st.speed = 8;
              window.ride.setS(nx.s - {d}); }}""")
            page.wait_for_timeout(400)
            path = f"artifacts/coins-look-{tname}-{tag}.png"
            page.screenshot(path=path)
            print("SHOT", path)
    # 炸弹黑球近景（红光脉动+悬空浮动目验）
    nb = page.evaluate("window.ride.coins().nextBomb")
    page.evaluate(f"""() => {{
      const st = window.ride._dbg.state;
      st.auto = false; st.paused = false; st.latVel = 0; st.lat = {nb['off']}; st.targetSpeed = 8; st.speed = 8;
      window.ride.setS({nb['s']} - 10); }}""")
    page.wait_for_timeout(400)
    page.screenshot(path="artifacts/coins-look-bomb.png")
    print("SHOT artifacts/coins-look-bomb.png")
    browser.close()
