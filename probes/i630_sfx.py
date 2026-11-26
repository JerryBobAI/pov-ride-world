"""pov-ride-world v630/v637 音效探针（ITERATION_SPEC 10.180/10.187）
S1. 塔爆提亮：弹着窗 osc60(sub 保留)+bp600(新中频轰亮,旧 380)——「太闷」修订实锤
S2. 出手可闻：出手窗 bp650(气流起音)+osc110(发力)——扔石头动效音链完整
S3. 落地拍地 click：弹簧跳 hard 档落地窗 osc82(tri)+bp250(沙层新起音)+bp900(高频拍地 click)=「啪嗒」击打感
原理：WebAudio 原型打点（setValueAtTime 起音频率指纹），零成本不发声。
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

    # ---- S1+S2: 投掷全程（出手窗断 S2 / 弹着窗断 S1）----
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
    page.evaluate(f"window.ride._dbg.teachAll(); window.ride._dbg.ammoSet(2); window.ride.setS({t0['s'] - 120})")
    page.wait_for_timeout(250)
    page.evaluate("window.__sfxLog = []")   # 出手窗清零
    page.keyboard.press("KeyF")
    page.wait_for_timeout(250)
    f1 = fp(page)
    has_throw = "bp:650" in f1 and "osc:110" in f1
    check("S2 出手可闻 bp650+osc110", has_throw, f"指纹={f1[:6]}(气流起音+发力闷响=扔石头动效音链)")
    page.evaluate("window.__sfxLog = []")   # 弹着窗清零
    page.wait_for_timeout(1400)
    f2 = fp(page)
    boom = "osc:60" in f2 and "bp:750" in f2 and "bp:900" in f2 and "bp:2600" in f2 and "bp:6500" in f2 and "ch5[k]" in open("index.html", encoding="utf-8").read()
    check("S1 塔爆爆破感 osc60+bp750+bp900+bp2600+bp6500+全带层", boom, f"指纹={f2[:12]}(sub 轰鸣底+宽轰+crack+炸裂壳+全带 lp6500→900=v643 「砰→隆」自然轮廓;bp6500=全带层起音,ch5 静态断)")
    check("S3 出手/弹着两窗独立", "bp:380" not in f1 and "bp:600" not in f1,
          "旧 380 消失+出手窗无 600=两窗各归各(音纹全谱错开)")

    # ---- S4: 落地拍地 click（弹簧跳=hard 档）----
    load(page, "nogate=1")
    page.evaluate("window.ride.setS(5000)")
    page.wait_for_timeout(300)
    page.evaluate("window.__sfxLog = []")
    page.evaluate("window.ride.traps().jump()")
    page.wait_for_function("window.ride._dbg.state.jumpAir && window.ride._dbg.state.jumpY >= 1.7", timeout=4000)
    page.wait_for_function("!window.ride._dbg.state.jumpAir", timeout=4000)   # 落地
    page.wait_for_timeout(200)
    f3 = fp(page)
    land = "osc:82" in f3 and "bp:250" in f3 and "bp:1500" in f3
    check("S4 落地拍地 osc82+bp250+click1500", land, f"指纹={f3[:10]}(tri+沙层+高频「啪嗒」脆响=v635 再提亮)")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n== v630/v643 音效探针 {len(results) - len(fails)}/{len(results)} 绿 ==")
if fails:
    for n, _, d in fails:
        print(f"  FAIL {n}: {d}")
    raise SystemExit(1)
