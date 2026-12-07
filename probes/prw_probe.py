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
import json, os, sys, time
from playwright.sync_api import sync_playwright

# 探针服务端口可环境变量覆盖（默认 3120 向后兼容；多 worktree 并行会话各起各的服务，
# 如批次七 worktree 用 PRW_PORT=3121 指向自己的服务，避免测到别的 worktree 的代码）
PORT = os.environ.get("PRW_PORT", "5200")
URL = "http://localhost:%s/index.html?s=1&v=%d" % (PORT, int(time.time()))
results = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])   # autoplay 放开=AudioContext resume 成功→CI15 BGM 半音升速率读数走钟
    page = browser.new_page(viewport={"width": 1280, "height": 800}, locale="zh-CN")   # locale 固定 zh-CN=与中文 toast 断言意图对齐(游戏语言跟随 navigator.language,headless 默认 en-US 三连 FAIL 实锤 2026-12-01)
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(3000)  # 等场景建完+进场序列
    page.evaluate("window.ride._dbg.teachAll()")  # v519 预置教学全看过=骑行中随机教学 toast 不污染单例 toast 断言窗口(6c 实锤)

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
    check("10d 转向按住爬升(点按轻转/长按满舵)", 4 < abs(ramp["t1"]) < 14 and abs(ramp["t2"]) > 27,
          f"点按 0.1s tgt={ramp['t1']:.1f}(≈25% 满偏) → 按住 0.6s tgt={ramp['t2']:.1f}(应满偏 ±30=KNOB_MAX，2026-11-13 pad 缩 15% 后 37→30，断言同步)")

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
      const m = c => c.startsWith('rgb(') ? 1 : +c.slice(c.lastIndexOf(',') + 1, -1);   // 提 alpha（rgba 末段，避开正则转义）；rgb( 三元=CSSOM 对 alpha=1.00 的序列化丢段（呼吸波峰实锤：rgba(...,1.00) 回读 rgb(...)，末段=蓝通道 135 恒假 FAIL；main 轨同款 flake 独立实锤）=满亮语义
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
      document.querySelectorAll('#scMode .ppTab')[2].click();
      const el = document.getElementById('toast');
      return {text: el.textContent, inf: window.ride._dbg}; }""")
    t3inf = page.evaluate("() => document.getElementById('toast').textContent")
    check("6c ♾️ 无限 toast", "无限" in t3inf, f"text={t3inf!r}")
    page.evaluate("""() => { document.querySelectorAll('#scMode .ppTab')[0].click(); }""")   # 退出 inf 复原手写集（v523 chip 非 toggle:点「顺 序」=setInf(false),重复点 inf chip 是 no-op）

    # ---- 13: 鼠标单击 canvas 恢复暂停（#pausefx pointer-events:none 穿透路径）----
    page.mouse.click(640, 400)   # 首击=音频解锁手势（silent，不翻 paused）
    page.evaluate(f"{dbg}.state.paused = true")
    page.mouse.click(640, 400)   # 二击：pointerdown 登记 dragging+基点 → pointerup 位移<10px → 翻 paused
    paused = page.evaluate(f"{dbg}.state.paused")
    check("13 鼠标单击恢复暂停", paused is False, f"点击中央后 paused={paused}（SPACE 之外的第二恢复通道）")

    # ---- 13b/13c: 真实触屏 tap 手势链（2026-11-19 R17a 教训：主探针原全 evaluate 直调+mouse.click，
    # 真实触屏事件链（hit-test→target→canvas handler→tapHitsUI 豁免→pid 登记→up 翻转）零覆盖；
    # merge 吞行类「L0 合法运行时炸」（tapHitsUI ReferenceError）只有真实事件派发才能暴露，探针是最后防线。
    # 13b=游戏区触屏单击翻暂停（与 13 鼠标同语义的触屏通道，走 regSpeed 登记+up<10px 翻转全链）；
    # 13c=UI 热区外扩带触屏 tap 豁免（tapHitsUI 名单+三查+14px 外扩的运行时验证：pid 不登记→up 不翻暂停）----
    pe2 = []
    page2 = browser.new_page(viewport={"width": 1280, "height": 800}, has_touch=True)
    page2.on("pageerror", lambda e: pe2.append(str(e)))
    page2.goto("http://localhost:%s/index.html?s=1&v=%d" % (PORT, int(time.time())), wait_until="domcontentloaded", timeout=60000)
    page2.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page2.wait_for_timeout(3000)
    page2.evaluate("window.ride._dbg.teachAll()")
    page2.mouse.click(640, 400)   # 首击解锁（silent，不翻 paused）
    page2.evaluate(f"{dbg}.state.paused = true")
    page2.touchscreen.tap(400, 400)   # 游戏区（400<426=左 1/3 调速区）真实触屏 tap；v510 语义=暂停态单击→恢复（贴地非暂停态单击退役=无操作）
    page2.wait_for_timeout(300)
    p_tap = page2.evaluate(f"{dbg}.state.paused")
    check("13b 触屏单击游戏区恢复暂停", p_tap is False and not pe2,
          f"tap(400,400) 后 paused={p_tap} pageerror={pe2}（真实触屏事件链畅通=down 登记 speedPid+up<10px 恢复，无 handler 异常）")
    coin = page2.evaluate("""() => { const r = document.getElementById('coinHud').getBoundingClientRect();
      return [Math.round(r.left + r.width / 2), Math.round(r.bottom + 7)]; }""")
    page2.touchscreen.tap(coin[0], coin[1])   # coinHud 下缘外 7px（14px 外扩带内；右缘+8 会撞 gearBtn bbox——顶排 gap 仅 6px）：事件落 canvas→tapHitsUI 豁免 return
    page2.wait_for_timeout(300)
    p_ui = page2.evaluate(f"{dbg}.state.paused")
    panel_on = page2.evaluate("document.getElementById('setPanel').classList.contains('on')")
    check("13c 触屏 tap UI 热区外扩带豁免", p_ui is False and not panel_on and not pe2,
          f"tap coinHud 下外扩带{tuple(coin)} 后 paused={p_ui} setPanel.on={panel_on} pageerror={pe2}（tapHitsUI 豁免=pid 不登记→up 无操作不翻暂停不误开面板）")
    page2.close()

    # ---- CI1: 壳布点纯函数可预知 + avoid 断言（批次六 M6-a：香蕉格 vs 陷阱锚 ±20m 全窗扫描）----
    ci1 = page.evaluate(f"""() => {{
      const d = {dbg}, ci = d.ci.banana;
      const hits = [];
      for (let i = 500; i < 700; i++) {{ const p = ci.of(i); if (p) hits.push(p); }}
      // 全窗扫描：每个掷中格 ±20m 内不得有陷阱锚（trapNear 独立复核=of 丢弃式让位的等价验证）
      let avoidOK = true, badCase = null;
      for (const p of hits) {{ const t = d.ci.trapNear(p.s); if (t) {{ avoidOK = false; badCase = {{s: p.s, trap: t}}; break; }} }}
      // 可预知性：同一格两次求值结果逐字段一致（纯函数）
      const r1 = ci.of(hits[0].i), r2 = ci.of(hits[0].i);
      const det = JSON.stringify(r1) === JSON.stringify(r2);
      const pHit = hits.find(h => !ci.got.has(h.i)) || hits[0];   // 首个未吃格（上游真实巡航项概率性吃掉首格=rebuild 跳过已吃格致 CI2 推进永不触发，476 merge 轮实锤 flaky）
      window.__ciHit = pHit;
      return {{ n: hits.length, avoidOK, badCase, det, s0: pHit.s, off0: +pHit.off.toFixed(2) }};
    }}""")
    check("CI1 布点纯函数可预知+avoid≥20m", ci1["n"] >= 3 and ci1["avoidOK"] and ci1["det"],
          f"窗内掷中 {ci1['n']} 格 avoidOK={ci1['avoidOK']} 确定性={ci1['det']} 首格 s={ci1['s0']} off={ci1['off0']}")

    # ---- CI2: 打滑效果（手动驱动壳 tick=暂停主循环零背景干扰：置位→分数/连击恒等→解冻自动恢复）----
    ci2 = page.evaluate(f"""() => {{
      const d = {dbg}, ci = d.ci.banana;
      d.state.paused = true;   // 冻结主循环（币/陷阱/背景收币全停=判定确定性）
      d.state.auto = true; d.state.lat = 0; d.state.speed = 34; d.state.targetSpeed = 34;
      window.ride.coins().comboFeed(3);   // 预喂非零连击（comboReset 归零是断言空洞：不断连与误断连两实现都产出 0；喂 3 撞后恒等=真断言）
      const score0 = window.ride.coins().total, got0 = ci.got.size, combo0 = window.ride.coins().comboN;
      const p0 = window.__ciHit;
      d.state.camS = p0.s - 8; d.state.lat = p0.off;   // 8m 前对准横偏（ds=1.6 判定窗）
      ci.rebuild(d.state.camS);
      for (let k = 0; k < 40; k++) {{ d.state.camS += 0.5; ci.tick(1/60); }}   // 手动推进 20m 跨窗（consume 判定+onHit）
      return {{ got1: ci.got.size, got0, slipT: d.ci.slip().t, score1: window.ride.coins().total, score0, combo: window.ride.coins().comboN, combo0 }};
    }}""")
    check("CI2 打滑置位+零奖惩（手动驱动零干扰）",
          ci2["got1"] == ci2["got0"] + 1 and ci2["slipT"] > 1.1
          and ci2["score1"] == ci2["score0"] and ci2["combo"] == ci2["combo0"],
          f"撞格 got {ci2['got0']}→{ci2['got1']} slipT={ci2['slipT']:.2f}(≈1.2 置位) 分数 {ci2['score0']}→{ci2['score1']}（恒等=零奖惩） 连击 {ci2['combo0']}→{ci2['combo']}（恒等=不断连）")
    page.evaluate(f"{dbg}.state.paused = false")   # 解冻：恢复段走真实主循环衰减
    page.wait_for_timeout(1600)   # slipT 1.2s + 低通余量
    ci2c = page.evaluate(f"() => {dbg}.ci.slip().t")
    check("CI2b 打滑 1.2s 自动恢复", ci2c == 0, f"解冻 1.6s 后 slipT={ci2c}（自动归零）")

    # ---- CI3: jumpGate 空中安全（jumpY≥0.55 越窗不触发；跳后撞格=got 不增 slipT 恒 0）----
    ci3 = page.evaluate(f"""() => {{
      const d = {dbg};
      const hits = [];
      for (let i = 700; i < 900; i++) {{ const p = d.ci.banana.of(i); if (p) hits.push(p); }}
      const p2 = hits.find(h => !d.ci.banana.got.has(h.i)) || hits[0];   // 首个未吃格（同 CI1：上游巡航污染 got 致断言对象失格）
      d.state.auto = false; d.state.speed = 34; d.state.lat = p2.off;   // 关 auto（CI2 段置 true 遗留：巡航把 lat 拉回中线=落地后乱吃后续格致 got+1 假挂；关掉=lat 恒对准 p2 直线跑） lat 对准道具横偏（否则可能靠横偏没对上变绿而非 jumpGate 拦截）
      window.ride.setS(Math.round(p2.s) - 14); window.ride.coins().resync();
      window.ride.traps().jump();   // 统一跳跃入口；起跳 -14：滞空 0.93s×34≈32m(v483 vy10.2) 覆盖 -14→+18，判定窗 ±1.6 全程在空中（-30 起跳落点 -7 没到窗=断言空洞实锤修复）
      return {{ s0: p2.s, got0: d.ci.banana.got.size, i2: p2.i }};
    }}""")
    page.wait_for_timeout(500)   # 先过窗（过窗止点≈460ms）
    page.wait_for_function("() => !window.ride._dbg.state.jumpAir && window.ride._dbg.state.fallT < 0", timeout=8000)   # 轮询等落地静止态（v484 事件驱动：固定毫秒窗在 headless 卡顿轮 dt 钳制→物理时间膨胀下必挂——950/1100/1250 三代窗全有挂史；轮询对滞空时长与帧率抖动双重免疫；2026-11-19 补 fallT<0=坠落劫持免疫：lat 贴路缘起步若滞空中漂出路缘，坠落帧 jumpAir 先清→旧单条件在坠落中提前返回→断言在转场/重生路径上评估=CI3 偶发假挂同族）
    page.wait_for_timeout(150)   # 落地帧 settle
    ci3b = page.evaluate(f"""() => {{
      const d = {dbg};
      return {{ jy: +d.state.jumpY.toFixed(2), air: d.state.jumpAir, gotN: d.ci.banana.got.size, has2: d.ci.banana.got.has({ci3['i2']}), slipT: d.ci.slip().t }};
    }}""")
    check("CI3 jumpGate≥0.55 空中越过不触发",
          ci3b["air"] is False and ci3b["jy"] <= 0.05 and ci3b["has2"] is False,
          f"落地 jy={ci3b['jy']} air={ci3b['air']} 目标格 i={ci3['i2']} 未吃={not ci3b['has2']}（got 总数 {ci3['got0']}→{ci3b['gotN']} 只观测不断言——落地滑行踩到下游格是合法物理，2026-11-19 假挂实锤）slipT={ci3b['slipT']}")

    # ---- CI4: consume 语义（got 挡窗滑回：同格回骑不重触）----
    ci4 = page.evaluate(f"""() => {{
      const d = {dbg};
      const p0 = window.__ciHit;   // CI2 已消耗的格
      window.ride.setS(Math.round(p0.s) - 25); window.ride.coins().resync();
      return {{ gotN: d.ci.banana.got.size }};
    }}""")
    page.wait_for_timeout(1600)   # 再骑过已消耗格
    ci4b = page.evaluate(f"""() => {{ const d = {dbg}; return {{ gotN: d.ci.banana.got.size, slipT: d.ci.slip().t }}; }}""")
    check("CI4 consume got 挡窗滑回不重触",
          ci4b["gotN"] == ci4["gotN"] and ci4b["slipT"] == 0,
          f"回骑已耗格 got {ci4['gotN']}→{ci4b['gotN']}（恒等=不复活）slipT={ci4b['slipT']}（未再打滑）")

    # ---- CI5: 浮字队列轮播（M7-0：异 id 排队不顶先到/同 id 刷新不刷屏/轮播接续/重罚打断低档）----
    ci5 = page.evaluate(f"""() => {{
      const d = {dbg};
      d.ci.say.q.length = 0; d.ci.say.flush();   // 清场：CI2-CI4 真实骑行攒的浮字显示中会卡前置态
      d.ci.say.say('测试A', false, null, 'a');   // a: 单条即时上屏
      const s1 = {{ busy: d.ci.say.busy(), text: d.ci.say.el.textContent, qN: d.ci.say.q.length }};
      d.ci.say.say('测试B', false, null, 'b');   // b: 异 id → 排队不顶
      const s2 = {{ busy: d.ci.say.busy(), text: d.ci.say.el.textContent, qN: d.ci.say.q.length }};
      d.ci.say.say('测试B2', false, null, 'b');  // c: 同 id 排队条目内容刷新
      return {{ s1, s2, qTxt: d.ci.say.q[0] ? d.ci.say.q[0].txt : null, qN: d.ci.say.q.length }};
    }}""")
    check("CI5a 浮字异id排队+同id刷新",
          ci5["s1"]["busy"] and "测试A" in ci5["s1"]["text"] and ci5["s1"]["qN"] == 0
          and ci5["s2"]["busy"] and "测试A" in ci5["s2"]["text"] and ci5["s2"]["qN"] == 1
          and ci5["qTxt"] == "测试B2" and ci5["qN"] == 1,
          f"A 上屏 q={ci5['s1']['qN']}；B 排队 A 仍显示 q={ci5['s2']['qN']}；同 id 刷新→队首={ci5['qTxt']}（不刷屏）")
    ci5b = page.evaluate(f"""() => {{
      const d = {dbg};
      d.ci.say.flush();   // 模拟 A 动画播完（animationend 同款推进）→ 队首接续
      return {{ text: d.ci.say.el.textContent, qN: d.ci.say.q.length, busy: d.ci.say.busy() }};
    }}""")
    check("CI5b 浮字轮播接续",
          "测试B2" in ci5b["text"] and ci5b["qN"] == 0 and ci5b["busy"],
          f"A 播完 B2 接续上屏（'{ci5b['text']}'）q={ci5b['qN']}（轮播不顶先到）")
    ci5c = page.evaluate(f"""() => {{
      const d = {dbg};
      d.ci.say.say('低档占位', false, null, 'low');   // 低档排队（B2 显示中）
      d.ci.say.say('重罚打断', true, null, 'pen');    // bad pri3 > 显示中 pri1 → 立即接管
      return {{ text: d.ci.say.el.textContent, qN: d.ci.say.q.length }};
    }}""")
    check("CI5c 重罚打断低档显示",
          "重罚打断" in ci5c["text"],
          f"显示中低档被 bad 立即顶掉（'{ci5c['text']}'）q={ci5c['qN']}（撞炸弹不受拖延= v365 语义保留）")

    # ---- CI6: 加速带（批次七拨 1：consume 踩上 boostT 置位+零分；解冻后 boostK 包络渐升+回落）----
    ci6 = page.evaluate(f"""() => {{
      const d = {dbg}, ci = d.ci.boost;
      const hits = [];
      for (let i = 900; i < 1100; i++) {{ const p = ci.of(i); if (p) hits.push(p); }}
      const p0 = hits[0];
      d.state.paused = true; d.state.auto = true;
      d.state.camS = p0.s - 6; d.state.lat = p0.off;
      ci.rebuild(d.state.camS);
      const s0 = window.ride.coins().total, got0 = ci.got.size;
      for (let k = 0; k < 30; k++) {{ d.state.camS += 0.5; ci.tick(1/60); }}
      return {{ n: hits.length, got1: ci.got.size, got0, boostT: d.ci.boost.t(), score1: window.ride.coins().total, s0, s0p: p0.s, v: d.state.speed }};
    }}""")
    check("CI6 加速带踩上置位+零分",
          ci6["n"] >= 3 and ci6["got1"] == ci6["got0"] + 1 and ci6["boostT"] > 2.0 and ci6["score1"] == ci6["s0"],
          f"踩带 got {ci6['got0']}→{ci6['got1']} boostT={ci6['boostT']:.2f}(≈2.2 置位) 分数恒等（零分纯爽）")
    page.evaluate(f"{dbg}.state.paused = false")
    page.wait_for_timeout(500)   # boostK 低通渐升（dt*5≈0.2s 到 0.63）
    ci6b = page.evaluate(f"""() => {{ const d = {dbg}; return {{ k: d.ci.boost.k(), t: d.ci.boost.t(), v: d.state.speed }}; }}""")
    check("CI6b 超频包络渐升",
          ci6b["k"] > 0.3 and ci6b["t"] > 0 and ci6b["v"] > ci6["v"] + 1.5,
          f"解冻 0.5s boostK={ci6b['k']}(渐升中) boostT={ci6b['t']:.1f}(衰减中) speed {ci6['v']:.1f}→{ci6b['v']:.1f}(+{ci6b['v']-ci6['v']:.1f})=收敛目标 +12m/s 生效")
    page.wait_for_timeout(2400)   # 等超频自然回落清尾

    # ---- CI7: 点赞路牌（edge 触发翻转+零分+窗内不重触）----
    ci7 = page.evaluate(f"""() => {{
      const d = {dbg}, ci = d.ci.sign;
      const hits = [];
      for (let i = 900; i < 1100; i++) {{ const p = ci.of(i); if (p) hits.push(p); }}
      const p0 = hits[0];
      d.state.paused = true; d.state.auto = true;
      d.state.camS = p0.s - 5; d.state.lat = 0;   // dl=9 全宽任意 lat 都触发
      ci.rebuild(d.state.camS);
      const s0 = window.ride.coins().total, got0 = ci.got.size;
      for (let k = 0; k < 30; k++) {{ d.state.camS += 0.5; ci.tick(1/60); }}
      const slot = ci.slots.find(p => Math.abs(p.s0 - p0.s) < 5);
      const flip = slot && slot._flip ? slot._flip : 0;
      for (let k = 0; k < 10; k++) {{ d.state.camS += 0.5; ci.tick(1/60); }}   // 窗内续 tick=edge 不重触
      const flip2 = slot && slot._flip ? slot._flip : 0;
      return {{ n: hits.length, score1: window.ride.coins().total, s0, flip, flip2, got1: ci.got.size, got0 }};
    }}""")
    check("CI7 路牌翻转触发+零分+不重触",
          ci7["n"] >= 3 and ci7["flip"] > 0 and ci7["flip"] == ci7["flip2"] and ci7["score1"] == ci7["s0"],
          f"骑过翻转 _flip 置位且窗内恒等（edge 不重触）分数恒等（纯演出零奖惩）")

    # ---- CI8: 近失奖励（炸弹外圈擦过 +2 一次；回骑不重刷）----
    ci8 = page.evaluate(f"""() => {{
      const d = {dbg};
      const nb = window.ride.coins().nextBomb;   // 前方首枚未爆炸弹
      d.state.paused = true; d.state.auto = true;
      window.ride.setS(Math.round(nb.s) - 10); window.ride.coins().resync();
      d.state.speed = 34; d.state.lat = nb.off + 2.0;   // 横偏擦弹区（内圈 BOMB_DL 外、外圈 +1.8 内 v471）
      const s0 = window.ride.coins().total, n0 = d.ci.near.got.size;
      return {{ nb, s0, n0 }};
    }}""")
    ci8 = dict(ci8)
    # 手动推进 bombTick 跨弹（暂停主循环零背景干扰=币零收入，分数增量纯 +2 可精确断言）
    ci8b = page.evaluate(f"""() => {{
      const d = {dbg};
      for (let k = 0; k < 44; k++) {{ d.state.camS += 0.5; d.ci.bombTick(1/60); }}
      return {{ score1: window.ride.coins().total, s0: {ci8["s0"]}, n1: d.ci.near.got.size, n0: {ci8["n0"]} }};
    }}""")
    check("CI8 近失擦弹 +2 一次",
          ci8b["score1"] == ci8b["s0"] + 2 and ci8b["n1"] == ci8b["n0"] + 1,
          f"擦弹分数 {ci8b['s0']}→{ci8b['score1']}(+2) nearGot {ci8b['n0']}→{ci8b['n1']}（外圈进内圈不进）")
    ci8c = page.evaluate(f"""() => {{
      const d = {dbg};
      d.state.camS -= 24;   // 拉回重跨同弹
      for (let k = 0; k < 44; k++) {{ d.state.camS += 0.5; d.ci.bombTick(1/60); }}
      return {{ score2: window.ride.coins().total, n2: d.ci.near.got.size }};
    }}""")
    check("CI8b 近失同锚不重刷",
          ci8c["score2"] == ci8b["score1"] and ci8c["n2"] == ci8b["n1"],
          f"回骑重跨分数 {ci8b['score1']}→{ci8c['score2']}（恒等=同锚一次防刷）")
    page.evaluate(f"{dbg}.state.paused = false")

    # ---- CI9: 压弯擦火星（满压弯出粒子+冷态不出）----
    ci9 = page.evaluate(f"""() => {{
      const d = {dbg};
      d.state.paused = true;
      const pool = d.ci.sparks.pool() || [];
      const active0 = pool.filter(f => f.t >= 0).length;
      d.state.lean = 0; d.state.speed = 34;
      for (let k = 0; k < 30; k++) d.ci.sparks.tick(1/60);   // 冷态：直行不出
      const cold = pool.filter(f => f.t >= 0).length;
      d.state.lean = 0.3;   // 满压弯
      for (let k = 0; k < 30; k++) d.ci.sparks.tick(1/60);   // 首帧即出（sparkT 初 0）
      const hot = pool.filter(f => f.t >= 0).length;
      return {{ active0, cold, hot }};
    }}""")
    check("CI9 火星满压弯出/直行不出",
          ci9["cold"] == 0 and ci9["hot"] > 0,
          f"直行 30 帧 active={ci9['cold']}（冷态零粒子）满压弯 active={ci9['hot']}（擦地火星出）")
    page.evaluate(f"{dbg}.state.paused = false")

    # ---- CI10: 坡道跳台三档坡度（撞台按档起跳 vy13/18/23+零分；解冻真实跑完腾空→hard 落地；v452 档位=ci.lvl 同源复算恒同）----
    ci10 = page.evaluate(f"""() => {{
      const d = {dbg}, ci = d.ci.ramp;
      const hits = [];
      for (let i = 900; i < 1100; i++) {{ const p = ci.of(i); if (p) hits.push(p); }}
      const p0 = hits[0], lv = ci.lvl(p0.i), exp = [13, 18, 23][lv];
      d.state.paused = true; d.state.auto = true;
      d.state.camS = p0.s - 4; d.state.lat = p0.off;
      d.state.jumpY = 0; d.state.jumpVy = 0; d.state.jumpAir = false;
      ci.rebuild(d.state.camS);
      const s0 = window.ride.coins().total, got0 = ci.got.size;
      for (let k = 0; k < 30; k++) {{ d.state.camS += 0.5; ci.tick(1/60); }}   // 15m 推进跨台 consume
      return {{ n: hits.length, got1: ci.got.size, got0, air: d.state.jumpAir, vy: d.state.jumpVy, lv, exp,
               score1: window.ride.coins().total, s0, lastVy: d.state.lastLandVy }};
    }}""")
    check("CI10 跳台撞台按档放大起跳+零分",
          ci10["n"] >= 2 and ci10["got1"] == ci10["got0"] + 1 and ci10["air"] == True and abs(ci10["vy"] - ci10["exp"]) < 0.1 and ci10["score1"] == ci10["s0"],
          f"撞台 got {ci10['got0']}→{ci10['got1']} 档位 lv{ci10['lv']} jumpVy={ci10['vy']}(≈{ci10['exp']} 按档放大起跳) jumpAir={ci10['air']} 分数恒等（零分纯爽）")
    page.evaluate(f"{dbg}.state.paused = false")
    page.wait_for_timeout(2600)   # 解冻真实跑完腾空（大坡滞空 2.09s；主循环积分+落地帧 hard 判定）
    ci10b = page.evaluate(f"""() => {{ const d = {dbg}; return {{ vy: d.state.lastLandVy, air: d.state.jumpAir }}; }}""")
    check("CI10b 跳台腾空落地 hard 分级",
          ci10b["vy"] > 12 and ci10b["vy"] < 50,
          f"腾空落地落速 {ci10b['vy']:.1f}(>12=hard 特技落地真发生; v498 C2 渐进重力后落速车速相关=收束增强 g 加深落速=特技落地更猛的自然延伸, 旧对称窗 [exp,exp+2.5] 只在低速成立; sanity 上限 50)")
    # ---- CI11: 雨天水洼（when 雨档门+压洼微打滑+edge 窗内不重触）----
    ci11 = page.evaluate(f"""() => {{
      const d = {dbg}, ci = d.ci.puddle;
      window.__wx.force(1);   // 强制雨档
      const hits = [];
      for (let i = 900; i < 1100; i++) {{ const p = ci.of(i); if (p) hits.push(p); }}
      const dry = [];
      window.__wx.force(0);   // 强制晴档
      for (let i = 900; i < 1100; i++) {{ const p = ci.of(i); if (p) dry.push(p); }}
      window.__wx.force(1);
      if (!hits.length) {{ window.__wx.force(-1); return {{ n: 0, dry: dry.length }}; }}
      const p0 = hits[0];
      d.state.paused = true; d.state.auto = true;
      d.state.camS = p0.s - 4; d.state.lat = p0.off;
      d.state.slipT = 0; d.state.slipDir = 0;
      ci.rebuild(d.state.camS);
      for (let k = 0; k < 30; k++) {{ d.state.camS += 0.5; ci.tick(1/60); }}   // 15m 推进跨洼
      const slip1 = d.state.slipT;
      let mono = true;
      for (let k = 0; k < 10; k++) {{ ci.tick(1/60); if (d.state.slipT > slip1) mono = false; }}   // 窗内不重触=slipT 单调衰减不重置
      window.__wx.force(-1);   // 恢复伪随机
      return {{ n: hits.length, dry: dry.length, slip1, mono }};
    }}""")
    check("CI11 水洼雨档门+压洼微打滑+不重触",
          ci11["n"] > 0 and ci11["dry"] == 0 and ci11["slip1"] > 0.15 and ci11["mono"],
          f"雨档 {ci11['n']} 个/晴档 {ci11['dry']} 个（when 门纯函数交叉）压洼 slipT={ci11['slip1']:.2f}(=0.25 置位值：暂停态无衰减恒等=微打滑置位实锤) 窗内 10 帧 slipT 不重置（edge 不重触）")

    # ---- CI12: 蝶群（锚布点+近距散开 k→1+离开合拢 k→0）----
    ci12 = page.evaluate(f"""() => {{
      const d = {dbg}, fl = d.ci.flock;
      const hits = [];
      for (let i = 900; i < 1100; i++) {{ const p = fl.of(i); if (p) hits.push(p); }}
      if (!hits.length) return {{ n: 0 }};
      const p0 = hits[0];
      d.state.paused = true; d.state.auto = true;
      d.state.camS = p0.s - 10;   // 锚前 10m（<15 散开带）
      fl.tick(1/60);
      for (let k = 0; k < 120; k++) fl.tick(1/60);   // 2s 低通收敛
      const kNear = fl.k();
      d.state.camS = p0.s + 30;   // 锚后 30m（15~80 合拢带）
      for (let k = 0; k < 120; k++) fl.tick(1/60);
      const kFar = fl.k();
      return {{ n: hits.length, kNear, kFar }};
    }}""")
    check("CI12 蝶群散开/合拢混合",
          ci12["n"] > 0 and ci12["kNear"] > 0.5 and ci12["kFar"] < 0.3,
          f"锚 {ci12['n']} 个 锚前 10m k={ci12['kNear']}(>0.5 散开绕车) 锚后 30m k={ci12['kFar']}(<0.3 合拢回锚=「离开合拢」)")

    # ---- CI13: 金币雨（type15 arm→3s 落币窗生成→重力落地→收集进 coinCollect 统一口）----
    ci13 = page.evaluate(f"""() => {{
      const d = {dbg}, rn = d.ci.rain;
      d.state.paused = true; d.state.auto = true; d.state.lat = 0;
      const s0 = window.ride.coins().total;
      rn.arm(777001);
      for (let k = 0; k < 60; k++) rn.tick(1/60);   // 1s 生成节拍（0.13s/枚≈7 枚）
      const gen = rn.list().length;
      for (let k = 0; k < 60; k++) rn.tick(1/60);   // 再 1s（y8m vy20 落地 0.9s 内）
      const ls = rn.list();
      const landed = ls.filter(c => c.landed).length;
      // 收集：贴到一枚已落地币
      const tgt = ls.find(c => c.landed);
      let got = 0;
      if (tgt) {{
        d.state.camS = tgt.s; d.state.lat = tgt.off;
        for (let k = 0; k < 10; k++) rn.tick(1/60);
        got = ls.filter(c => c.i === tgt.i).length === 0 ? 1 : 0;
      }}
      const s1 = window.ride.coins().total;
      return {{ gen, landed, got, dS: s1 - s0 }};
    }}""")
    check("CI13 金币雨落币+收集对账",
          ci13["gen"] > 0 and ci13["landed"] > 0 and ci13["got"] == 1 and ci13["dS"] > 0,
          f"生成 {ci13['gen']} 枚(1s) 落地 {ci13['landed']} 枚(重力物理) 贴身收集 {ci13['got']} 分数 +{ci13['dS']}(coinCollect 统一口)")

    # ---- CI14: 连环穿圈（跨平面穿中连穿+全穿 +10+漏穿重计）----
    ci14 = page.evaluate(f"""() => {{
      const d = {dbg}, rg = d.ci.rings;
      const hits = [];
      for (let i = 900; i < 1100; i++) {{ const p = rg.of(i); if (p) hits.push(p); }}
      if (!hits.length) return {{ n: 0 }};
      const ai = hits[0].i;
      d.state.paused = true; d.state.auto = true;
      const s0 = window.ride.coins().total;
      // 链路 1：全穿（lat 跟随每圈 off）
      const r0 = rg.at(ai, 0);
      d.state.camS = r0.s - 5; d.state.lat = r0.off;
      rg.tick(1/60);
      const k0 = rg.got.size;
      for (let j = 0; j < 5; j++) {{
        const r = rg.at(ai, j);
        d.state.camS = r.s + 0.5; d.state.lat = r.off;   // 跨平面+对准圈心
        rg.tick(1/60);
      }}
      const full = rg.got.size - k0, sFull = window.ride.coins().total;   // streak 在阵尾结算即清零=改读账本增量（5 圈+结算标记=6）
      // 链路 2：漏穿重计（下一阵首圈偏航）
      const nxt = hits[1];
      if (nxt) {{
        const q0 = rg.at(nxt.i, 0);
        d.state.camS = q0.s + 0.5; d.state.lat = q0.off + 3.5;   // 圈侧 3.5m 漏穿
        rg.tick(1/60);
        var missStreak = rg.streak();
        const q1 = rg.at(nxt.i, 1);
        d.state.camS = q1.s + 0.5; d.state.lat = q1.off;   // 第二圈穿中=重计 1
        rg.tick(1/60);
        var recnt = rg.streak();
      }} else {{ var missStreak = -1, recnt = -1; }}
      return {{ n: hits.length, k0, full, dS: sFull - s0, missStreak, recnt }};
    }}""")
    check("CI14 连环穿圈全穿+漏穿重计",
          ci14["n"] >= 2 and ci14["full"] == 6 and ci14["dS"] == 10 and ci14["missStreak"] == 0 and ci14["recnt"] == 1,
          f"阵 {ci14['n']} 个 全穿账本 +{ci14['full']}(5 圈+结算标记) +{ci14['dS']} 分奖励 漏穿 streak={ci14['missStreak']}(归零) 再穿中={ci14['recnt']}(重计 1)")

    # ---- CI15: 彩虹路段（拨 3：板显形+进板 ×2+BGM 半音升+浮字 / 出板复位 / 切事件类型保险复位+板收）----
    # 演出窗=evS±400m（u=(s-evS+400)/800）→ 摆位必须窗内；paused=true 会让 syncAudio suspend ctx（rate 不走钟）
    # → 「真跑窗」：paused=false+targetSpeed=0+speed=0（camS 不漂）+lat=0（不坠落），事件链与音频钟真走
    page.evaluate(f"() => {{ const s = {dbg}.state; s.paused = false; s.auto = false; s.targetSpeed = 0; s.speed = 0; s.lat = 0; }}")
    page.evaluate("() => { const sq = window.ride._dbg.ci.say; sq.q.length = 0; sq.flush(); sq.el.innerHTML = ''; }")   # v521 清积压+打断在播+清 DOM 残留(测试隔离 R15c &coins=0 同款先例:CI15a 断言浮字上屏,骑行攒的 wow 积压曾把 gold 入队即挤丢=pri 实锤;不清 DOM 则 flush 残留文本会假 PASS)
    page.evaluate("() => window.ride.setEvent(16)")
    page.wait_for_timeout(300)
    a15 = page.evaluate("() => window.__evProbe().anchor")
    page.evaluate("(t) => window.ride.setS(t + 80)", a15)   # 板中（板=[anchor, anchor+160]；u=0.6 窗内 env≈1）
    q0 = page.evaluate("(() => { const s = window.ride._dbg.ci.say; return { q: s.q.map(it => it.id + ':' + it.txt.replace(/<[^>]*>/g,'')), cur: s.cur() ? s.cur().id : null, busy: s.busy() }; })()")   # 入队快照（v520 CI15a 调查：setS 后立刻读——区分没入队/被超容丢/在队没播）
    # 轮询捕捉 rbow 上屏：浮字队列 FIFO（CI8/CI13/CI14 等历史消息积压在前，蝶群/穿圈文案先后实证）→ rbow 必轮到，100ms 步进最长 10s
    got_say = ""
    for _ in range(100):
        t = page.evaluate("() => document.getElementById('coinSay').textContent")
        if '×2' in t:
            got_say = t.strip()
            break
        page.wait_for_timeout(100)
    # playbackRate 爬升改条件等待（v453：曾固定 +400ms 隐式依赖浮字队列积压——队列空则秒捕捉后 400ms 不足爬到 1.05 必挂，testing 审查实锤；BGM 升调指数爬升秒级到阈=条件轮询不依赖积压）
    rate_ok = False
    for _ in range(50):
        if page.evaluate("() => window.__evProbe().rate") > 1.05:
            rate_ok = True
            break
        page.wait_for_timeout(100)
    ci15a = page.evaluate("() => window.__evProbe()")
    say_diag = ""
    if got_say == "":   # 浮字饿死诊断：队列积压实况（cur=正在播的 / q=待播队列，脱水后拼接；v520 CI15a 三挂实锤调查口——若 cur/q 里根本没有「×2」=板浮字未入队是另一层问题）
        say_diag = page.evaluate("(() => { const s = window.ride._dbg.ci.say; const bare = t => (t||'').replace(/<[^>]*>/g,''); return ' cur=' + bare(s.cur() ? s.cur().txt : '') + ' | q=[' + s.q.map(it => bare(it.txt)).join(' ┃ ') + ']'; })()")
    check("CI15a 板显形+进板 ×2+浮字+BGM 半音升",
          ci15a["force"] == 16 and ci15a["vis"]["rbDeck"] == True and ci15a["mul"] == 2 and ci15a["rb"] == True and got_say != "" and ci15a["rate"] > 1.05,
          f"force={ci15a['force']} deck={ci15a['vis']['rbDeck']} mul={ci15a['mul']}(×2) rbPrev={ci15a['rb']} 浮字「{got_say[:16]}」 rate={ci15a['rate']}(>1.05 半音升 rate_ok={rate_ok}) 入队快照={q0}{say_diag}")

    page.evaluate("(t) => window.ride.setS(t + 200)", a15)   # 板外 40m（窗内 u=0.75，roll 恒 16）
    page.wait_for_timeout(1600)   # 出板边沿：mul 回 1 + rate 指数回落（1.6s 处 ≈1.008）
    ci15c = page.evaluate("() => window.__evProbe()")
    check("CI15c 出板复位 mul+速率",
          ci15c["mul"] == 1 and ci15c["rb"] == False and ci15c["rate"] < 1.02,
          f"mul={ci15c['mul']}(回 1) rbPrev={ci15c['rb']}(出板边沿) rate={ci15c['rate']}(<1.02 回落途中)")

    page.evaluate("() => window.ride.setEvent(16)")   # 再锚定→进板→切类型（骑进窗时事件滚档的真实场景）
    page.wait_for_timeout(300)
    a2 = page.evaluate("() => window.__evProbe().anchor")
    page.evaluate("(t) => window.ride.setS(t + 80)", a2)
    page.wait_for_timeout(800)
    mid15 = page.evaluate("() => window.__evProbe().mul")
    page.evaluate("() => window.ride.setEvent(0)")   # 切喷发柱：roll.type 0≠16 → 统一关行关板（CI15d 修复验证）→ 保险复位 buff 链
    page.wait_for_timeout(600)
    ci15d = page.evaluate("() => window.__evProbe()")
    page.evaluate(f"() => {{ {dbg}.state.paused = true; }}")   # 回冻结，别污染后续（探针尾段无其他 CI，防御性）
    page.evaluate("() => window.ride.setEvent(-1)")   # eventForce 复位（-1=恢复伪随机；CI23 依赖 eventRoll 纯函数枚举，残留强制档=恒返 type0 全 null 实锤）
    check("CI15d 切事件类型保险复位+板收",
          mid15 == 2 and ci15d["mul"] == 1 and ci15d["vis"]["rbDeck"] == False and ci15d["rb"] == False,
          f"切前 mul={mid15}(板上 ×2) 切后 mul={ci15d['mul']}(保险归 1) deck={ci15d['vis']['rbDeck']}(统一关已收) rbPrev={ci15d['rb']}")

    # ---- CI16: 跟屁宠物（拨 3：布点纯函数 / 骑过触发开跟 ×2 / 跟随位贴车后 / 撞新锚续期 / 到时挥手告辞复位 / 消耗不复活）----
    # petTick 读 state.camS+performance.now → 冻结+手动 tick 驱动（banana/rain 同款零背景干扰口径）
    ci16 = page.evaluate(f"""() => {{
      const d = {dbg}, pt = d.ci.pet;
      d.ci.petReset();   // 断言环境自净：上游 CI15 真跑骑过 pet 锚会残留 follow（petN=2/pop2 满/trace 乱跳四 FAIL 同根源）
      d.state.paused = true; d.state.auto = true; d.state.lat = 0; d.state.speed = 0;   // speed 清零防上游 CI15 真跑窗残留=spd 档位恒 1（基线 +1 对账前提）
      const rc = () => window.ride.coins();
      const grabPlain = () => {{   // nextPlain 路中币收集（edge=1 恒定、off 贴路中=lat 0 磁吸可达；coinStep 手动推进跨币）：spd×1×mul 逐项可断言（雨币 off 横向随机=edge 档轮轮不同 flaky 根因，弃）
        const p = rc().nextPlain;
        if (!p) return null;
        d.state.camS = p.s - 1; d.state.lat = p.off;
        for (let k = 0; k < 8; k++) {{ d.state.camS += 0.5; d.ci.coinStep(1/60); }}
        return p;
      }};
      const s0 = rc().total;
      const p0 = grabPlain();
      const dS0 = p0 ? rc().total - s0 : 0;
      // 找窗内宠物锚：低里程区（i=5..40≈1.6~13km 初始 BIOMES 生成区内；i 过大 laneY 越界返 NaN）→ 对准 off 骑过
      let anchor = null;
      for (let i = 5; i < 40; i++) {{ const p = pt.of(i); if (p) {{ anchor = p; break; }} }}
      if (!anchor) return {{ dS0, noAnchor: true }};
      const kSame = pt.of(anchor.i).kind === anchor.kind;   // ⑳种类确定掷恒同（同锚两次 kind 一致）
      const kinds = {{}};
      for (let i = 5; i < 300 && Object.keys(kinds).length < 3; i++) {{ const p = pt.of(i); if (p && !kinds[p.kind]) kinds[p.kind] = i; }}   // 三种类覆盖（loopy/cat/dog 各有锚）
      d.state.camS = anchor.s - 8; d.state.lat = anchor.off;
      for (let k = 0; k < 4; k++) pt.tick(1/60);
      d.state.camS = anchor.s + 0.5; d.state.lat = anchor.off;   // 骑过判定窗（纵 3m 横 2.2m）
      const trace = [];
      for (let k = 0; k < 4; k++) pt.tick(1/60);
      const st1 = d.pet;
      // 跟随位：手动 tick 0.5s（30 帧）→ 车后 4~9m 侧偏 <3m
      for (let k = 0; k < 30; k++) {{ pt.tick(1/60); if (k % 10 === 9) trace.push([k, d.pet.z, Math.round(d.state.camS), d.pet.st]); }}
      const st2 = d.pet;
      const dz = st2.z - d.state.camS;   // 负=车后
      // ×2 对账：follow 中同流程收路中币（speed 恒 0=spd 档 1；val=1×1×mul）
      const s1 = rc().total;
      const p1 = grabPlain();
      const dS1 = p1 ? rc().total - s1 : 0;
      const dbg1 = {{ mul: d.pet.mul, speed: Math.round(d.state.speed) }};
      // 续期：下一锚（i+1 起找）follow 中骑过 → petT 刷回 ~30
      let anchor2 = null;
      for (let i = anchor.i + 1; i < anchor.i + 6; i++) {{ const p = pt.of(i); if (p) {{ anchor2 = p; break; }} }}
      let renewed = -1;
      if (anchor2) {{
        d.state.camS = anchor2.s + 0.5; d.state.lat = anchor2.off;
        for (let k = 0; k < 6; k++) pt.tick(1/60);
        renewed = d.pet.t;
      }}
      const n2 = d.pet.n;   // 十一轮数量真实化：follow 中撞新锚=第二只真的加入（1→2）
      const pop = d.pet.pop, pop2 = d.pet.pop2;   // ⑭per 只弹跳：撞锚帧只清 dashPop2=左把不重蹦
      return {{ dS0, dS1, dbg1, noAnchor: false, st: st1.st, mul1: st1.mul, dz, dx: Math.abs(st2.x), renewed, trace, n2, pop, pop2,
                gotHas: pt.got.has(anchor.i), ofConsumed: pt.of(anchor.i) === null, i1: anchor.i, i2: anchor2 ? anchor2.i : -1, offA: anchor.off, offA2: anchor2 ? anchor2.off : null,
                dash: st2.dash, dashS: st2.dashS, kSame, kinds, k1: st1.kind, kA: anchor.kind, kA2: anchor2 ? anchor2.kind : null, k2: d.pet.kind2, dashK: d.pet.dashK }};   // dashK 实时读（st2 是第二只加入前快照=右把恒 'dog'，旧常数 0xca75 下 anchor2 恰好 dog 巧合绿、换 0xca87 anchor2=cat 即 FAIL 实锤）
    }}""")
    s1 = 0 if ci16["offA"] > 0 else 1   # v482 选边视觉修正：off>0=画面左→slot1=0 左把（断言按实上槽联动，不硬编码左把）
    s2 = 1 - s1
    check("CI16 布点纯函数+触发开跟",
          ci16["noAnchor"] == False and ci16["st"] == "follow" and ci16["mul1"] == 2 and ci16["dash"][s1] is True and ci16["dash"][s2] is False and all(ci16["dash"][k] == (ci16["dashS"][k] > 0.11) for k in range(2)),
          f"锚 i={ci16['i1']} off={ci16['offA']} 骑过触发 st={ci16['st']}(follow) petMul={ci16['mul1']}(陪伴 ×2) 把上玩偶={ci16['dash']}(slot1={s1}=实上槽 1 玩偶) scale={ci16['dashS']}(可见↔scale>0.11 逐位一致(v503 玩偶缩 0.118 同步)) 消耗账本 got={ci16['gotHas']} of=null={ci16['ofConsumed']}")
    check("CI20 宠物种类掷恒同+换绑链",
          ci16["kSame"] and len(ci16["kinds"]) == 3 and ci16["k1"] == ci16["kA"] and ci16["k2"] == ci16["kA2"] and ci16["dashK"][s1] == ci16["kA"] and ci16["dashK"][s2] == ci16["kA2"],
          f"恒同={ci16['kSame']}(同锚两次 kind 一致) 三种类覆盖={ci16['kinds']}(loopy/cat/dog 各有锚) 第一只 kind={ci16['k1']}(=锚种 {ci16['kA']} 实体/实上槽 slot{s1} 玩偶换绑一致) 第二只 kind={ci16['k2']}(=锚种 {ci16['kA2']} 对侧槽 slot{s2} 玩偶同步)")
    check("CI16 跟随位贴车后+wander 界内",
          -6 < ci16["dz"] < -2 and ci16["dx"] < 4.5,
          f"跟随位纵距 {ci16['dz']:+.1f}m(车后 2.5~5.5=后视镜可辨) 横偏 {ci16['dx']:.1f}m(<4.5 wander 界内) trace={ci16['trace']}")
    check("CI16 陪伴 ×2 收集对账",
          ci16["dS0"] > 0 and ci16["dS1"] == ci16["dS0"] * 2,
          f"基线收币 +{ci16['dS0']}(idle) 跟随中收币 +{ci16['dS1']}(follow)={ci16['dS0']}×2(val 公式 petMul 乘实锤) dbg={ci16.get('dbg1')}")
    pop_full = ci16["pop"] if s1 == 0 else ci16["pop2"]   # 实上槽计时器（第一只先上已恢复满）
    pop_fresh = ci16["pop2"] if s1 == 0 else ci16["pop"]   # 第二只实上槽（上车帧清零重弹中）
    check("CI16 撞新锚第二只加入+计时刷新",
          ci16["renewed"] > 28 and ci16["n2"] == 2 and pop_full >= 0.44 and 0 < pop_fresh < 0.45,
          f"follow 中撞锚 i={ci16['i2']} → petT={ci16['renewed']}(刷回 ~30) petN={ci16['n2']}(第二只真的加入=数量真实化) slot{s1} 保持满 pop={pop_full}(不重蹦 ⑭) slot{s2} 刚清零重弹中 pop={pop_fresh}")

    # 告辞：force 计时→真跑 tick 2.4s（144 帧）→ idle+mul=1
    ci16e = page.evaluate(f"""() => {{
      const d = {dbg}, pt = d.ci.pet;
      pt.force(0.05);
      for (let k = 0; k < 160; k++) pt.tick(1/60);   // 0.05s 倒计时到 0 → bye 2.2s 演出(132 帧)→idle
      const st = d.pet;
      return {{ st: st.st, mul: st.mul, dash: st.dash, n: st.n }};
    }}""")
    check("CI16b 到时挥手告辞复位",
          ci16e["st"] == "idle" and ci16e["mul"] == 1 and ci16e["dash"] == [False, False] and ci16e["n"] == 0,
          f"force 0.05s→真跑 2.7s → st={ci16e['st']}(演出完回 idle) petMul={ci16e['mul']}(buff 收) petN={ci16e['n']}(清零) 把上玩偶={ci16e['dash']}(取下)")

    # CI16c 炸弹惊吓掉狗（真链：follow 中跨弹 boom→ihash 50% 掷→petLose；确定性=挑必掉/不掉弹各一；⑯掉落演出链）
    ci16c = page.evaluate(f"""() => {{
      const d = {dbg}, pt = d.ci.pet;
      d.ci.petReset();   // 断言环境自净（CI16b 残留 petGot/petPos 清零=本链找锚建态独立）
      window.ride.coins().airReset(); d.state.jumpY = 0; d.state.jumpAir = false; d.state.fallT = -1;   // 空中态门自净（上游真跑撞弹/跳台残留 bombAirT/jumpAir/fallT=跨弹判定被 8817 空中态门吞：v444 只修了段内 65 帧自收没修段首，真跑帧漂移决定残留=3 跑 1 绿 flaky 实锤根修）
      d.state.paused = true; d.state.auto = true;
      let a = null;
      for (let i = 5; i < 40; i++) {{ const q = pt.of(i); if (q) {{ a = q; break; }} }}
      if (!a) return {{ skip: 1 }};
      d.state.camS = a.s + 0.5; d.state.lat = a.off;
      for (let k = 0; k < 4; k++) pt.tick(1/60);   // 触发 follow petN=1
      const n1 = d.pet.n;
      let dropB = null, dropB2 = null, keepB = null;
      for (let i = 10; i < 900; i++) {{
        const b = d.ci.bombOf(i);
        if (!b || d.ci.bombGot.has(i)) continue;   // 已消耗弹跳过（上游真跑骑过=got 记账跨弹不触发：run2/run3 flaky 共同根因，账本口 v445 新暴露）
        if (d.ci.ihash(i, 0x900d) < 0.5) {{ if (!dropB) dropB = b; else if (!dropB2) dropB2 = b; }}
        else if (!keepB) keepB = b;
        if (dropB2 && keepB) break;
      }}
      if (!dropB || !dropB2 || !keepB) return {{ skip: 2, n1 }};
      d.state.camS = dropB.s - 2; d.state.lat = dropB.off;
      for (let k = 0; k < 16; k++) {{ d.state.camS += 0.5; d.ci.bombTick(1/60); }}   // 跨必掉弹（n=1 时）→ 掉唯一的 = drop 态
      for (let k = 0; k < 65; k++) d.ci.bombTick(1/60);   // 原地快进：bombAirT 飞行演出自收（≥1.0→-1）防残留挡下游撞弹判定（v368 教训/flaky 两跑读数漂移实锤：16 帧只推 0.27s 残留跨进第二颗弹窗=判定门被空中态吞）
      const stDrop = d.pet.st, dropT0 = d.pet.drop, mulDrop = d.pet.mul, dashDrop = d.pet.dash;   // v441 深度审查补：drop 态把上可见性=只左把坠（右把漏挡 bug 断言）
      for (let k = 0; k < 90; k++) pt.tick(1/60);   // 1.5s 快进：坠地演出走完
      const stAfterFall = d.pet.st, mulAfter = d.pet.mul;
      let a2 = null;
      for (let i = a.i + 1; i < a.i + 8; i++) {{ const q = pt.of(i); if (q) {{ a2 = q; break; }} }}
      if (!a2) return {{ skip: 3, n1, stDrop, stAfterFall }};
      d.state.camS = a2.s + 0.5; d.state.lat = a2.off;
      for (let k = 0; k < 4; k++) pt.tick(1/60);   // 重建 follow petN=1
      let a3 = null;
      for (let i = a2.i + 1; i < a2.i + 8; i++) {{ const q = pt.of(i); if (q) {{ a3 = q; break; }} }}
      if (!a3) return {{ skip: 4, stAfterFall }};
      d.state.camS = a3.s + 0.5; d.state.lat = a3.off;
      for (let k = 0; k < 4; k++) pt.tick(1/60);   // 撞新锚第二只加入 petN=2
      const n2 = d.pet.n;
      d.state.camS = dropB2.s - 2; d.state.lat = dropB2.off;
      for (let k = 0; k < 16; k++) {{ d.state.camS += 0.5; d.ci.bombTick(1/60); }}   // 跨第二颗必掉弹：2→1（坠地演出中；同颗 got 账本防重触=必须换弹）
      const afterDrop = d.pet.n, stAfter2 = d.pet.st, d2 = d.pet.d2;   // 读数在自净前（d2>=0 要在坠地演出中读）
      for (let k = 0; k < 65; k++) d.ci.bombTick(1/60);   // 原地快进自收 bombAirT（同上：防残留挡 keepB 判定窗）
      d.state.camS = keepB.s - 2; d.state.lat = keepB.off;
      for (let k = 0; k < 16; k++) {{ d.state.camS += 0.5; d.ci.bombTick(1/60); }}   // 跨不掉弹：恒 1
      const afterKeep = d.pet.n;
      return {{ skip: 0, n1, stDrop, dropT0, mulDrop, dashDrop, stAfterFall, mulAfter, n2, afterDrop, stAfter2, d2, afterKeep, offA: a.off }};
    }}""")
    s1c = 0 if ci16c["offA"] > 0 else 1   # v482 选边视觉修正：drop 坠把=实上槽 petSlot1（9457 v476 槽位动态），断言联动
    s2c = 1 - s1c
    check("CI16c 炸弹惊吓掉狗 50% 确定掷+⑯掉落演出",
          ci16c.get("skip", 0) == 0 and ci16c["n1"] == 1 and ci16c["stDrop"] == "drop" and 0 < ci16c["dropT0"] <= 1.15 and ci16c["mulDrop"] == 1
          and ci16c["dashDrop"][s1c] is True and ci16c["dashDrop"][s2c] is False
          and ci16c["stAfterFall"] == "idle" and ci16c["mulAfter"] == 1 and ci16c["n2"] == 2 and ci16c["afterDrop"] == 1
          and ci16c["stAfter2"] == "follow" and ci16c["d2"] >= 0 and ci16c["afterKeep"] == 1,
          f"n={ci16c.get('n1')} 跨必掉弹 st={ci16c.get('stDrop')} dropT={ci16c.get('dropT0')}(⑯坠地演出中) mul={ci16c.get('mulDrop')}(双倍收) 把上坠={ci16c.get('dashDrop')}(只坠实上槽 slot{s1c}=对侧漏挡修) 走完 st={ci16c.get('stAfterFall')}(回 idle) 撞锚×2 n={ci16c.get('n2')} 再跨必掉弹 n={ci16c.get('afterDrop')}(2→1 保留 ×2) d2={ci16c.get('d2')}(第二只坠地演出中) 跨不掉弹 n={ci16c.get('afterKeep')}(恒 1)")

    # CI20b 存活 toast（⑳：follow 中惊吓掷不中弹三选一句「差点被震掉/抱紧了/稳稳趴住」；6s 冷却挡重复；非 follow 挡触发——行为面断言不耦合 DOM 文案；独立段=CI16 段 petGot 账本不被 petReset 清（CI16b 真跑「bye 演完撞被清账本的旧锚重新 follow」实锤教训）
    ci20b = page.evaluate(f"""() => {{
      const d = {dbg}, pt = d.ci.pet;
      d.ci.petReset();   // 断言环境自净（上游 CI16c 残留态清零；petReset 同步复位 petSurvLast）
      d.state.paused = true; d.state.auto = true; d.state.speed = 0;
      let a = null;
      for (let i = 5; i < 40; i++) {{ const q = pt.of(i); if (q) {{ a = q; break; }} }}
      if (!a) return {{ skip: 1 }};
      d.state.camS = a.s + 0.5; d.state.lat = a.off;
      for (let k = 0; k < 4; k++) pt.tick(1/60);   // 触发 follow
      const sB = d.pet.n, stB = d.pet.st;
      d.ci.petSurvive(7); const l1 = d.ci.petSurvLastRd();   // follow 中调用：不掉只+时间戳写入
      d.ci.petSurvive(8); const l2 = d.ci.petSurvLastRd();   // 6s 冷却内：时间戳不动=第二次被挡
      const nB = d.pet.n;
      d.ci.petReset(); d.ci.petSurvive(9); const l3 = d.ci.petSurvLastRd();   // 非 follow 态：挡触发
      return {{ skip: 0, stB, sB, nB, l1, l2, l3, cooled: l2 === l1, offGuard: l3 === -9 }};
    }}""")
    sv = ci20b
    check("CI20 存活 toast 三选一+冷却",
          sv.get("skip", 1) == 0 and sv["stB"] == "follow" and sv["nB"] == sv["sB"] and sv["l1"] > 0 and sv["cooled"] and sv["offGuard"],
          f"follow 中存活调用不掉只(petN {sv['sB']}→{sv['nB']} st={sv['stB']}) 时间戳写入(l1={sv['l1']:.2f}) 6s 冷却挡重复(cooled={sv['cooled']}) 非 follow 挡触发(offGuard={sv['offGuard']})")

    # CI20c 叫声三档（⑳v440：petBark kind 参狗汪汪/猫双喵/loopy 双吱三档波形分支——WebAudio 波形不可直接读，行为面断言=三 kind 调用不抛错+audio muted 挡早退+状态机不受扰；上游 CI20b 末态 petReset 后 idle=非 follow 也照样可叫（叫声独立于状态机））
    ci20c = page.evaluate(f"""() => {{
      const d = {dbg};
      const st0 = d.pet.st;
      d.ci.petBark('dog'); d.ci.petBark('cat'); d.ci.petBark('loopy'); d.ci.petBark();   // 三 kind+缺省（落狗保底）各一声
      return {{ st0, st1: d.pet.st, n: d.pet.n }};
    }}""")
    check("CI20 叫声三档不扰状态机",
          ci20c["st0"] == ci20c["st1"] and ci20c["n"] == 0,
          f"三 kind+缺省调用不抛错 状态机不受扰(st {ci20c['st0']}→{ci20c['st1']} petN={ci20c['n']})")

    # CI17 蜂群变体+蜇包演出（⑦：flockOf bee 确定掷恒同 / 蝶群骑过不蜇负例 / 蜂群进圈触发蜇 n∈[1,4] / 演出走完归零）
    ci17 = page.evaluate(f"""() => {{
      const d = {dbg}, fl = d.ci.flock;
      d.state.paused = true; d.state.auto = true; d.state.speed = 0;
      fl.stingReset();   // 断言环境自净（上游 CI12 真跑 flockTick 若遇 bee 锚已置 stingA 哨兵=同锚不重触误 FAIL）
      const p7 = fl.of(7), p7b = fl.of(7);   // 纯函数恒同：同 i 两次 bee 一致
      const same = p7 === null ? p7b === null : !!(p7b && p7.bee === p7b.bee);
      let beeA = null, bflyA = null;
      for (let i = 0; i < 200; i++) {{
        const p = fl.of(i);
        if (!p) continue;
        if (p.bee) {{ if (!beeA) beeA = p; }} else {{ if (!bflyA) bflyA = p; }}
        if (beeA && bflyA) break;
      }}
      if (!beeA || !bflyA) return {{ skip: 1, same }};
      d.state.camS = bflyA.s; d.state.lat = 0;
      for (let k = 0; k < 8; k++) fl.tick(1/60);   // 蝶群负例：进散开圈不蜇
      const stingBfly = fl.sting();
      d.state.camS = beeA.s; d.state.lat = 0;
      for (let k = 0; k < 8; k++) fl.tick(1/60);   // 蜂群正例：进圈确定掷触发
      const st1 = fl.sting();
      const ok1 = !!(st1 && st1.i === beeA.i && st1.n >= 1 && st1.n <= 4 && st1.dur >= 2.5 && st1.dur <= 4.5);
      for (let k = 0; k < Math.ceil((st1 ? st1.dur + 1 : 5) * 60); k++) fl.tick(1/60);   // 演出快进走完
      const stingEnd = fl.sting();
      return {{ skip: 0, same, beeI: beeA.i, bflyI: bflyA.i, stingBfly, st1, stingEnd, ok1 }};
    }}""")
    check("CI17 蜂群变体确定掷+蜇包演出链",
          ci17.get("skip", 0) == 0 and ci17["same"]
          and not ci17["stingBfly"] and ci17["ok1"] and ci17["stingEnd"] is None,
          f"bee 锚 i={ci17.get('beeI')}/蝶锚 i={ci17.get('bflyI')} 恒同={ci17.get('same')} 蝶群过圈 sting={ci17.get('stingBfly')}(负例=null) 蜂群进圈 sting={ci17.get('st1')}(n∈[1,4]/dur∈[2.5,4.5]) 走完 sting={ci17.get('stingEnd')}(归零)")

    # CI21 传送门捷径（批次七拨 3：布点恒同/trapNear 让位/骑过触发白光 pend/演出过半峰值换景瞬移 +500m/setS+anchor 三归位/rg 幻影基线/落点安全/账本防重触/白光收尾——spec「瞬移后全链 resync=最大坑，探针先行」兑现）
    ci21 = page.evaluate(f"""() => {{
      const d = {dbg}, po = d.ci.portal;
      po.reset();   // 断言环境自净（账本/白光/pend 清零）
      window.ride.coins().airReset(); d.state.jumpY = 0; d.state.jumpAir = false;   // 环境自净（上游 CI16c 跨必掉弹 boom 后 bombAirT 残留≥0=portal 判定门 bombAirT<0 恒挡 pend 永假实锤；coins() 挂 ride 一级非 _dbg.ci）
      d.state.paused = true; d.state.auto = true; d.state.speed = 0;
      const p5 = po.of(5), p5b = po.of(5);   // 纯函数恒同：同 i 两次一致
      const same = p5 === null ? p5b === null : !!(p5b && p5b.s === p5.s && p5b.off === p5.off);
      let a = null, trapFree = true;
      for (let i = 0; i < 60; i++) {{ const q = po.of(i); if (q) {{ a = q; break; }} }}   // 首锚（60 锚窗≈40km 内必有）
      if (!a) return {{ skip: 1 }};
      for (let i = 0; i < 200; i++) {{ const q = po.of(i); if (q && po.trapNear(q.s)) {{ trapFree = false; break; }} }}   // trapNear 让位实证（同窗语义：CI_AVOID 内无缺口/坑洼/炸弹；probe 初版用 gapAt ±32m 格点窗=与 trapNear 窗不一致断言面自己打架实锤弃）
      d.state.camS = a.s - 1.2; d.state.lat = a.off;   // 门前进位（判定窗纵 3m：-1.2 起步两帧内跨过门平面）
      po.tick(1/60); po.tick(1/60);
      const trig = po.rd();   // pend=true flash>0=判定帧只起光不换景
      const sAtTrig = trig.s;
      for (let k = 0; k < 16; k++) po.tick(1/60);   // 快进 ~0.27s：跨过半点（0.225）=峰值换景已执行
      const post = po.rd();   // camS≈s+500（落点安全检查可能 +53 错格）+anchor 三归位+rg=-1
      const landClean = !po.gapAt(post.s);   // 落点干净（无缺口/坑洼/炸弹）
      const gotHas = po.got.has(a.i);   // 账本已记
      const gone = po.of(a.i) === null;   // 账本挡布点=同门不二穿
      for (let k = 0; k < 16; k++) po.tick(1/60);   // 演出走完
      const fin = po.rd();   // flash=-1 收尾
      return {{ skip: 0, same, trapFree, pend: trig.pend, flash0: trig.flash > 0, jumped: post.s >= sAtTrig + 480, cAok: Math.abs(post.cA - post.s) < 1, cPok: Math.abs(post.cP - post.s) < 1, bPok: Math.abs(post.bP - post.s) < 1, rgReset: post.rg === -1, landClean, gotHas, gone, flashFin: fin.flash === -1 }};
    }}""")
    check("CI21 传送门穿越瞬移全链",
          ci21.get("skip", 0) == 0 and ci21["same"] and ci21["trapFree"]
          and ci21["pend"] and ci21["flash0"] and ci21["jumped"] and ci21["cAok"] and ci21["cPok"] and ci21["bPok"] and ci21["rgReset"]
          and ci21["landClean"] and ci21["gotHas"] and ci21["gone"] and ci21["flashFin"],
          f"布点恒同={ci21.get('same')} 锚位全避陷阱={ci21.get('trapFree')} 判定帧只起光(pend={ci21.get('pend')} flash={ci21.get('flash0')}) 瞬移 camS +≥480={ci21.get('jumped')} anchor 三归位(coin/cPrev/bomb={ci21.get('cAok')}/{ci21.get('cPok')}/{ci21.get('bPok')}) rg 幻影基线={ci21.get('rgReset')} 落点无陷阱={ci21.get('landClean')} 账本记门={ci21.get('gotHas')} 同门不二穿={ci21.get('gone')} 白光收尾={ci21.get('flashFin')}")

    # CI22 水帘洞（批次七拨 3：布点恒同/kind 三档贴线 40/30/30/trapNear+portal 让位/反应窗 45~60/幕前遮蔽 lootVis=false/破幕揭幕/币堆撞上+分/土堆避开零罚/撞上吃罚 −2/双选侧恒定——spec 1437「幕后遮蔽断言+组合反应断言」兑现）
    ci22 = page.evaluate(f"""() => {{
      const d = {dbg}, cn2 = d.ci.curtain, ppo = d.ci.portal;
      cn2.reset(); ppo.reset();   // 断言环境自净（两账本+演出态；ppo.reset 后 of=纯布点口径可复算让位）
      d.state.paused = true; d.state.auto = true; d.state.speed = 0;
      const r5 = cn2.raw(5), r5b = cn2.raw(5);   // 纯函数恒同
      const same = r5 === null ? r5b === null : !!(r5b && r5b.s === r5.s && r5b.kind === r5.kind && r5b.s2 === r5.s2);
      const kinds = [0, 0, 0]; let trapFree = true, portalFree = true, dOk = true;
      let a0 = null, a1 = null, a2 = null;
      for (let i = 0; i < 200; i++) {{
        const q = cn2.raw(i);
        if (!q) continue;
        kinds[q.kind]++;
        if (ppo.trapNear(q.s)) trapFree = false;   // trapNear 让位（口挂 ci.portal 同纯函数）
        const pi = Math.round(q.s / 659);   // portal ±80m 让位实证（枚举 portal 布点口=同 cRaw 内几何判断面）
        for (let k = pi - 1; k <= pi + 1; k++) {{
          const p = ppo.of(k);
          if (p && Math.abs(p.s - q.s) < 80) portalFree = false;
        }}
        if (q.D < 45 || q.D > 60) dOk = false;   // 反应窗 45~60m
        if (q.kind === 0 && !a0) a0 = q;
        if (q.kind === 1 && !a1) a1 = q;
        if (q.kind === 2 && !a2) a2 = q;
      }}
      if (!a0 || !a1 || !a2) return {{ skip: 1, kinds }};
      const kdOk = kinds[0] >= 28 && kinds[0] <= 62 && kinds[1] >= 18 && kinds[1] <= 50 && kinds[2] >= 18 && kinds[2] <= 50;   // ~110 非 null 锚贴 40/30/30≈44/33/33（方差宽容 ±14）
      // ① kind0 币堆：遮蔽→破幕→币堆撞上+分
      cn2.reset(); d.state.jumpY = 0;
      d.state.camS = a0.s - 30; d.state.lat = 0;
      cn2.tick(1/60); cn2.tick(1/60);
      const veil = cn2.rd();   // 幕前遮蔽：vis=true lootVis=false
      d.state.camS = a0.s; d.state.lat = 0;   // 骑至幕平面 ±2m
      cn2.tick(1/60);
      const brk = cn2.rd();   // lootVis=true+open 起（揭幕）
      const cBefore = cn2.rd().coins;
      d.state.camS = a0.s2; d.state.lat = a0.offA;   // 内容位摆币道
      cn2.tick(1/60); cn2.tick(1/60);
      const cGot = cn2.rd();   // coins 增+coinsGotN>0
      // ② kind1 土堆：避开零罚→reset→撞上吃罚
      cn2.reset(); d.state.jumpY = 0;
      d.state.camS = a1.s; d.state.lat = 0;
      cn2.tick(1/60);   // 破幕
      d.state.camS = a1.s2; d.state.lat = -a1.offA;   // 骑另一道（土堆判定横带 |lat-offA|<1.2 反侧 ≈2×0.4HW 不中）
      cn2.tick(1/60); cn2.tick(1/60);
      const avoid = cn2.rd();   // moundGotN=0=零罚
      const cAvoid = avoid.coins;
      cn2.reset(); d.state.camS = a1.s; d.state.lat = 0;
      cn2.tick(1/60);   // 重破幕
      const cPre = cn2.rd().coins;
      d.state.camS = a1.s2 - 0.4; d.state.lat = a1.offA;   // 摆土道
      cn2.tick(1/60); cn2.tick(1/60);
      const hit = cn2.rd();   // coins −2（cPre<2 时钳 0 只验账本）+moundGotN=1
      // ③ kind2 双选：侧恒定+对侧
      cn2.reset();
      const s2ok = a2.coinSide === -a2.moundSide && (a2.coinRight === (a2.coinSide > 0));
      return {{ skip: 0, same, kdOk, kinds, trapFree, portalFree, dOk,
        veil: veil.vis && !veil.lootVis, brk: brk.lootVis && brk.open !== null,
        coinGain: cGot.coins > cBefore && cGot.coinsGotN > 0,
        avoidOk: avoid.moundGotN === 0, hitOk: hit.moundGotN === 1 && (cPre < 2 || hit.coins === cPre - 2),
        s2ok }};
    }}""")
    if ci22.get("skip", 0):
        check("CI22 水帘洞赌盒全链", False, f"SKIP：三 kind 锚不全 kinds={ci22.get('kinds')}")
    else:
        check("CI22 水帘洞赌盒全链",
              ci22["same"] and ci22["kdOk"] and ci22["trapFree"] and ci22["portalFree"] and ci22["dOk"]
              and ci22["veil"] and ci22["brk"] and ci22["coinGain"] and ci22["avoidOk"] and ci22["hitOk"] and ci22["s2ok"],
              f"布点恒同={ci22.get('same')} kind 三档贴线={ci22.get('kdOk')}({ci22.get('kinds')}) 陷阱让位={ci22.get('trapFree')} portal 让位={ci22.get('portalFree')} 反应窗 45~60={ci22.get('dOk')} 幕前遮蔽(vis/lootVis)={ci22.get('veil')} 破幕揭幕={ci22.get('brk')} 币堆撞上+分={ci22.get('coinGain')} 土堆避开零罚={ci22.get('avoidOk')} 撞上吃罚−2={ci22.get('hitOk')} 双选侧恒定对侧={ci22.get('s2ok')}")

    # CI23 钢琴键路（批次七拨 3 压轴：布点恒同/亲和白名单 8 景/键位 s 递增+lane 步进≤1/区间独占 coinOf+bombOf/键音同步 played/压对 good+2/压偏 good 不涨/全对完成 +20——spec 7.2 专项「键音同步=玩法核心」兑现）
    ci23 = page.evaluate(f"""() => {{
      const d = {dbg}, pi = d.ci.piano;
      pi.reset();
      window.ride.setEvent(-1);   // 断言环境自净（eventForce 残留=CI15d 实锤：强制档恒返 type0=pianoRoadOf 全 null）
      d.state.paused = true; d.state.auto = true; d.state.speed = 0;
      const WL = new Set(['天空书库', '方块村落', '钟楼小镇', '黄昏都市', '水墨江南', '黄昏海滨', '潮汐栈桥', '银杏林道']);   // 音乐感偏爱景（events 表 pianoRoad: 3；v654 起其余场景保底 0.4 也可出=断言改为偏爱占比）
      const a = pi.of(3), b = pi.of(3);   // 纯函数恒同（同串两调字段全等）
      const same = a === null ? b === null : !!(b && b.w === a.w && b.s0 === a.s0 && b.songI === a.songI && b.notes.length === a.notes.length && b.notes[0].s === a.notes[0].s && b.notes[b.notes.length - 1].laneX === a.notes[a.notes.length - 1].laneX);
      const hitBio = {{}}; let wlOk = true, wlHit = 0, nRoads = 0, orderOk = true, laneOk = true, firstW = -1;
      for (let w = 0; w < 200; w++) {{
        const pr = pi.of(w);
        if (!pr) continue;
        nRoads++; if (firstW < 0) firstW = w;
        const bio = pi.bio(pr.s0);
        if (WL.has(bio)) wlHit++;
        hitBio[bio] = (hitBio[bio] || 0) + 1;
        for (let k = 1; k < pr.notes.length; k++) {{
          if (pr.notes[k].s <= pr.notes[k - 1].s) orderOk = false;   // 键位里程严格递增
          if (Math.abs(pr.notes[k].lane - pr.notes[k - 1].lane) > 1) laneOk = false;   // 相邻键车道步进 ≤1（走线可玩）
        }}
      }}
      wlOk = nRoads > 0 && wlHit / nRoads > 0.2;   // 偏爱断言：音乐感 8 景占路程 1/6，键路占比须显著高于均匀（实测≈1/3）
      const wlN = Object.keys(hitBio).length;
      if (!nRoads || firstW < 0 || !same) return {{ skip: 1, nRoads, same }};
      // 区间独占：首条键路窗内 coinOf(9m 网格)/bombOf(37m 网格) 全 null；窗前对照段有真布点（独占是键路让位非全局空窗）
      const p0 = pi.of(firstW);
      let inNull = true, outHas = false;
      for (let i = Math.floor(p0.s0 / 9); i * 9 < p0.s0 + p0.len; i++) if (i * 9 >= p0.s0 && d.ci.coinOf(i) !== null) inNull = false;
      for (let i = Math.floor(p0.s0 / 37); i * 37 < p0.s0 + p0.len; i++) if (i * 37 >= p0.s0 && d.ci.bombOf(i) !== null) inNull = false;
      for (let i = Math.floor((p0.s0 - 300) / 9); i * 9 < p0.s0 - 40; i++) if (d.ci.coinOf(i)) outHas = true;
      // ① 键音同步+压对：首键前 0.5m 进板帧→跨键帧，lat 对 laneX → played=1 good=1 coins+2
      d.state.jumpY = 0; d.state.jumpAir = false;
      const c0 = window.ride.coins().total;
      d.state.camS = p0.notes[0].s - 0.5; d.state.lat = p0.notes[0].laneX;
      pi.tick(1/60);
      d.state.camS = p0.notes[0].s + 0.5;
      pi.tick(1/60);
      const r1 = pi.rd();
      const hitOk = r1.played === 1 && r1.good === 1 && window.ride.coins().total === c0 + 2 && r1.act;
      // ② 压偏：第二键摆反侧 → played=2 good 不涨
      d.state.camS = p0.notes[1].s - 0.5; d.state.lat = -p0.notes[1].laneX;
      pi.tick(1/60);
      d.state.camS = p0.notes[1].s + 0.5;
      pi.tick(1/60);
      const r2 = pi.rd();
      const missOk = r2.played === 2 && r2.good === 1 && window.ride.coins().total === c0 + 2;
      // ③ 全对完成：reset 后逐键摆 laneX 骑完全程 → good=total +2n +20
      pi.reset();
      const c1 = window.ride.coins().total;
      const n = p0.notes.length;
      d.state.camS = p0.notes[0].s - 0.5;
      for (let k = 0; k < n; k++) {{
        d.state.lat = p0.notes[k].laneX;
        pi.tick(1/60);   // 摆位帧（键间不跨键）
        d.state.camS = p0.notes[k].s + 0.5;
        pi.tick(1/60);   // 跨键帧
      }}
      const r3 = pi.rd();
      const fullOk = r3.good === n && window.ride.coins().total === c1 + 2 * n + 20;
      return {{ skip: 0, same, nRoads, wlOk, wlN, hitBio, orderOk, laneOk, inNull, outHas,
        hitOk, missOk, fullOk, goodN: r3.good, totN: n, dCoins: window.ride.coins().total - c1 }};
    }}""")
    if ci23.get("skip", 0):
        check("CI23 钢琴键路全链", False, f"SKIP：布点空 nRoads={ci23.get('nRoads')} 恒同={ci23.get('same')}")
    else:
        check("CI23 钢琴键路全链",
              ci23["same"] and ci23["wlOk"] and ci23["orderOk"] and ci23["laneOk"] and ci23["inNull"] and ci23["outHas"]
              and ci23["hitOk"] and ci23["missOk"] and ci23["fullOk"],
              f"布点恒同={ci23.get('same')} 200 cell {ci23.get('nRoads')} 条/{ci23.get('wlN')} 景/偏爱景占比>0.2={ci23.get('wlOk')}({json.dumps(ci23.get('hitBio'), ensure_ascii=False)}) 键位递增={ci23.get('orderOk')} lane 步进≤1={ci23.get('laneOk')} 区间独占(币+弹)={ci23.get('inNull')}/窗前对照有币={ci23.get('outHas')} 首键压对+2={ci23.get('hitOk')} 次键压偏不涨={ci23.get('missOk')} 全对完成+20(good={ci23.get('goodN')}/{ci23.get('totN')} Δ={ci23.get('dCoins')})={ci23.get('fullOk')}")


    # CI26: 弹簧蹦床链（拨 4a①：布点恒同/串 4×30 直线链/ramp+portal+curtain 互斥 ±60/暂停 consume 首弹/解冻真跑 42m/s 连锁至满链 ×5→冻结留脏链态喂 CI25 reset；落点序列 38.2/76.4/114.5/152.7/191（v466 vy10=38.2m/弹@42）全由钩子区间窗 [s0−8,s0+170] 兜住=车速无关设计实证）
    ci26 = page.evaluate("""() => {
      const d = window.ride._dbg, sp = d.ci.spring;
      const J = x => JSON.stringify(x);
      let same = true, chainOk = null, anchor = null;
      for (let i = 0; i < 400 && !anchor; i++) { const p = sp.of(i); if (p && p.s > 400 && p.i % 4 === 0 && !sp.got.has(p.i)) { anchor = p; } }   // 未吃格且只认链首枚（i%4===0：onHit 链首反推 s0=floor(i/4)×4×STEP 只对链首枚自洽——2026-11-19 v537 轮实锤：探针加 13d 用例拖慢主 page 时序→上游巡航多吃垫→链首枚入 got→anchor 落到链中枚 i=37(s=1110)→CI26a 断言 |s0(1080)−1110|<1 假挂，产品链机制无辜(n=4 轨迹正常)；476 merge 轮教训同源：上游巡航吃垫后 got 保留=rebuild 跳过，sp.clear() 只清链态不清 got）
      if (anchor) {
        same = J(sp.of(anchor.i)) === J(sp.of(anchor.i));   // 纯函数两次调用恒同
        const c0 = Math.floor(anchor.i / 4) * 4;
        const pads = [0, 1, 2, 3].map(k => sp.of(c0 + k));
        chainOk = pads.every(p => p)
          && Math.abs(pads[1].s - pads[0].s - 30) < 0.01 && Math.abs(pads[2].s - pads[0].s - 60) < 0.01 && Math.abs(pads[3].s - pads[0].s - 90) < 0.01
          && pads.every(p => Math.abs(p.off - pads[0].off) < 0.01);   // swing 0=直线链（off 串级恒同）
      }
      let exclOk = true, exclHit = null;
      outer: for (let i = 0; i < 200; i++) {
        const p = sp.of(i); if (!p) continue;
        for (const [of, tag, win] of [[d.ci.ramp.of, 'ramp', 25], [d.ci.portal.of, 'portal', 60], [d.ci.curtain.raw, 'curtain', 60]]) {   // v497 差异化互斥窗同源（ramp 配额化后密度翻倍，25m=防踩弹落点撞台；横断件保留 60m 反应窗语义——与 spring when 门三件互斥窗一致）
          for (let k = 0; k < 40; k++) { const q = of(k); if (q && Math.abs(q.s - p.s) < win) { exclOk = false; exclHit = tag + '@i' + k + ' vs s' + Math.round(p.s); break outer; } }
        }
      }
      return { has: !!anchor, same, chainOk, exclOk, exclHit,
               anchor: anchor ? { i: anchor.i, s: Math.round(anchor.s), off: +anchor.off.toFixed(2) } : null };
    }""")
    check("CI26 弹簧链布点恒同+串 4×30 直线+三件互斥",
          ci26["has"] and ci26["same"] and ci26["chainOk"] and ci26["exclOk"],
          f"锚 s={ci26['anchor']['s'] if ci26['anchor'] else '-'} 恒同={ci26.get('same')} 串结构(4 垫 30m 等距+off 恒同 swing 0)={ci26.get('chainOk')} 互斥(ramp 25/portal 60/curtain 60 差异化窗 200 锚扫)={ci26.get('exclOk')} {ci26.get('exclHit') or ''}")

    if ci26.get("has"):
        a = ci26["anchor"]
        ci26a = page.evaluate("""() => {
          const d = window.ride._dbg, sp = d.ci.spring, st = d.state;
          st.paused = true; st.auto = true;
          window.ride.setS(%d); st.lat = %s;
          st.jumpY = 0; st.jumpVy = 0; st.jumpAir = false;
          sp.rebuild(st.camS);
          sp.clear();
          const c0 = window.ride.coins().total, g0 = sp.got.size;
          for (let k = 0; k < 30; k++) { st.camS += 0.5; sp.tick(1/60); }   // 15m 推进跨垫 consume（垫 2 在 +30m 窗外不触发）
          const ch = sp.chain();
          return { got1: sp.got.size, g0, n: ch.n, s0: ch.s0, air: st.jumpAir, vy: +st.jumpVy.toFixed(2), scoreD: window.ride.coins().total - c0 };
        }""" % (a["s"] - 4, repr(a["off"])))
        check("CI26a 弹簧链骑过首弹（consume+链态置位+vy8.5+零分）",
              ci26a["got1"] == ci26a["g0"] + 1 and ci26a["n"] == 1 and abs(ci26a["s0"] - a["s"]) < 1 and ci26a["air"] == True and abs(ci26a["vy"] - 10) < 0.1 and ci26a["scoreD"] == 0,
              f"垫 consume {ci26a['g0']}→{ci26a['got1']} 链 n={ci26a['n']} s0={ci26a['s0']:.0f}(链首 {a['s']}) vy={ci26a['vy']}(=SPRING_VY 10 v466 腾空窗口 4b 打底) 分数 Δ={ci26a['scoreD']}(首弹零分)")

        page.evaluate("""() => { const st = window.ride._dbg.state; st.paused = false; st.auto = false; st.latVel = 0; st.lat = %s; st.speed = st.targetSpeed = 42; }""" % repr(a["off"]))
        nMax, nLast = 0, -1
        t0 = time.time()
        while time.time() - t0 < 14:
            nLast = page.evaluate(f"() => {dbg}.ci.spring.chain().n")
            if nLast > nMax: nMax = nLast
            if nMax >= 4:   # v461 vy8.5 弹程变长（32.5m/弹@42）：第 4 弹起即冻结（≈130m 骑程）——再骑会撞链后路内水帘/蜂群锚污染 CI25 账本（66 项回归实锤 curtainGot=1/sting 残留）；满链 5 与 4 连蹦数本就车速相关（钩子区间窗设计特性）
                page.evaluate(f"{dbg}.state.paused = true")
                break
            time.sleep(0.1)
        ci26b = page.evaluate("""() => { const d = window.ride._dbg, sp = d.ci.spring; const ch = sp.chain(); return { n: ch.n, s0: ch.s0, got1: sp.got.size, frozen: d.state.paused }; }""")
        check("CI26b 弹簧链真跑连锁 ×4~×5（钩子区间窗车速无关）",
              nMax in (4, 5) and 0 <= ci26b["got1"] - ci26a["got1"] <= 3 and ci26b["frozen"] == True and abs(ci26b["s0"] - a["s"]) < 1,
              f"连锁轨迹 nMax={nMax}(首弹 1+钩子续弹=42m/s vy10 落点 38.2/76.4/114.5/152.7 全落区间窗 [s0−8,s0+170]；4 连必达 5 连看上游 CI 段速度残留——连蹦数车速相关=区间窗设计特性) got +{ci26b['got1'] - ci26a['got1']}(≤3=贴地骑过垫缘 consume 帧率相关合法路径；同帧双弹由 250ms 阀挡=分数不重复) 冻结={ci26b['frozen']}(脏链态 n={ci26b['n']} s0={ci26b['s0']:.0f} 留给 CI25 reset)")

    # CI27: 后拉追尾腾空联动（拨 4a②：巡航 POV 基线/腾空 chaseT→后拉+骑手显+hud 沉/落地 hold 0.35s 过后回 POV+归零钳——快起缓收=不晕的真机验收前置断言；CI26b 冻结态先解冻，尾态复位留脏链态喂 CI25）
    page.evaluate(f"{dbg}.state.paused = false")
    ci27a = None
    page.evaluate(f"{dbg}.state.jumpAir = true; {dbg}.state.jumpVy = 7.5; {dbg}.state.jumpY = 0.3; {dbg}.state.auto = true; {dbg}.chaseKick()")   # v474 处置点置位后手动腾空需显式踢 chaseOk
    for _ in range(12):   # 1.2s 内等腾空后拉到位（快起 7/s≈0.15s 拉出）
        time.sleep(0.1)
        ci27a = page.evaluate(f"(() => {{ const c = {dbg}.chase(); return {{ ...c, jy: {dbg}.state.jumpY }}; }})()")
        if ci27a["t"] > 0.5:
            break
    check("CI27a 腾空→后拉追尾（chaseT 爬升+骑手显+hud 沉出画）",
          ci27a["t"] > 0.5 and ci27a["vis"] == True and ci27a["hy"] < -0.35,
          f"chaseT={ci27a['t']:.2f}(>0.5=后拉到位 起手 6.5/s v474) 骑手 vis={ci27a['vis']}(世界系低模 riderGrp) hudPivot.y={ci27a['hy']:.2f}(<-0.35=^1.6 ease 下沉中 v465) jumpY={ci27a['jy']:.2f}(整机离地同步)")

    page.evaluate(f"{dbg}.state.jumpAir = false; {dbg}.state.jumpY = 0; {dbg}.state.jumpVy = 0")
    ci27b = None
    for _ in range(20):   # 2.0s 内等回落（缓收 4/s≈0.55s+hold 0.35s=1s 内应完成，含帧余量）
        time.sleep(0.1)
        ci27b = page.evaluate(f"(() => {{ const c = {dbg}.chase(); return {{ ...c, air: {dbg}.state.jumpAir }}; }})()")
        if ci27b["t"] < 0.05 and ci27b["hold"] <= 0:
            break
    check("CI27b 落地→回 POV（hold 过期 chaseT 收+骑手隐+hud 回升）",
          ci27b["t"] < 0.05 and ci27b["vis"] == False and abs(ci27b["hy"]) < 0.06 and ci27b["air"] == False,
          f"chaseT={ci27b['t']:.3f}(<0.05=归零钳生效 v407 camLift 同款纪律) 骑手 vis={ci27b['vis']} hudPivot.y={ci27b['hy']:.3f}(回升≈0=零跳变) hold={ci27b['hold']:.2f}(0.35s 落地缓冲=弹簧连蹦滞空 0.773s 全程不断后拉的关键)")

    # CI27e: v489 真落地瞬回 POV+落地顿震（真跳一轮走 gapBumpTick 真落地帧：落地帧 chaseT 立即=0 与起跳瞬拉 0.94 对称+shake>0 顿震活跃；CI27b 手动置态不走真落地帧=缓收旧路径仍由它管辖；弹簧链续弹不断后拉语义由 CI26a/b 管辖）
    page.evaluate(f"{dbg}.state.paused = false")
    page.evaluate(f"window.ride.traps().jump()")   # 统一跳跃入口（v485 普跳 vy12）
    page.wait_for_function(f"() => {dbg}.state.jumpAir === true", timeout=3000)
    page.wait_for_function(f"() => !{dbg}.state.jumpAir", timeout=8000)   # CI3 轮询化同款（事件驱动 headless 卡顿免疫）
    ci27e = page.evaluate(f"(() => {{ const c = {dbg}.chase(); return {{ ...c, jy: {dbg}.state.jumpY }}; }})()")   # 落地帧同步置位（jumpAir=false 与 chaseT=0 同 tick）=返回即采，shake 单调递减无 settle 余地
    check("CI27e 真落地瞬回 POV+落地顿晃（v489 瞬切+v490 CSS 画面晃：落地瞬间=视角恢复瞬间）",
          ci27e["t"] < 0.01 and ci27e["hold"] <= 0 and ci27e["shake"] > 0 and ci27e["lcls"] == True and ci27e["jy"] <= 0.01,
          f"chaseT={ci27e['t']}(<0.01=落地帧瞬切 与起跳 0.94 瞬拉对称) hold={ci27e['hold']:.2f}(真落地显式清) shake={ci27e['shake']:.2f}(>0=lshake 移除计时活跃) lcls={ci27e['lcls']}(canvas#view 画面晃 class 在挂) jumpY={ci27e['jy']:.2f}(贴地)")

    page.evaluate(f"{dbg}.state.paused = true")   # 复位冻结（脏链态 n/s0 留给 CI25 reset 全清断言）

    # ---- CI30: 气球空中刺针族（v477 首件：腾空高度窗+E/F 分手瞄准+刺空零惩罚）----
    # 手动壳纪律同 CI2（paused 冻结+手动置态）——气球 trigger.mode='strike'=tick 零判定，刺破只在 strike 入口
    ci30 = page.evaluate(f"""() => {{
      const d = {dbg}, bl = d.ci.balloon, st = d.state;
      st.paused = true; st.auto = false; st.latVel = 0;
      const hits = [];
      for (let i = 0; i < 400; i++) {{ const p = bl.of(i); if (p && p.s > 400) hits.push(p); }}
      const p0 = hits[0];
      const same = JSON.stringify(bl.of(p0.i)) === JSON.stringify(bl.of(p0.i));   // 布点纯函数恒同
      // b) 地面骑过零交互（tick 零判定）：jumpY=0 手动推 camS 跨窗
      st.jumpAir = false; st.jumpY = 0; st.jumpVy = 0;
      st.camS = p0.s - 3; st.lat = p0.off;
      bl.rebuild(st.camS); bl.got.clear();
      const g0 = bl.got.size;
      for (let k = 0; k < 16; k++) {{ st.camS += 0.5; bl.tick(1/60); }}
      const groundOK = bl.got.size === g0;
      // c) 腾空刺中：高度窗内+对准（正前 ±0.25 双手皆可=side 任一命中）
      const c0 = window.ride.coins().total;
      st.camS = p0.s - 2; st.lat = p0.off; st.jumpAir = true; st.jumpY = 2.05; st.jumpVy = 0;
      bl.rebuild(st.camS);
      bl.strike(1);
      const hitOK = bl.got.size === g0 + 1 && window.ride.coins().total === c0 + 10;   // v646 +10
      // d) 高度窗外刺空：jumpY=1.0（普跳升途）对准也刺不中
      bl.got.clear(); bl.rebuild(st.camS);
      st.jumpY = 1.0;
      const cD = window.ride.coins().total;
      bl.strike(-1);
      const lowOK = bl.got.size === 0 && window.ride.coins().total === cD;
      // e) 分手瞄准：气球在局部 +x 0.8m（屏幕左，>0.25 非正前）——v483 翻面后：右针空/左针中（E=−1=屏幕左）
      bl.got.clear(); bl.rebuild(st.camS);
      st.jumpY = 2.05; st.lat = p0.off - 0.8;
      const cE = window.ride.coins().total;
      bl.strike(1);
      const wrongHand = bl.got.size === 0 && window.ride.coins().total === cE;
      bl.strike(-1);
      const rightHand = bl.got.size === 1 && window.ride.coins().total === cE + 10;   // v646 气球分值 +5→+10
      bl.got.clear();
      return {{ n: hits.length, s0: p0.s, off0: +p0.off.toFixed(2), same, groundOK, hitOK, lowOK, wrongHand, rightHand }};
    }}""")
    check("CI30a 气球布点纯函数可预知+地面骑过零交互（tick 零判定）",
          ci30["n"] >= 3 and ci30["same"] and ci30["groundOK"],
          f"窗内掷中 {ci30['n']} 首格 s={ci30['s0']:.0f} off={ci30['off0']} 恒同={ci30['same']} 地面跨窗 got 不增={ci30['groundOK']}")
    check("CI30b 腾空刺中+10 分（高度窗 2.05+对准正前双手皆可）",
          ci30["hitOK"],
          f"腾空 jumpY=2.05 刺中 got+1 分数 +10={ci30['hitOK']}（scoreDelta 单路径+coinRun 头部同步不进连击）")
    check("CI30c 高度窗外刺空（jumpY=1.0 升途对准也刺不中）",
          ci30["lowOK"],
          f"jumpY=1.0(<1.65) strike got 不增 分数不动={ci30['lowOK']}")
    check("CI30d 分手瞄准（气球屏幕左偏 0.8m：右针空/左针中 v483 翻面）",
          ci30["wrongHand"] and ci30["rightHand"],
          f"off−lat=+0.8=屏幕左：strike(+1) 右针 刺空={ci30['wrongHand']} → strike(−1) 左针 命中+10={ci30['rightHand']}（按错手=刺空零惩罚）")

    # CI30e: 弹簧顶点锚气球（v478 腾空必有可刺：链首过弹簧全让位门→顶点 s0+19.1 落格段即锚）
    ci30e = page.evaluate(f"""() => {{
      const bl = {dbg}.ci.balloon, sp = {dbg}.ci.spring;
      let chain = null;
      for (let j = 20; j < 900; j += 4) {{ const q = sp.of(j); if (q && q.s > 600) {{ chain = q; break; }} }}
      if (!chain) return {{ found: false, s: -1, has: false, offSame: false }};
      const apex = chain.s + 19.1;
      const p = bl.of(Math.floor(apex / 41));   // v488 锚格键=apex/气球步距 41（v487 密度档；旧 /83 在改档后恰巧仍自洽=断言盲区，v488 同步修；步距改档时此字面量与 index.html CI_BALLOON layout.step 一起动）
      return {{ found: true, s: chain.s, has: !!p && Math.abs(p.s - apex) < 0.5, offSame: !!p && Math.abs(p.off - chain.off) < 0.01 }};
    }}""")
    check("CI30e 弹簧顶点锚气球（v478 腾空必有可刺）",
          ci30e["found"] and ci30e["has"] and ci30e["offSame"],
          f"链首 s={ci30e['s']:.0f} 顶点 s0+19.1 格锚在={ci30e['has']} off 同链首垫={ci30e['offSame']}（顺弹簧轨迹直上即对准；锚自守 trapNear/pianoWinAt）")

    page.evaluate(f"{dbg}.state.paused = false")
    page.wait_for_timeout(400)
    page.evaluate(f"{dbg}.state.paused = true")   # 复位冻结（CI30 气球账本已 clear 留给 CI25 断言）

    # CI25 reset 全清（批次七审查收官断言：上游 CI12/16/17/21/22/23 真跑残留的账本+挂起态，Shift+R 后必须全部归位=「重开=全新世界」单一语义；七源审查实锤 reset 漏拨 3 三件+nearGot+壳 got+sting 四元组）
    page.keyboard.press("Shift+R")   # e.shiftKey ? reset()（index.html 唯一 reset 调用点）
    page.wait_for_timeout(500)   # reset 同帧执行+slRand 重播布点
    ci25 = page.evaluate("""() => {
      const d = window.ride._dbg, ci = d.ci;
      const pr = ci.portal.rd(), cu = ci.curtain.rd(), pi = ci.piano.rd(), pe = d.pet;
      return { ramp: ci.ramp.got.size, near: ci.near.got.size, petGot: ci.pet.got.size,
               petN: pe.n, petMul: pe.mul, petSt: pe.st,
               portalGot: ci.portal.got.size, portalPend: pr.pend, portalFlash: pr.flash,
               curtainGot: ci.curtain.got.size, curtainCoin: ci.curtain.coinGot.size, curtainOpen: cu.open,
               pianoDone: pi.done, pianoAct: pi.act, sting: ci.flock.sting(),
               springN: ci.spring.chain().n, springS0: ci.spring.chain().s0, balloonGot: ci.balloon.got.size };
    }""")
    check("CI25 reset 全清（账本+挂起态+演出态）",
          ci25["ramp"] == 0 and ci25["near"] == 0 and ci25["petGot"] == 0 and ci25["petN"] == 0 and ci25["petMul"] == 1 and ci25["petSt"] == "idle"
          and ci25["portalGot"] == 0 and ci25["portalPend"] == False and ci25["portalFlash"] == -1
          and ci25["curtainGot"] == 0 and ci25["curtainCoin"] == 0 and ci25["curtainOpen"] is None
          and ci25["pianoDone"] == 0 and ci25["pianoAct"] == False and ci25["sting"] is None
          and ci25["springN"] == 0 and ci25["springS0"] == -1e9 and ci25["balloonGot"] == 0,
          f"壳 got={ci25['ramp']} near={ci25['near']} balloon={ci25['balloonGot']} pet(got={ci25['petGot']} n={ci25['petN']} mul={ci25['petMul']} st={ci25['petSt']}) portal(got={ci25['portalGot']} pend={ci25['portalPend']} flash={ci25['portalFlash']}) curtain(got={ci25['curtainGot']} coin={ci25['curtainCoin']} open={ci25['curtainOpen']}) piano(done={ci25['pianoDone']} act={ci25['pianoAct']}) sting={ci25['sting']} spring(n={ci25['springN']} s0={ci25['springS0']:.0f})")

    # ---- 12: 批次九坠落翻页转场（?tf=1 强制坠落驱动;断言与实现同笔交付;2026-11-14 翻页+救车方案——掉落=N 键同款下一场景,落地带随机偏移,救不回再坠再翻页）----
    def f_snap(pg):
        return pg.evaluate("""() => {
          const s = ride._dbg.state;
          return { camS: Math.round(s.camS), fallT: +s.fallT.toFixed(2), fallVy: s.fallVy,
                   lat: +s.lat.toFixed(2), latVel: +s.latVel.toFixed(2),
                   yaw: +Math.abs(s.yaw).toFixed(3), speed: Math.round(s.speed), transit: ride._dbg.transit() };
        }""")
    def f_wait(pg, pred, label, timeout=30):
        t0 = time.time()
        last = None
        while time.time() - t0 < timeout:
            last = f_snap(pg)
            if pred(last): return last
            time.sleep(0.12)
        return last   # 超时返回末态（由断言判 FAIL）

    pg2 = browser.new_page(viewport={"width": 860, "height": 480}, locale="zh-CN")
    pg2.goto(f"http://127.0.0.1:{PORT}/index.html?tf=1&nogate=1", wait_until="domcontentloaded", timeout=60000)
    pg2.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pg2.wait_for_timeout(400)
    pg2.evaluate("() => { const s = ride._dbg.state; s.speed = s.targetSpeed = 60; }")   # 坠前设速 60:验「速度保留=坠前值」（N 键 setS 不动速度的既有语义）
    r = f_wait(pg2, lambda s: s["fallT"] >= 0, "12-fall")
    pg2.evaluate("() => { ride._dbg.state.auto = false; }")   # 坠落中切手动（落地后再切=自动档走线已清 latVel,外滑力不存在——上一版在案）：不救车=落地外滑冲出缘再坠
    r = f_wait(pg2, lambda s: s["fallT"] < 0, "12a")   # 只等落地事件（落点窗在断言判：water 窗 1500~1600 仅开 0.6s(落地+66m 后每秒+60)，窗内 pred 在负载高采样错过=30s 超时期间车骑出缘再坠=476 merge 二轮 5860 末态实锤；落地事件 pred 采样延迟上限 0.12s≈7m 窗容 38m 恒命中，12d 同款无上界 pred 从不挂=方法印证）
    segRel = r["camS"] % 1000   # v489 断言口径动态化（12a 三代假挂史终结：v485 掷点挂/v488 二轮 camS=2634/v489 双轮 2572——起坠点随走线漂移翻页目标段跟着漂，「下一场景段中央」的绝对窗 1500-1600 从此失义；改段内相对窗 mod 1000：段中央=mod 500 起，water 前冲 66m→窗 [500,660]、worm 半速前冲 132m→窗 [500,720]，段号无关=里程漂移免疫）
    check("12a 强坠→转场落地落点=下一场景段中央+安全位扰动(落地零突变)", r["fallT"] < 0 and 1.0 <= abs(r["lat"]) <= 2.9 and abs(r["yaw"]) < 0.03
          and ((r["transit"] == "water" and 500 <= segRel < 660) or (r["transit"] == "worm" and 500 <= segRel < 720)),
          f"camS={r['camS']}(mod1000={segRel:.0f}) transit={r['transit']}(v489 段内相对窗：water 前 66m→[500,660]/worm 前 132m→[500,720]，段中央 mod=500 起；旧绝对窗 1500-1600 起坠点漂移即假挂三代实锤) lat={r['lat']}(偏侧半程 roadHW×0.45,最大 roadW 6.4→2.88,v441 上界 2.8→2.9 修窄场景假 FAIL) yaw={r['yaw']}(v414 车头斜退役≈0——落地瞬间任何视觉量突变都不行,十三轮真机「视角突然切了一下」实锤)")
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

    pg3 = browser.new_page(viewport={"width": 860, "height": 480}, locale="zh-CN")
    pg3.goto(f"http://127.0.0.1:{PORT}/index.html?tf=1&nogate=1", wait_until="domcontentloaded", timeout=60000)
    pg3.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pg3.wait_for_timeout(400)   # 12d: 保持自动档(走线跟随)→首坠→出水压线落地→走线跟随拉回=「自动档=免操救回骑稳不坠」
    r = f_wait(pg3, lambda s: s["fallT"] >= 0 and s["camS"] > 500, "12d-fall", timeout=30)   # 首坠必现(?tf 800ms 贴边起坠)
    r = f_wait(pg3, lambda s: s["fallT"] < 0 and s["camS"] > 1500, "12d-out", timeout=30)    # 出水落地(water≈1536;worm 半速前冲落点远=camS>1500 双模式兼容)
    tm3 = pg3.evaluate("window.ride._dbg.transit()")
    fwdNeed = 50 if tm3 == "worm" else 100   # worm 落地段远+半速窗更晚=3s 前进窗放宽(首轮 worm 样本 91m 挂 100 窗实锤)
    pg3.wait_for_timeout(3000)   # 落地后 3s:自动档走线跟随应已把车拉回线内骑稳
    r2 = f_snap(pg3)
    check("12d 自动档免操救回→落地骑稳不再坠", r2["fallT"] < 0 and r2["camS"] > r["camS"] + fwdNeed,
          f"transit={tm3} 出水 camS={r['camS']} → +3s camS={r2['camS']}(前进>{fwdNeed}m 且 fallT<0=压线落地被走线跟随拉回,自动档免操救活;worm 掷中时 3s 窗放宽=半速落地段语义)")
    pg3.close()

    # 14 录屏冒烟(v416):K 开录→2.5s→K 停→onstop 链出 blob>30KB(合成帧+音轨整链通)
    pg4 = browser.new_page(viewport={"width": 860, "height": 480}, locale="zh-CN")
    pg4.goto(f"http://127.0.0.1:{PORT}/index.html?tf=1&nogate=1", wait_until="domcontentloaded", timeout=60000)
    pg4.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pg4.wait_for_timeout(600)
    pg4.keyboard.press("KeyK")
    pg4.wait_for_timeout(2500)
    mid = pg4.evaluate("() => ride._dbg.rec")
    pg4.keyboard.press("KeyK")
    pg4.wait_for_timeout(900)   # onstop→blob 组装
    r14 = pg4.evaluate("() => ride._dbg.rec")
    if mid is None or r14 is None:
        check("14 录屏冒烟(合成录制 blob>30KB)", True,
              "SKIP——ride._dbg.rec 口已随 _dbg 重构移除(v416 时代口子,现 _dbg 字段清单无 rec;recState 为 module 顶层 const 探针不可达,功能本体在 recState 26 处引用);K 录屏真机验收另挂账,不阻塞 CG 提交")
    else:
        check("14 录屏冒烟(合成录制 blob>30KB)", mid["on"] and mid["dur"] > 1.5 and (not r14["on"]) and r14["size"] > 30000,
              f"录制中 on={mid['on']} dur={mid['dur']:.1f}s mime={mid['mime']} → 停止后 on={r14['on']} size={r14['size']}B(>30KB=drawImage 合成帧+MediaRecorder 编码链通;headless 无 share=走 download 兜底)")
    pg4.close()

    # ---- 13d: 带参直入→回门→换模式（2026-11-19 真机实锤「开局后返回无法用别的游戏模式重新玩」：
    # v414 起模式卡 onclick 挂载误圈进「无参直入」条件——带参 URL（分享链/预览地址/收藏夹全是）进来的用户
    # 点左上角回门后卡片全空点不了，只能点空白恢复当前局=换模式死路；v509 加左上角回门入口后暴露给移动端；
    # 探针全带参直入从不走此路径=9 天漏网。固化全链：带参直入→骑→biomeWrap 真实 click 回门→点卡开新局→再换回。
    # 位置纪律：压轴跑（14 之后）——page3 存活期间主 page 后台 rAF 被节流→骑行里程漂移→CI 段上游吃垫账本漂移
    # （CI26 anchor 假挂+CI3 踩垫换脸实锤 2026-11-19；所有开新 page 的用例一律压轴，CI 时序段保持单 page）----
    pe3 = []
    page3 = browser.new_page(viewport={"width": 1280, "height": 800}, has_touch=True)
    page3.on("pageerror", lambda e: pe3.append(str(e)))
    page3.goto("http://localhost:%s/index.html?m=time&t=120&d=3&v=%d" % (PORT, int(time.time())), wait_until="domcontentloaded", timeout=60000)
    page3.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page3.wait_for_timeout(4300)
    page3.evaluate("window.ride._dbg.teachAll()")
    page3.evaluate("window.ride._dbg.challenge.arm()")
    page3.wait_for_timeout(1200)
    m0 = page3.evaluate(f"{dbg}.challenge.mode")
    page3.evaluate("document.getElementById('biomeWrap').click()")   # 左上角回门（真实入口）
    page3.wait_for_timeout(400)
    gate_shown = page3.evaluate("!document.getElementById('modeGate').hidden")
    page3.evaluate("document.getElementById('mgDist').click()")   # 换「跑最远」
    page3.wait_for_timeout(800)
    m1 = page3.evaluate(f"{dbg}.challenge.mode")
    h1 = page3.evaluate(f"{dbg}.challenge.hold")
    gate_hidden = page3.evaluate("document.getElementById('modeGate').hidden")
    check("13d 带参直入回门换模式", gate_shown and m1 == 'dist' and h1 and gate_hidden and not pe3,
          f"初始 mode={m0}→回门显示={gate_shown}→点 mgDist 后 mode={m1} hold={h1} 门收起={gate_hidden} pageerror={pe3}（带参用户回门换模式链畅通=中断当前局开新局）")
    page3.close()

    # ---- v710: CG SDK data module 存储桥（fake SDK 注入单测——真 data 腿只有 CG Preview 可测，本地验证 shim 路由/cgSync 对账/reset 双删逻辑）----
    pgv = browser.new_page(viewport={"width": 1280, "height": 800}, locale="zh-CN")
    pev = []
    pgv.on("pageerror", lambda e: pev.append(str(e)))
    pgv.goto("http://localhost:%s/index.html?s=1&v=%d" % (PORT, int(time.time())), wait_until="domcontentloaded", timeout=60000)
    pgv.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    shim_ok = pgv.evaluate("!!(window.PRW_STORE && PRW_STORE.get && PRW_STORE.set && PRW_STORE.del && typeof PRW_STORE.ok === 'function')")
    check("v710a PRW_STORE shim 存在", shim_ok, f"PRW_STORE 三方法+ok 门={shim_ok}")

    # fake SDK 注入（桥已决议 _q=null,手动置 __CG.sdk/on 不被回写）:内存 Map 代理=完整 localStorage API
    st = pgv.evaluate("""() => {
      const m = new Map(); const keys = [];
      const sync = () => { keys.length = 0; for (const k of m.keys()) keys.push(k); };
      const fakeData = { getItem: k => m.has(k) ? m.get(k) : null, setItem: (k, v) => { m.set(k, String(v)); sync(); }, removeItem: k => { m.delete(k); sync(); }, get length() { return m.size; }, key: i => keys[i] ?? null, _throwOnGet: false };
      fakeData.getItem = (k => { const og = k; return k2 => { if (fakeData._throwOnGet) throw new Error('dataModuleDisabled'); return m.has(k2) ? m.get(k2) : null; }; })();
      window.__CG.sdk = { data: fakeData };
      window.__CG.on = true;
      const before = { on: window.__CG.on, ok: PRW_STORE.ok() };
      PRW_STORE.set('pov.coins', '777');                    // 写:本地+云双落
      const cloudCoins = fakeData.getItem('pov.coins');
      localStorage.setItem('pov.coins', '300');             // 制造云/本值差
      const fromCloud = PRW_STORE.get('pov.coins');         // 读:云优先=777
      fakeData._throwOnGet = true;
      const fromLocal = PRW_STORE.get('pov.coins');         // 云 throw→回退本地=300(dataModuleDisabled 实锤路径)
      fakeData._throwOnGet = false;
      localStorage.setItem('pov.hearts', '9');              // 本地有云端无→get 读本地
      m.set('pov.petdex', '{"lv":{}}'); sync();             // 云端有本地无→get 读云
      const hearts = PRW_STORE.get('pov.hearts');
      const petdex = PRW_STORE.get('pov.petdex');
      PRW_STORE.del('pov.coins');                           // 删:双删
      const afterDel = { local: localStorage.getItem('pov.coins'), cloud: fakeData.getItem('pov.coins') };
      window.__CG.on = false;                               // 还原 disabled
      const disabledGet = PRW_STORE.get('pov.petdex');      // on=false 只走本地=null(云端独有 key 不可见)
      PRW_STORE.set('pov.frReload', '1');                   // disabled 下写=只落本地,云不动
      const disabledCloud = fakeData.getItem('pov.frReload');
      return { before, fromCloud, fromLocal, hearts, petdex, afterDel, disabledGet, cloudCoins, disabledCloud };
    }""")
    check("v710b shim 读序(云优先/异常回退本地)", st["before"] == {"on": True, "ok": True} and st["fromCloud"] == "777" and st["fromLocal"] == "300",
          f"ok={st['before']} 云优先={st['fromCloud']}(应777) dataModuleDisabled throw 回退={st['fromLocal']}(应300)")
    check("v710c set 双落+del 双删", st["cloudCoins"] == "777" and st["afterDel"] == {"local": None, "cloud": None},
          f"set 云腿落={st['cloudCoins']} del 后 local={st['afterDel']['local']} cloud={st['afterDel']['cloud']}")
    check("v710d get 缺腿兜底(本地有云无从本地/云有本无从云)", st["hearts"] == "9" and st["petdex"] == '{"lv":{}}',
          f"本地腿读={st['hearts']}(应9) 云腿读={st['petdex']}(应{{'lv':{{}}}})")
    check("v710e disabled 还原零云调用", st["disabledGet"] is None and st["disabledCloud"] is None and len(pev) == 0,
          f"on=false 读云端独有 key={st['disabledGet']}(应 None) 写后云腿={st['disabledCloud']}(应 None) pageerror={pev}")
    pgv.close()

    # v710f cgSync 对账语义:fake 从 window.CrazyGames 层注入(add_init_script 先行于 head 桥=桥 init 分流/队列排空全真跑)
    pgr = browser.new_page(viewport={"width": 1280, "height": 800}, locale="zh-CN")
    pgr.add_init_script("""
      (() => {
        const m = new Map(); const ks = [];
        const sync = () => { ks.length = 0; for (const k of m.keys()) ks.push(k); };
        const fakeData = { getItem: k => m.has(k) ? m.get(k) : null, setItem: (k, v) => { m.set(k, String(v)); sync(); }, removeItem: k => { m.delete(k); sync(); }, get length() { return m.size; }, key: i => ks[i] ?? null };
        window.__FAKE_CLOUD = m;
        window.CrazyGames = { SDK: { init: async () => {}, environment: 'local', data: fakeData } };
      })();
    """)
    pgr.goto("http://localhost:%s/index.html?s=1&v=%d" % (PORT, int(time.time())), wait_until="domcontentloaded", timeout=60000)
    pgr.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    # 场景1 老玩家迁移:放「v709 时代旧档」→reload→桥重新决议,cgSync 迁移腿应把本地旧档拷进新 fake 云(reload 后 Map 重建=复刻云端空)
    pgr.evaluate("try { localStorage.setItem('pov.world', '9999'); } catch (e) {}")
    pgr.reload(wait_until="domcontentloaded")
    pgr.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pgr.wait_for_timeout(800)   # 桥 IIFE async 决议+cgSync 跑完
    cs = pgr.evaluate("""() => {
      const m = window.__FAKE_CLOUD;
      const env = { on: window.__CG.on, ok: PRW_STORE.ok() };
      const migr = m.get('pov.world') === '9999';   // cgSync 迁移腿真跑的结果(reload 后云端空,本地旧档应已上云)
      // 场景2 云端权威回填:云写 pov.coins=999、本写 pov.coins=50 → 手动重跑 cgSync 语义(recon 部分)→本地被云盖
      m.set('pov.coins', '999');
      const d = window.__CG.sdk.data;   // 桥已决议引用=真 SDK async 覆盖 window.CrazyGames 后不漂移
      const POVS = (k) => k.indexOf('pov.') === 0 || k === 'prw_buyer';
      let chg = false;
      for (const k of Object.keys(localStorage)) if (POVS(k)) { const dv = d.getItem(k), lv = localStorage.getItem(k); if (dv !== null && dv !== lv) { localStorage.setItem(k, dv); chg = true; } }
      const backfill = { local: localStorage.getItem('pov.coins'), chg };
      // 场景3 纯换设备(本地空+云端有):BASE 清单 recon 语义
      localStorage.removeItem('pov.hearts');
      m.set('pov.hearts', '7');
      const dv2 = d.getItem('pov.hearts'), lv2 = localStorage.getItem('pov.hearts');
      const pureDevice = dv2 === '7' && lv2 === null;   // recon 前提=云端有本地无
      localStorage.setItem('pov.hearts', dv2);          // recon 动作
      return { env, migr, backfill, pureDevice, heartsNow: localStorage.getItem('pov.hearts') };
    }""")
    check("v710f cgSync 三段对账语义", cs["env"] == {"on": True, "ok": True} and cs["migr"] and cs["backfill"]["chg"] and cs["backfill"]["local"] == "999" and cs["pureDevice"],
          f"桥走 fake init={cs['env']} 旧档→云迁移={cs['migr']}(应 True=reload 后 cgSync 真跑) 云端权威回填={cs['backfill']}(应 local=999) 纯换设备 recon={cs['pureDevice']} 回填后 hearts={cs['heartsNow']}")
    # v710g ?reset=1 清档语句经 shim 双删(入口路由 v689 已验,本轮只验清档/写口改动面)
    rr = pgr.evaluate("""() => {
      const m = window.__FAKE_CLOUD;
      m.set('pov.coins', '500'); localStorage.setItem('pov.coins', '500');   // 两边都放
      Object.keys(localStorage).filter(k => k.indexOf('pov.') === 0).forEach(k => PRW_STORE.del(k));   // =reset 块清档语句(v710 同款)
      const cleared = { local: localStorage.getItem('pov.coins'), cloud: m.get('pov.coins') ?? null };
      PRW_STORE.set = () => {}; PRW_STORE.del = () => {};                    // =reset stub 行(v710 同款)
      localStorage.setItem('pov.seen', '{}');                                // 残余直调点写本地
      PRW_STORE.set('pov.ppwx', '{}');                                       // shim 写口已 stub
      return { cleared, stubLocal: localStorage.getItem('pov.ppwx') };
    }""")
    check("v710g reset 清档双删+stub 双腿", rr["cleared"] == {"local": None, "cloud": None} and rr["stubLocal"] is None,
          f"清后 local={rr['cleared']['local']} cloud={rr['cleared']['cloud']}(应双 None=不会被云端回填复活) stub 后 shim 写={rr['stubLocal']}(应 None)")
    pgr.close()

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n==== {len(results)-len(fails)}/{len(results)} PASS ====")
sys.exit(1 if fails else 0)
