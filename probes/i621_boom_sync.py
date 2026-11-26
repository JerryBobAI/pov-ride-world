"""pov-ride-world v621 塔爆声画同步+独立音探针（ITERATION_SPEC 10.171）
S1. 出手不爆：贴地 F 远塔(~120m,弹飞 1.05s) → 出手窗只有 rockThrowSfx 指纹 bp650/osc110；塔爆指纹 osc60/bp380 不出现(旧=v573 塔即时塌+无出手声)；读回 st=dead+hold=true+boomT=1.1(塌陷压住=声画同步前半)
S2. 弹着同步爆：飞行结束后 → 塔爆指纹 osc60/bp380 出现(towerBoomSfx=轰声)；bombBlast 指纹 osc90/130 不出现(用户「爆音不复用」断言)；hold=false+boomT<1.1(压住解除=塌陷演出与轰声同帧起)
工艺：WebAudio 原型打点(bp+osc 双频谱)——出手窗/弹着窗各清零日志,指纹级断言,零成本不发声。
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
  const spy = (proto, prop, tag) => {
    const pd = Object.getOwnPropertyDescriptor(proto, prop);
    Object.defineProperty(proto, prop, {
      get() {
        const p = pd.get.call(this);
        if (!this.__spy) {
          this.__spy = true;
          const sv = p.setValueAtTime.bind(p);
          p.setValueAtTime = (v, t) => { window.__sfxLog.push({ k: tag, v }); return sv(v, t); };
        }
        return p;
      }
    });
  };
  spy(BiquadFilterNode.prototype, 'frequency', 'bp');
  spy(OscillatorNode.prototype, 'frequency', 'osc');
})();
"""

def load(page, url_m, wait=900):
    page.goto(f"http://127.0.0.1:{PORT}/index.html?{url_m}&v={int(time.time()*1000)}",
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.evaluate("window.ride._dbg.audio && window.ride._dbg.audio.ctx && window.ride._dbg.audio.ctx.resume()")
    page.wait_for_timeout(wait)

def fp(page):
    return page.evaluate("window.__sfxLog.map(e => e.k + ':' + e.v)")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx.add_init_script(SPY)
    page = ctx.new_page()

    # ---- S1+S2: 投掷→弹着全程（塔仅轮盘局,roll+arm） ----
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
    page.evaluate(f"window.ride._dbg.teachAll(); window.ride._dbg.ammoSet(2); window.ride.setS({t0['s'] - 120})")   # 120m=弹飞 1.05s(封顶)
    page.wait_for_timeout(250)
    page.evaluate("window.__sfxLog = []")   # 出手窗清零
    page.keyboard.press("KeyF")
    page.wait_for_timeout(250)
    tw = page.evaluate(f"window.ride._dbg.towers().find(t => t.i === {t0['i']})")
    ammo = page.evaluate("window.ride._dbg.ammoGet()")
    f1 = fp(page)
    has_throw = "bp:650" in f1
    boom_early = any(x in f1 for x in ("osc:60", "bp:380", "osc:90", "osc:130"))
    check("S1 出手不爆+塌陷压住", tw["st"] == "dead" and tw["hold"] and tw["boomT"] == 1.1 and ammo == 1 and has_throw and not boom_early,
          f"st={tw['st']} hold={tw['hold']} boomT={tw['boomT']} ammo={ammo} 指纹={f1[:6]}(bp650/osc110=出手嗖;塔爆指纹缺席=弹在飞塔立着)")

    page.evaluate("window.__sfxLog = []")   # 弹着窗清零
    page.wait_for_timeout(1400)   # 飞行 1.05s+余量
    tw = page.evaluate(f"window.ride._dbg.towers().find(t => t.i === {t0['i']})")
    f2 = fp(page)
    boom_hit = "osc:60" in f2 or "bp:380" in f2
    blast_reuse = "osc:90" in f2 or "osc:130" in f2
    check("S2 弹着同步爆+独立音", tw["st"] == "dead" and not tw["hold"] and tw["boomT"] < 1.1 and boom_hit and not blast_reuse,
          f"hold={tw['hold']} boomT={tw['boomT']} 指纹={f2[:8]}(osc60/bp380=towerBoomSfx 轰声;osc90/130 缺席=不复用 bombBlast)")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n== v621 塔爆同步探针 {len(results) - len(fails)}/{len(results)} 绿 ==")
if fails:
    for n, _, d in fails:
        print(f"  FAIL {n}: {d}")
    raise SystemExit(1)
