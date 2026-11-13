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
    # 九轮：炸弹贴地光圈远景（~34m 可辨性——黑夜一眼认炸弹的验收距离）
    nb2 = page.evaluate("window.ride.coins().nextBomb")
    page.evaluate(f"""() => {{
      const st = window.ride._dbg.state;
      st.auto = false; st.paused = false; st.latVel = 0; st.lat = {nb2['off']}; st.targetSpeed = 8; st.speed = 8;
      window.ride.setS({nb2['s']} - 40); }}""")
    page.wait_for_timeout(700)   # 40m 起步骑 ~5.6m → 弹点距 ~34m
    page.screenshot(path="artifacts/coins-look-bomb-far.png")
    print("SHOT artifacts/coins-look-bomb-far.png")
    # 十三轮：减速带连续宽度目验（wl=路幅百分比 0.3~1.0 单行带；三档采样=窄/中/宽各一）
    for lo, hi, tag in [(0.0, 0.47, "bump-narrow"), (0.47, 0.73, "bump-mid"), (0.73, 1.01, "bump-wide")]:
        b = None
        for _ in range(16):
            b = page.evaluate("window.ride.traps().nextBump")
            if b is None or lo <= b.get("wl", 0) < hi:
                break
            page.evaluate(f"window.ride.setS({b['s'] + 31})")   # 跳一格（BUMP_STEP=29）换下一带
            page.wait_for_timeout(150)
        if b and lo <= b.get("wl", 0) < hi:
            page.evaluate(f"""() => {{
              const st = window.ride._dbg.state;
              st.auto = false; st.paused = false; st.latVel = 0; st.lat = {b['off']}; st.targetSpeed = 8; st.speed = 8;
              window.ride.setS({b['s']} - 12); }}""")
            page.wait_for_timeout(600)   # 12m 起步骑 ~4.8m → 带距 ~7m 近景（黄黑单行带+宽度档目验）
            path = f"artifacts/coins-look-{tag}.png"
            page.screenshot(path=path)
            print("SHOT", path, f"s={b['s']:.0f} off={b['off']:.1f} wl={b.get('wl'):.2f} p={b.get('p')}")
        else:
            print("SKIP", tag, "16 格内未遇目标宽度档")
    browser.close()
