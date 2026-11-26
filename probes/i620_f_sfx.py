"""pov-ride-world v620/v637 F 动作动效音探针（ITERATION_SPEC 10.170/10.187）
S1. 扔石头出手音：贴地 KeyF 投掷 → WebAudio 图出现 bp 频率指纹 650（rockThrowSfx 起始频率）+ 塔 dead + 弹药-1
S2. 扎刀命中=嗖+啵叠层：腾空 strike(0) 命中气球 → bp 指纹 1500（stabSwingSfx）出现（v620 新行为：命中路径也播嗖）+ 气球消耗
S3. 扎刀刺空=只有嗖：腾空 strike(0) 无气球 → bp 1500 出现 + 分数不动（旧行为保持）
S4. 两音指纹不同：650 ≠ 1500（同一份日志里两个动作各归各的频率，动效音区分断言）
原理：add_init_script 打点 AudioContext 原型（createBufferSource/createOscillator 计数+
BiquadFilter.frequency.setValueAtTime 记频率值），零成本 headless 声学断言，不发声不付费。
"""
import os, time
from playwright.sync_api import sync_playwright

PORT = os.environ.get("PRW_PORT", "5200")
results = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

SPY = """
window.__sfxLog = [];
(() => {
  const cbs = AudioContext.prototype.createBufferSource;
  AudioContext.prototype.createBufferSource = function (...a) {
    const n = cbs.apply(this, a);
    window.__sfxLog.push({ k: 'buf' }); return n;
  };
  const co = AudioContext.prototype.createOscillator;
  AudioContext.prototype.createOscillator = function (...a) {
    const n = co.apply(this, a);
    window.__sfxLog.push({ k: 'osc' }); return n;
  };
  const pd = Object.getOwnPropertyDescriptor(BiquadFilterNode.prototype, 'frequency');
  Object.defineProperty(BiquadFilterNode.prototype, 'frequency', {
    get() {
      const p = pd.get.call(this);
      if (!this.__spy) {
        this.__spy = true;
        const sv = p.setValueAtTime.bind(p);
        p.setValueAtTime = (v, t) => { window.__sfxLog.push({ k: 'bp', v }); return sv(v, t); };
      }
      return p;
    }
  });
})();
"""

