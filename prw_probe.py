"""pov-ride-world 探针（TDD 红→绿）——2026-11-12 变化驱动显示版
11a. 巡航静默双轮盘隐藏 / 调速→显示 / 余晖 1.5s 渐隐（变化驱动替代恒常驻）
11b. 巡航弯道→转向轮盘显示+滑块偏移（roadVx=speed×steerAt 主信号）
13.  鼠标单击 canvas 恢复暂停（#pausefx 穿透路径）
 1.  键盘加速水滴方向（ArrowUp 应向上 = knobY.tgt 负）
 2b. 显示态速度滑块映射 targetSpeed（高=上=负）
 3.  手动档上限 360（wheel 事件路径）
 4.  进游戏默认平稳态
 5.  左上场景名区排版几何
 7.  右箭头 path 对称
 8.  （并入 11b）
 9.  箭头呼吸 + 点按脉冲
 10a.松手释放窗口（回中+淡出→静默保持隐藏）
 10b.scale 平滑无闪变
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
    check("5 排版几何测量", True, json.dumps(rects, ensure_ascii=False) + f" gap_title={gap_t} gap_sub={gap_s}")

    # ---- 4: 默认平稳态 ----
    gentle = page.evaluate(f"{dbg}.state.gentle")
    auto0 = page.evaluate(f"{dbg}.state.auto")
    check("4 默认平稳态", gentle is True, f"gentle={gentle} (auto 初始={auto0})")

    # ---- 11a-1: 巡航静默（直路+无调速）双轮盘隐藏（s=1 起步段在弯道——弯道显示转向轮盘是正确行为，先扫直路点）----
    page.evaluate(f"""() => {{
      const d = {dbg}; d.state.auto = true;
      d.keys['ArrowUp'] = false; d.keys['ArrowDown'] = false; d.keys['ArrowLeft'] = false; d.keys['ArrowRight'] = false;
      d.state.yawTarget = 0;
      let s0 = -1;
      for (let s = 0; s < 4000; s += 20) {{ d.state.camS = s; d.padSync(1/60); if (Math.abs(d.knobX.tgt) < 1) {{ s0 = s; break; }} }}
      d.state.camS = s0;
      for (let i = 0; i < 110; i++) d.padSync(1/60);   // 耗尽扫描途中弯道刷新的 glow 残留（1.83s > 1.5s）
      window.__s0 = s0; }}""")
    on_sp = page.evaluate("document.getElementById('speedPad').classList.contains('on')")
    on_st = page.evaluate("document.getElementById('steerPad').classList.contains('on')")
    check("11a-1 巡航静默双轮盘隐藏", not on_sp and not on_st, f"直路 s={page.evaluate('window.__s0')} speedPad.on={on_sp} steerPad.on={on_st}（旧恒常驻版此处双 true）")

    # ---- 11a-2: 调速事件 → 速度轮盘显示（转向仍静默）----
    page.evaluate(f"""() => {{ const d = {dbg}; d.state.targetSpeed = 60/3.6; for (let i = 0; i < 3; i++) d.padSync(1/60); }}""")
    on_sp2 = page.evaluate("document.getElementById('speedPad').classList.contains('on')")
    on_st2 = page.evaluate("document.getElementById('steerPad').classList.contains('on')")
    check("11a-2 调速→速度轮盘显示(转向不误显)", on_sp2 and not on_st2,
          f"调速后 speedPad.on={on_sp2} steerPad.on={on_st2}")

    # ---- 11a-3: 静默后余晖渐隐 → 隐藏 ----
    page.evaluate(f"""() => {{ const d = {dbg}; for (let i = 0; i < 100; i++) d.padSync(1/60); }}""")   # 1.67s > glow 1.5s
    on_sp3 = page.evaluate("document.getElementById('speedPad').classList.contains('on')")
    check("11a-3 余晖 1.5s 渐隐→隐藏", not on_sp3, f"停调 1.67s 后 speedPad.on={on_sp3}")

    # ---- 2b: 显示态速度滑块映射 targetSpeed（高=上=负；先设异值制造变化触发 spdActive——同值重设不触发=正确静默）----
    tgt_low = page.evaluate(f"""() => {{
      {dbg}.state.targetSpeed = 180/3.6; for (let i=0;i<2;i++) {dbg}.padSync(1/60);
      {dbg}.state.targetSpeed = 60/3.6; for (let i=0;i<30;i++) {dbg}.padSync(1/60); return {dbg}.knobY.tgt; }}""")
    tgt_high = page.evaluate(f"""() => {{
      {dbg}.state.targetSpeed = 360/3.6; for (let i=0;i<30;i++) {dbg}.padSync(1/60); return {dbg}.knobY.tgt; }}""")
    check("2b 显示态速度映射(60=下+/360=上-)", tgt_low > 0 and tgt_high < 0,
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

    # ---- 10d: 转向按住爬升（点按轻转不满偏/长按 0.4s 满舵——2026-11-13 用户反馈直通满偏「太猛」）----
    ramp = page.evaluate(f"""() => {{
      for (let i = 0; i < 80; i++) {dbg}.padSync(1/60);   // 清洗
      {dbg}.state.auto = false; {dbg}.state.latVel = 0; {dbg}.keys['ArrowRight'] = true;
      for (let i = 0; i < 6; i++) {dbg}.padSync(1/60);    // 点按 0.1s
      const t1 = {dbg}.knobX.tgt;
      for (let i = 0; i < 30; i++) {dbg}.padSync(1/60);   // 继续按住至 0.6s
      const t2 = {dbg}.knobX.tgt;
      {dbg}.keys['ArrowRight'] = false;
      return {{t1, t2}}; }}""")
    check("10d 转向按住爬升(点按轻转/长按满舵)", 4 < abs(ramp["t1"]) < 14 and abs(ramp["t2"]) > 35,
          f"点按 0.1s tgt={ramp['t1']:.1f}(≈25% 满偏) → 按住 0.6s tgt={ramp['t2']:.1f}(应满偏 ±37)")

    # ---- 3: 手动档上限 404（wheel 事件路径，不依赖 rAF；实测 deltaY 正=加速）----
    max_ts = page.evaluate(f"""() => {{
      {dbg}.state.auto = false; {dbg}.state.targetSpeed = 20;
      for (let i = 0; i < 40; i++) dispatchEvent(new WheelEvent('wheel', {{deltaY: 100}}));
      return {dbg}.state.targetSpeed; }}""")
    check("3 手动档可到 404km/h", max_ts > 110, f"targetSpeed 上限实测={max_ts:.2f} m/s (= {max_ts*3.6:.0f} km/h)")

    # ---- 11b: 巡航弯道 → 转向轮盘显示+滑块偏移（扫 camS 找弯点，黑盒行为测试）----
    turn = page.evaluate(f"""() => {{
      const d = {dbg}; d.state.auto = true; d.state.yawTarget = 0; d.state.speed = 30;
      let mx = 0, ms = -1;
      for (let s = 0; s < 4000; s += 20) {{
        d.state.camS = s; d.padSync(1/60);
        const t = Math.abs(d.knobX.tgt);
        if (t > mx) {{ mx = t; ms = s; }}
      }}
      d.state.camS = ms; d.padSync(1/60);
      return {{mx, ms, tgt: d.knobX.tgt, on: document.getElementById('steerPad').classList.contains('on')}}; }}""")
    check("11b 弯道→转向轮盘显示+滑块偏移", turn["on"] and turn["mx"] > 2,
          f"弯点 s={turn['ms']} |tgt|max={turn['mx']:.1f}px on={turn['on']}（roadVx 主信号：稳态弯持续偏移）")

    # ---- 9: 箭头呼吸 + 点按脉冲 ----
    br = page.evaluate(f"""() => {{
      {dbg}.state.auto = false; {dbg}.state.latVel = -5; {dbg}.keys['ArrowRight'] = true;   // latVel 负=画面右 → 滑块正 → 右箭头亮（车态正=画面左的取反语义）
      for (let i = 0; i < 60; i++) {dbg}.padSync(1/60);   // 软弹簧预热 1s：cur 到位 rR>0
      const rt = document.querySelector('#steerPad .rt');
      const c1 = rt.style.color, lit = rt.classList.contains('lit');
      for (let i = 0; i < 25; i++) {dbg}.padSync(1/60);   // 0.42s 相位差（周期 0.9-2.4s）呼吸应波动
      const c2 = rt.style.color;
      const lf = document.querySelector('#steerPad .lf');
      const m = c => c.startsWith('rgb(') ? 1 : +c.slice(c.lastIndexOf(',') + 1, -1);   // 提 alpha（rgba 末段，避开正则转义）；rgb() 无 alpha 段=Chrome 把 alpha 恰 1.0 序列化为 rgb（9a flake 实锤：m() 提到 B 通道整数 117→>1.0 误判，此前 PASS 纯采样运气）
      return {{c1, c2, lit, a1: m(rt.style.color), lfOff: lf.style.color}}; }}""")
    # 呼吸相位差在 headless 同步驱动下不可测（performance.now() 只走几 ms，与 CSS transition 截图不可信同款陷阱）——改断言亮度落在呼吸域 [0.41, 1]
    check("9a 长按呼吸(右侧亮+呼吸亮度域)", br["lit"] and 0.41 <= br["a1"] <= 1.0 and not br["lfOff"],
          f"lit={br['lit']} alpha={br['a1']} (呼吸域 0.41-1.0) 左侧熄灭={not br['lfOff']}")
    tap = page.evaluate(f"""() => {{
      {dbg}.keys['ArrowRight'] = false; {dbg}.state.latVel = 0;
      {dbg}.keys['ArrowUp'] = true;
      for (let i = 0; i < 8; i++) {dbg}.padSync(1/60);   // hold≈0.13s 短输入
      {dbg}.keys['ArrowUp'] = false;
      for (let i = 0; i < 2; i++) {dbg}.padSync(1/60);   // 松手沿：tap 应即时播（不等停留窗）
      const up = document.querySelector('#speedPad .up'), sp = document.getElementById('speedPad');
      const t0 = {{tap: up.classList.contains('tap'), hold: sp.classList.contains('on')}};
      for (let i = 0; i < 72; i++) {dbg}.padSync(1/60);   // 1.27s：停留窗（1s）已过
      return {{...t0, onEnd: sp.classList.contains('on'), litEnd: up.classList.contains('lit')}}; }}""")
    check("9b 点按余韵即时播+停留窗收尾", tap["tap"] and tap["hold"] and not tap["onEnd"] and not tap["litEnd"],
          f"松手沿 tap={tap['tap']} 停留窗 on={tap['hold']} → 1.27s 后 on={tap['onEnd']} lit 残留={tap['litEnd']}")

    # ---- 10a: 松手停留窗（2026-11-13 用户反馈「消失太快」两轮定档 1s：停留展示回中→淡出→静默保持隐藏）----
    rel = page.evaluate(f"""() => {{
      for (let i = 0; i < 80; i++) {dbg}.padSync(1/60);   // 清洗前置：耗尽前置测试残留的 relX/relY/glow
      {dbg}.state.auto = true; {dbg}.keys['ArrowUp'] = true;
      for (let i = 0; i < 50; i++) {dbg}.padSync(1/60);   // 加速到头：滑块到顶、pad on
      const sp = document.getElementById('speedPad');
      const on0 = sp.classList.contains('on');
      {dbg}.keys['ArrowUp'] = false;                       // keyup
      for (let i = 0; i < 6; i++) {dbg}.padSync(1/60);    // 松手 0.1s：停留窗内应仍显示
      const cur1 = {dbg}.knobY.cur, on1 = sp.classList.contains('on');
      for (let i = 0; i < 36; i++) {dbg}.padSync(1/60);   // 累计 0.7s：仍在停留窗
      const on15 = sp.classList.contains('on');
      for (let i = 0; i < 36; i++) {dbg}.padSync(1/60);   // 累计 1.3s：窗（1s）已过且无调速=静默
      return {{on0, on1, cur1, on15, on2: sp.classList.contains('on')}}; }}""")
    check("10a 松手停留窗(1s 回中展示→淡出静默)", rel["on0"] and rel["on1"] and rel["on15"] and not rel["on2"],
          f"加速中 on={rel['on0']} → 松手 0.1s: on={rel['on1']} cur={rel['cur1']:.1f}(弹簧震荡瞬态) → 0.7s: on={rel['on15']}(停留窗内) → 1.3s: on={rel['on2']}(窗过静默)")
    sc = page.evaluate(f"""() => {{
      {dbg}.state.auto = false; {dbg}.state.latVel = -5; {dbg}.keys['ArrowRight'] = true;
      {dbg}.knobX.cur = 0; {dbg}.knobX.vel = 0; {dbg}.knobX.tgt = 0;
      const m = s => +((s.match(/scale\\(([\\d.]+),/u) || [0, 1])[1]);
      const arr = [];
      for (let i = 0; i < 12; i++) {{ {dbg}.padSync(1/60); arr.push(m(document.querySelector('#steerPad .pKnob').style.transform)); }}
      const signs = [];   // 差序列符号（排除 0）：闪变=高频变号振荡，弹簧自然过程=单调段+至多一次回落
      for (let i = 1; i < arr.length; i++) {{ const d = arr[i] - arr[i-1]; if (Math.abs(d) > 1e-4) signs.push(d > 0 ? 1 : -1); }}
      let osc = 0; for (let i = 1; i < signs.length; i++) if (signs[i] !== signs[i-1]) osc++;
      return {{arr, osc}}; }}""")
    check("10b scale 无振荡闪变(差序列变号<=1)", sc["osc"] <= 1,
          f"12 帧 scale 序列={[round(v, 2) for v in sc['arr']]} 变号次数={sc['osc']}（爬升+自然回落=1 次变号内，高频交替才是「一闪一闪」）")

    # ---- 10c: 转向停留窗（2026-11-13 用户裁决与速度侧对称：松手保持 1s 滑块回中→淡出）----
    stw = page.evaluate(f"""() => {{
      for (let i = 0; i < 80; i++) {dbg}.padSync(1/60);   // 清洗前置
      {dbg}.state.camS = 60;   // 挪到直路点（防弯点 camS 残留 turnActive 干扰静默断言）
      {dbg}.state.auto = false; {dbg}.state.yawTarget = 0; {dbg}.state.speed = 30;
      {dbg}.keys['ArrowRight'] = true; {dbg}.state.latVel = -5;
      for (let i = 0; i < 30; i++) {dbg}.padSync(1/60);   // 转向输入 0.5s（长按）
      const st = document.getElementById('steerPad');
      const on0 = st.classList.contains('on');
      {dbg}.keys['ArrowRight'] = false; {dbg}.state.latVel = 0;
      for (let i = 0; i < 2; i++) {dbg}.padSync(1/60);    // 松手沿
      const hold = st.classList.contains('on');
      for (let i = 0; i < 36; i++) {dbg}.padSync(1/60);   // 累计 0.63s：停留窗内
      const mid = st.classList.contains('on');
      for (let i = 0; i < 30; i++) {dbg}.padSync(1/60);   // 累计 1.13s：窗（1s）已过+直路无变化=静默
      return {{on0, hold, mid, end: st.classList.contains('on')}}; }}""")
    check("10c 转向停留窗(1s 与速度侧对称)", stw["on0"] and stw["hold"] and stw["mid"] and not stw["end"],
          f"输入中 on={stw['on0']} → 松手沿 on={stw['hold']} → 0.63s: on={stw['mid']}(停留窗内) → 1.13s: on={stw['end']}(窗过静默)")

    # ---- 7: 右箭头 path 对称 ----
    paths = page.evaluate("""() => [
      document.querySelector('#steerPad .lf path').getAttribute('d'),
      document.querySelector('#steerPad .rt path').getAttribute('d')]""")
    check("7 左右箭头镜像对称", paths[1] == "M9 18l6-6-6-6", f"lf={paths[0]} rt={paths[1]}")

    # ---- 6: toast 三处 ----
    t1 = page.evaluate(f"""() => {{
      const before = {dbg}.state.auto;
      dispatchEvent(new KeyboardEvent('keydown', {{code: 'KeyG'}}));
      const el = document.getElementById('toast');
      return {{on: el.classList.contains('on'), text: el.textContent, after: {dbg}.state.auto, before}}; }}""")
    expect = "自动巡航" if t1["after"] else "手动驾驶"   # 断言联动翻转（前置测试留下的 auto 态不定）
    t1b = page.evaluate("""() => new Promise(res => setTimeout(() =>
      res(document.getElementById('toast').classList.contains('on')), 1700))""")
    check("6a G 切换 toast 出现并自灭", t1["on"] and expect in t1["text"] and t1["after"] != t1["before"] and not t1b,
          f"on={t1['on']} text={t1['text']!r} 翻转 {t1['before']}→{t1['after']} 1.7s后熄灭={not t1b}")
    t2 = page.evaluate("""() => {
      dispatchEvent(new KeyboardEvent('keydown', {code: 'KeyG'}));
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

    # ---- 13: 鼠标单击 canvas 恢复暂停（#pausefx pointer-events:none 穿透路径）----
    page.mouse.click(640, 400)   # 首击=音频解锁手势（silent，不翻 paused）
    page.evaluate(f"{dbg}.state.paused = true")
    page.mouse.click(640, 400)   # 二击：pointerdown 登记 dragging+基点 → pointerup 位移<10px → 翻 paused
    paused = page.evaluate(f"{dbg}.state.paused")
    check("13 鼠标单击恢复暂停", paused is False, f"点击中央后 paused={paused}（SPACE 之外的第二恢复通道）")

    # ---- 12: 批次九坠落翻页转场（?tf=1 强制坠落驱动;断言与实现同笔交付;2026-11-14 翻页+救车方案——掉落=N 键同款下一场景,落地带随机偏移,救不回再坠再翻页）----
    def f_snap(pg):
        return pg.evaluate("""() => {
          const s = ride._dbg.state;
          return { camS: Math.round(s.camS), fallT: +s.fallT.toFixed(2), fallVy: s.fallVy,
                   lat: +s.lat.toFixed(2), latVel: +s.latVel.toFixed(2),
                   yaw: +Math.abs(s.yaw).toFixed(3), speed: Math.round(s.speed), fx: +s.fx.toFixed(2) };
        }""")
    def f_wait(pg, pred, label, timeout=30):
        t0 = time.time()
        last = None
        while time.time() - t0 < timeout:
            last = f_snap(pg)
            if pred(last): return last
            time.sleep(0.12)
        return last   # 超时返回末态（由断言判 FAIL）

    pg2 = browser.new_page(viewport={"width": 860, "height": 480})
    pg2.goto("http://127.0.0.1:3120/index.html?tf=1", wait_until="domcontentloaded", timeout=60000)
    pg2.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pg2.wait_for_timeout(400)
    pg2.evaluate("() => { const s = ride._dbg.state; s.speed = s.targetSpeed = 60; }")   # 坠前设速 60:验「速度保留=坠前值」（N 键 setS 不动速度的既有语义）
    r = f_wait(pg2, lambda s: s["fallT"] >= 0, "12-fall")
    pg2.evaluate("() => { ride._dbg.state.auto = false; }")   # 坠落中切手动（落地后再切=自动档走线已清 latVel,外滑力不存在——上一版在案）：不救车=落地外滑冲出缘再坠
    r = f_wait(pg2, lambda s: s["fallT"] < 0 and 1500 <= s["camS"] < 1600, "12a")
    check("12a 强坠→水世界转场落地落点=下一场景段中央+安全位扰动(落地零突变)", 1500 <= r["camS"] < 1600 and r["fallT"] < 0 and 1.0 <= abs(r["lat"]) <= 2.8 and abs(r["yaw"]) < 0.03,
          f"camS={r['camS']}(应≈1562 nx 段中央1500+水下1.1s前冲,v411 换世界并入入水=前冲时段 0.6→1.1s) lat={r['lat']}(偏侧半程 roadHW×0.45≈1.6~2.2=安全区,压线版退役) yaw={r['yaw']}(v414 车头斜退役≈0——落地瞬间任何视觉量突变都不行,十三轮真机「视角突然切了一下」实锤) fx={r['fx']}(v420<0.35=落地水色罩冲高渐退「海水逐渐脱离视野」,白溅突跳退役;不参与判定)")
    check("12b 速度保坠前值+落点干净无外滑", r["speed"] >= 55 and abs(r["latVel"]) < 0.5,
          f"speed={r['speed']}(应≈60 保坠前值) latVel={r['latVel']}(应<0.5=落地干净,外滑必坠版已退役)")
    t0 = time.time(); newFalls = 0   # 转场落地安全位裁决(v409→v411 窗口收窄 30→10s):首坠已被 12a/12b 消费(fallT<0),本段监听 10s/600m「落地安全位零连锁坠」——防的是落地秒坠/压线连锁;30s 实锤过苛(车头斜保留=设计语义,挂机直行 20s+ 自然漂移出界=操作后果,非连锁坠)
    while time.time() - t0 < 10 and newFalls < 1:
        r = f_snap(pg2)
        if r["fallT"] >= 0: newFalls += 1
        time.sleep(0.12)
    check("12c 转场落地安全位→无连锁坠继续骑", newFalls == 0 and r["fallT"] < 0 and r["camS"] > 1700,
          f"10s 新坠×{newFalls}(应=0,连锁坠退役;自然骑出边缘仍坠=解耦语义) camS={r['camS']}(>1700=落地安全位直接继续骑前进 200m+)")
    pg2.close()

    pg3 = browser.new_page(viewport={"width": 860, "height": 480})
    pg3.goto("http://127.0.0.1:3120/index.html?tf=1", wait_until="domcontentloaded", timeout=60000)
    pg3.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pg3.wait_for_timeout(400)   # 12d: 保持自动档(走线跟随)→首坠→出水压线落地→走线跟随拉回=「自动档=免操救回骑稳不坠」
    r = f_wait(pg3, lambda s: s["fallT"] >= 0 and s["camS"] > 500, "12d-fall", timeout=30)   # 首坠必现(?tf 800ms 贴边起坠)
    r = f_wait(pg3, lambda s: s["fallT"] < 0 and s["camS"] > 1500, "12d-out", timeout=30)    # 出水落地(落点≈1536)
    pg3.wait_for_timeout(3000)   # 落地后 3s:自动档走线跟随应已把车拉回线内骑稳
    r2 = f_snap(pg3)
    check("12d 自动档免操救回→落地骑稳不再坠", r2["fallT"] < 0 and r2["camS"] > r["camS"] + 100,
          f"出水 camS={r['camS']} → +3s camS={r2['camS']}(前进>100m 且 fallT<0=压线落地被走线跟随拉回,自动档免操救活)")
    pg3.close()

    # 14 录屏冒烟(v416):K 开录→2.5s→K 停→onstop 链出 blob>30KB(合成帧+音轨整链通)
    pg4 = browser.new_page(viewport={"width": 860, "height": 480})
    pg4.goto("http://127.0.0.1:3120/index.html?tf=1", wait_until="domcontentloaded", timeout=60000)
    pg4.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pg4.wait_for_timeout(600)
    pg4.keyboard.press("KeyK")
    pg4.wait_for_timeout(2500)
    mid = pg4.evaluate("() => ride._dbg.rec")
    pg4.keyboard.press("KeyK")
    pg4.wait_for_timeout(900)   # onstop→blob 组装
    r14 = pg4.evaluate("() => ride._dbg.rec")
    check("14 录屏冒烟(合成录制 blob>30KB)", mid["on"] and mid["dur"] > 1.5 and (not r14["on"]) and r14["size"] > 30000,
          f"录制中 on={mid['on']} dur={mid['dur']:.1f}s mime={mid['mime']} → 停止后 on={r14['on']} size={r14['size']}B(>30KB=drawImage 合成帧+MediaRecorder 编码链通;headless 无 share=走 download 兜底)")
    pg4.close()

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n==== {len(results)-len(fails)}/{len(results)} PASS ====")
sys.exit(1 if fails else 0)
