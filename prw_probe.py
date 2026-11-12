"""pov-ride-world 五项修复探针（TDD 红→绿）
1. 键盘加速水滴方向（ArrowUp 应向上 = knobY.tgt 负）
2. 自动巡航常驻左右轮盘（无输入 pad 仍 on）
3. 手动档上限 360（targetSpeed 可到 100 m/s 不被压回 83.33）
4. 进游戏默认平稳态（state.gentle === true）
5. 左上场景名区排版几何（title/biome/biomeSub 实测 rect）
"""
import json, sys, time
from playwright.sync_api import sync_playwright

URL = "http://localhost:3120/index.html?s=1&v=%d" % int(time.time())
results = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(3000)  # 等场景建完+进场序列

    dbg = "window.ride._dbg"

    # ---- 5: 排版几何（先量，不受交互影响）----
    rects = page.evaluate("""() => {
      const g = id => { const r = document.getElementById(id).getBoundingClientRect();
        return {top: +r.top.toFixed(1), bottom: +r.bottom.toFixed(1), left: +r.left.toFixed(1), right: +r.right.toFixed(1), h: +r.height.toFixed(1)}; };
      return {title: g('title'), biome: g('biome'), biomeWrap: g('biomeWrap'), biomeSub: g('biomeSub')};
    }""")
    gap_t = rects["biome"]["top"] - rects["title"]["bottom"]        # 标题→场景名
    gap_s = rects["biomeSub"]["top"] - rects["biome"]["bottom"]     # 场景名→小字
    check("5a 排版几何测量", True, json.dumps(rects, ensure_ascii=False) + f" gap_title={gap_t} gap_sub={gap_s}")

    # ---- 4: 默认平稳态 ----
    gentle = page.evaluate(f"{dbg}.state.gentle")
    auto0 = page.evaluate(f"{dbg}.state.auto")
    check("4 默认平稳态", gentle is True, f"gentle={gentle} (auto 初始={auto0})")

    # ---- 2: 自动巡航常驻轮盘（不派发任何键）----
    page.evaluate(f"""() => {{ {dbg}.keys['ArrowUp'] = false; {dbg}.keys['ArrowDown'] = false;
      {dbg}.keys['ArrowLeft'] = false; {dbg}.keys['ArrowRight'] = false;
      for (let i = 0; i < 30; i++) {dbg}.padSync(1/60); }}""")
    on_sp = page.evaluate("document.getElementById('speedPad').classList.contains('on')")
    on_st = page.evaluate("document.getElementById('steerPad').classList.contains('on')")
    check("2 自动巡航常驻双轮盘", on_sp and on_st, f"speedPad.on={on_sp} steerPad.on={on_st}")

    # 2b: 常驻时速度滑块映射 targetSpeed（高=上=负）
    tgt_low = page.evaluate(f"""() => {{
      {dbg}.state.targetSpeed = 60/3.6; for (let i=0;i<30;i++) {dbg}.padSync(1/60); return {dbg}.knobY.tgt; }}""")
    tgt_high = page.evaluate(f"""() => {{
      {dbg}.state.targetSpeed = 360/3.6; for (let i=0;i<30;i++) {dbg}.padSync(1/60); return {dbg}.knobY.tgt; }}""")
    check("2b 常驻速度映射(60=下+/360=上-)", tgt_low > 0 and tgt_high < 0,
          f"tgt@60={tgt_low:.1f} tgt@360={tgt_high:.1f}")

    # ---- 1: 键盘速度轴方向（手动驾驶）----
    page.evaluate(f"""() => {{
      {dbg}.state.auto = false; {dbg}.keys['ArrowUp'] = true;
      for (let i = 0; i < 30; i++) {dbg}.padSync(1/60); }}""")
    tgt_up = page.evaluate(f"() => {{ const t = {dbg}.knobY.tgt; return t; }}")
    page.evaluate(f"""() => {{
      {dbg}.keys['ArrowUp'] = false; {dbg}.keys['ArrowDown'] = true;
      for (let i = 0; i < 30; i++) {dbg}.padSync(1/60); }}""")
    tgt_dn = page.evaluate(f"() => {{ const t = {dbg}.knobY.tgt; return t; }}")
    check("1 键盘↑=水滴向上(负)/↓=向下(正)", tgt_up < 0 and tgt_dn > 0,
          f"ArrowUp tgt={tgt_up:.1f} ArrowDown tgt={tgt_dn:.1f} (KNOB_MAX=±37)")
    # 对照：转向轴应保持正确（latVel 负=画面右 → 滑块向右=正；映射只看车态）
    page.evaluate(f"""() => {{
      {dbg}.keys['ArrowDown'] = false; {dbg}.keys['ArrowRight'] = true;
      {dbg}.state.latVel = -5; for (let i = 0; i < 30; i++) {dbg}.padSync(1/60); }}""")
    tgt_r = page.evaluate(f"() => {dbg}.knobX.tgt")
    check("1b 对照转向轴不回归(画面右=滑块右=正)", tgt_r > 0, f"latVel=-5 tgt={tgt_r:.1f}")
    page.evaluate(f"{dbg}.keys['ArrowRight'] = false; {dbg}.state.latVel = 0")

    # ---- 3: 手动档上限 360（wheel 事件路径，不依赖 rAF；实测 deltaY 正=加速）----
    max_ts = page.evaluate(f"""() => {{
      {dbg}.state.auto = false; {dbg}.state.targetSpeed = 20;
      for (let i = 0; i < 40; i++) dispatchEvent(new WheelEvent('wheel', {{deltaY: 100}}));
      return {dbg}.state.targetSpeed; }}""")
    check("3 手动档可到 360km/h", max_ts > 99, f"targetSpeed 上限实测={max_ts:.2f} m/s (= {max_ts*3.6:.0f} km/h, 旧限 83.33)")

    # ---- 8: 自动走线映射（lat 变化 → 转向滑块偏移）----
    walk = page.evaluate(f"""() => {{
      {dbg}.state.auto = true; {dbg}.state.yawTarget = 0; {dbg}.state.lat = 0;
      for (let i = 0; i < 10; i++) {{ {dbg}.padSync(1/60); }}          // 基线帧
      const t0 = {dbg}.knobX.tgt;
      for (let i = 0; i < 20; i++) {{ {dbg}.state.lat += 0.15; {dbg}.padSync(1/60); }}   // 模拟左弯走线 lat 匀速增
      return {{t0, t1: {dbg}.knobX.tgt}}; }}""")
    check("8 自动走线→转向滑块响应", abs(walk["t0"]) < 1 and walk["t1"] < -3,
          f"lat 静止 tgt={walk['t0']:.1f} → 走线中 tgt={walk['t1']:.1f} (负=滑块向左=弯内)")

    # ---- 9: 箭头呼吸 + 点按脉冲 ----
    br = page.evaluate(f"""() => {{
      {dbg}.state.auto = false; {dbg}.state.latVel = -5; {dbg}.keys['ArrowRight'] = true;   // latVel 负=画面右 → 滑块正 → 右箭头亮（车态正=画面左的取反语义）
      for (let i = 0; i < 60; i++) {dbg}.padSync(1/60);   // 软弹簧预热 1s：cur 到位 rR>0
      const rt = document.querySelector('#steerPad .rt');
      const c1 = rt.style.color, lit = rt.classList.contains('lit');
      for (let i = 0; i < 25; i++) {dbg}.padSync(1/60);   // 0.42s 相位差（周期 0.9-2.4s）呼吸应波动
      const c2 = rt.style.color;
      const lf = document.querySelector('#steerPad .lf');
      return {{c1, c2, lit, lfOff: lf.style.color}}; }}""")
    check("9a 长按呼吸(右侧亮+相位波动)", br["lit"] and br["c1"] and br["c1"] != br["c2"] and not br["lfOff"],
          f"lit={br['lit']} c1={br['c1']} c2={br['c2']} 左侧熄灭={not br['lfOff']}")
    tap = page.evaluate(f"""() => {{
      {dbg}.keys['ArrowRight'] = false; {dbg}.state.latVel = 0;
      {dbg}.keys['ArrowUp'] = true;
      for (let i = 0; i < 8; i++) {dbg}.padSync(1/60);   // hold≈0.13s 短输入
      {dbg}.keys['ArrowUp'] = false;
      for (let i = 0; i < 2; i++) {dbg}.padSync(1/60);
      const up = document.querySelector('#speedPad .up');
      return {{tap: up.classList.contains('tap'), lit: up.classList.contains('lit'), color: up.style.color}}; }}""")
    check("9b 点按单脉冲余韵", tap["tap"] and not tap["lit"] and not tap["color"],
          f"up.tap={tap['tap']} lit 已灭={not tap['lit']} color 清空={not tap['color']}")

    # ---- 7: 右箭头 path 对称 ----
    paths = page.evaluate("""() => [
      document.querySelector('#steerPad .lf path').getAttribute('d'),
      document.querySelector('#steerPad .rt path').getAttribute('d')]""")
    check("7 左右箭头镜像对称", paths[1] == "M9 18l6-6-6-6", f"lf={paths[0]} rt={paths[1]}")

    # ---- 6: toast 三处 ----
    t1 = page.evaluate(f"""() => {{
      const before = {dbg}.state.auto;
      dispatchEvent(new KeyboardEvent('keydown', {{code: 'KeyD'}}));
      const el = document.getElementById('toast');
      return {{on: el.classList.contains('on'), text: el.textContent, after: {dbg}.state.auto, before}}; }}""")
    expect = "自动巡航" if t1["after"] else "手动驾驶"   # 断言联动翻转（前置测试留下的 auto 态不定）
    t1b = page.evaluate("""() => new Promise(res => setTimeout(() =>
      res(document.getElementById('toast').classList.contains('on')), 1700))""")
    check("6a D 切换 toast 出现并自灭", t1["on"] and expect in t1["text"] and t1["after"] != t1["before"] and not t1b,
          f"on={t1['on']} text={t1['text']!r} 翻转 {t1['before']}→{t1['after']} 1.7s后熄灭={not t1b}")
    t2 = page.evaluate("""() => {
      dispatchEvent(new KeyboardEvent('keydown', {code: 'KeyD'}));
      dispatchEvent(new KeyboardEvent('keydown', {code: 'KeyB'}));
      return document.getElementById('toast').textContent; }""")
    check("6b B 平稳 toast", "平稳模式" in t2, f"text={t2!r}")
    page.evaluate(f"{dbg}.state.gentle = true")   # 复位默认平稳（B 测试翻转了）
    t3 = page.evaluate("""() => {
      document.querySelector('#infBtn').click();
      const el = document.getElementById('toast');
      return {text: el.textContent, inf: window.ride._dbg}; }""")
    t3inf = page.evaluate("() => document.getElementById('toast').textContent")
    check("6c ♾️ 无限 toast", "无限" in t3inf, f"text={t3inf!r}")
    page.evaluate("""() => { document.querySelector('#infBtn').click(); }""")   # 退出 inf 复原手写集

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n==== {len(results)-len(fails)}/{len(results)} PASS ====")
sys.exit(1 if fails else 0)