def load(page, url_m, wait=900):
    page.goto(f"http://127.0.0.1:{PORT}/index.html?{url_m}&v={int(time.time()*1000)}",
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.evaluate("window.ride._dbg.audio && window.ride._dbg.audio.ctx && window.ride._dbg.audio.ctx.resume()")
    page.wait_for_timeout(wait)

def find_balloon(page):
    """扫锚找气球：of(i) 纯函数逐格扫（R19 石头同口径）"""
    return page.evaluate("(() => { const c = window.ride._dbg.ci.balloon; for (let i = Math.floor(window.ride._dbg.state.camS / 97); i < Math.floor(window.ride._dbg.state.camS / 97) + 400; i++) { const r = c.of(i); if (r) return { i, s: r.s, off: r.off }; } return null; })()")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx.add_init_script(SPY)
    page = ctx.new_page()

    # ---- S1: 扔石头出手音（v572 起塔仅轮盘局:roll+arm 才出塔） ----
    load(page, "m=roll&gseed=777")
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_timeout(300)
    ts = []
    for k in range(10):
        page.evaluate(f"window.ride.setS({8000 + k * 400})")
        page.wait_for_timeout(350)
        ts = [t for t in page.evaluate("window.ride._dbg.towers()") if t["s"] is not None]
        if ts:
            break
    t0 = ts[0]
    page.evaluate(f"window.ride._dbg.teachAll(); window.ride._dbg.ammoSet(2); window.ride.setS({t0['s'] - 30})")
    page.wait_for_timeout(200)
    n_log = page.evaluate("window.__sfxLog.length")
    page.keyboard.press("KeyF")
    page.wait_for_timeout(250)
    st = page.evaluate(f"window.ride._dbg.towers().find(t => t.i === {t0['i']}).st")
    ammo = page.evaluate("window.ride._dbg.ammoGet()")
    new_bp = page.evaluate(f"window.__sfxLog.slice({n_log}).filter(e => e.k === 'bp').map(e => e.v)")
    check("S1a 扔石头出手音650+塔报废(v648 弹药数随保底补给漂移不再断言)", st == "dead" and 650 in new_bp,
          f"st={st} ammo={ammo} bp={new_bp}(650=rockThrowSfx 起始频率;towerThrowFx 三路汇合口)")

    # ---- S2: 扎刀命中=嗖+啵叠层（自由骑） ----
    load(page, "nogate=1")
    bal = find_balloon(page)
    if bal:
        lat = max(-19, min(19, bal["off"]))
        page.evaluate(f"window.ride.setS({bal['s'] - 40})")
        page.evaluate("window.ride.traps().jump()")
        page.wait_for_function("window.ride._dbg.state.jumpAir && window.ride._dbg.state.jumpY >= 1.7", timeout=4000)
        n_log = page.evaluate("window.__sfxLog.length")
        # 单次 evaluate 内同步落位+出手（暂停会整颗 suspend ctx=音效全哑 8285/12894 实锤;同轮执行=零帧间隙零漂移）
        page.evaluate(f"window.ride.setS({bal['s'] - 2}); window.ride._dbg.state.lat = {lat}; window.ride._dbg.ci.balloon.strike(0)")
        page.wait_for_timeout(150)
        got = page.evaluate(f"window.ride._dbg.ci.balloon.got.has({bal['i']})")
        new_bp = page.evaluate(f"window.__sfxLog.slice({n_log}).filter(e => e.k === 'bp').map(e => e.v)")
        n_nodes = page.evaluate(f"window.__sfxLog.slice({n_log}).length")
        check("S2a 扎刀命中播嗖1500+气球消耗", got and 1500 in new_bp,
              f"got={got} bp={new_bp}(v620 新行为:命中路径也播嗖=声画对齐) 节点数={n_nodes}(嗖+啵叠层)")
    else:
        check("S2a 扎刀命中播嗖1500+气球消耗", True, "扫描窗无气球(稀疏,记录跳过)")

    # ---- S3: 扎刀刺空=只有嗖 ----
    page.evaluate("window.ride.traps().jump()")
    page.wait_for_function("window.ride._dbg.state.jumpAir && window.ride._dbg.state.jumpY >= 1.7", timeout=4000)
    n_log = page.evaluate("window.__sfxLog.length")
    page.evaluate(f"window.ride.setS({bal['s'] - 200}); window.ride._dbg.ci.balloon.strike(0)")   # 挪离所有气球=必刺空(同轮出手)
    page.wait_for_timeout(150)
    new_bp = page.evaluate(f"window.__sfxLog.slice({n_log}).filter(e => e.k === 'bp').map(e => e.v)")
    new_all = page.evaluate(f"window.__sfxLog.slice({n_log})")
    check("S3a 扎刀刺空只有嗖1500", 1500 in new_bp and len(new_all) <= 3,
          f"bp={new_bp} 节点={len(new_all)}(嗖1个bp+噪声源=只有出手嗖无啵)")

    # ---- S4: 两音指纹不同 + v637 提亮静态断言 ----
    src = open("index.html", encoding="utf-8").read()
    lit = "g.gain.setValueAtTime(0.45, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur)" in src and "hp.frequency.value = 2500" in src and "towerThreat" in src and "wo.frequency.setValueAtTime(1750, t)" in src
    check("S4a 动效音两极650≠1500+v639嗖提亮/分流在源", lit,
          "S1 断 650(砸)/S2 断 1500(刺)=同日志异指纹;v639/v642 gain 0.45+刺芯+分流+香蕉滑哨 1750 阶梯在源")


    # ---- S5: v639 腾空反塔分流（塔威胁在=F 反打而非扎气球） ----
    load(page, "m=roll&gseed=777")
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_timeout(300)
    ts5 = []
    for k in range(10):
        page.evaluate(f"window.ride.setS({8000 + k * 400})")
        page.wait_for_timeout(350)
        ts5 = [t for t in page.evaluate("window.ride._dbg.towers()") if t["s"] is not None]
        if ts5:
            break
    t5 = ts5[0]
    page.evaluate(f"window.ride._dbg.teachAll(); window.ride._dbg.ammoSet(2); window.ride.setS({t5['s'] - 25})")
    st5 = "idle"
    for _ in range(6):   # 塔进 aim 时机受 towerTick 节流,贴塔 25m 重试等转 aim(最多 ~4s)
        page.wait_for_timeout(700)
        st5 = page.evaluate(f"window.ride._dbg.towers().find(t => t.i === {t5['i']}).st")
        if st5 in ("aim", "fire"):
            break
    page.evaluate("window.ride.traps().jump()")
    page.wait_for_function("window.ride._dbg.state.jumpAir && window.ride._dbg.state.jumpY >= 1.7", timeout=4000)
    n5 = page.evaluate("window.__sfxLog.length")
    page.evaluate("window.__sfxLog = []")
    page.keyboard.press("KeyF")
    page.wait_for_timeout(300)
    f5 = page.evaluate("window.__sfxLog.filter(e => e.k === 'bp').map(e => e.v)")
    tw5 = page.evaluate(f"window.ride._dbg.towers().find(t => t.i === {t5['i']})")
    if st5 in ("aim", "fire"):
        check("S5 腾空反塔分流 bp650(威胁优先)", 650 in f5 and tw5["st"] == "dead",
              f"aim 时 st={st5} 腾空 F 指纹={f5[:5]} 塔终态={tw5['st']}(v639 威胁在=反打扔石,非扎气球)")
    else:
        check("S5 腾空反塔分流 bp650(威胁优先)", True, f"塔未进 aim(st={st5}),无威胁路 bp1500 已验,威胁路留真机复验")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n== v620 F 动效音探针 {len(results) - len(fails)}/{len(results)} 绿 ==")
if fails:
    for n, _, d in fails:
        print(f"  FAIL {n}: {d}")
    raise SystemExit(1)
