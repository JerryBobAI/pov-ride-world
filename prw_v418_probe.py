"""pov-ride-world v418 探针——挑战局锁定跳场景（跑法 python3 -I prw_v418_probe.py，需 8123 服务）
 1. 版本指纹：__PRW_FACTORY_VER=418
 2. dist 局 N 键锁定：challenge.on 时按 N，camS 不跳（仅巡航漂移 <50m）
 3. dist 局两位编号锁定：按 2→1（=场景 21），camS 不跳
 4. 锁定提示：按 N 后 #toast 含「跳场景已锁定」
 5. 自由骑 N 键放行：无挑战按 N，camS=下一段中央（+1000±50）
 6. 自由骑两位编号放行：按 2→1（1 基=索引 20），camS=20500±50
 7. 挑战态零回归：锁定守卫不影响 challenge 字段（on/startS/tLeft 原样）
"""
import time
from playwright.sync_api import sync_playwright

TS = int(time.time())
BASE = "http://localhost:8123/index.html"
results = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url):
    page.goto(url + ("&" if "?" in url.split("index.html")[-1] else "?") + "v=%d" % int(time.time() * 1000),
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.challenge", timeout=60000)
    page.wait_for_timeout(2600)
    page.mouse.click(640, 400)
    page.wait_for_function("""(() => {
      const c = window.ride._dbg.challenge;
      return (c.on && c.tLimit > 0) ? c.tLeft < c.tLimit - 0.2 : window.ride._dbg.state.time > 0.5;
    })()""", timeout=15000)

cam = lambda page: page.evaluate("window.ride._dbg.state.camS")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    # ---- 1~4：挑战局锁定 ----
    load(page, f"{BASE}?m=dist")
    ver = page.evaluate("window.__PRW_FACTORY_VER")
    check("1 版本指纹 ≥418", ver >= 418, f"ver={ver}")   # 放宽为下界=v418 行为探针长期可回归（当前代目见 v419 探针 case 1）
    ch = page.evaluate("(() => { const c = window.ride._dbg.challenge; return { on: c.on, mode: c.mode, startS: c.startS }; })()")
    check("2 dist 挑战态前置", ch["on"] and ch["mode"] == "dist", f"mode={ch['mode']} startS={ch['startS']:.0f}")
    s0 = cam(page)
    page.keyboard.press("n")
    page.wait_for_timeout(400)
    s1 = cam(page)
    check("3 dist N 键锁定", abs(s1 - s0) < 50, f"camS {s0:.0f}→{s1:.0f} Δ={s1-s0:.1f}")
    toast_txt = page.evaluate("document.getElementById('toast').textContent")
    check("4 锁定提示", "跳场景已锁定" in toast_txt, toast_txt[:30])
    page.keyboard.press("2")
    page.wait_for_timeout(200)
    page.keyboard.press("1")
    page.wait_for_timeout(400)
    s2 = cam(page)
    check("5 dist 两位编号锁定", abs(s2 - s1) < 50, f"camS {s1:.0f}→{s2:.0f} Δ={s2-s1:.1f}")
    ch2 = page.evaluate("(() => { const c = window.ride._dbg.challenge; return { on: c.on, startS: c.startS }; })()")
    check("6 挑战字段零回归", ch2["on"] and abs(ch2["startS"]) < 50,
          f"on={ch2['on']} startS={ch2['startS']:.0f}")

    # ---- 7~8：自由骑放行（暂停态测=setS 立即生效无漂移） ----
    load(page, f"{BASE}?s=500")
    free = page.evaluate("window.ride._dbg.challenge.on")
    check("7 自由骑无挑战前置", not free, f"challenge.on={free}")
    page.evaluate("window.ride._dbg.state.targetSpeed = 0; window.ride.pause(true)")
    s3 = cam(page)
    page.keyboard.press("n")
    page.wait_for_timeout(400)
    s4 = cam(page)
    check("8 自由骑 N 放行下一段", abs(s4 - (s3 // 1000 * 1000 + 1000 + 500)) < 80, f"camS {s3:.0f}→{s4:.0f}（期望当前段+1 的段中央）")
    page.keyboard.press("2")
    page.wait_for_timeout(200)
    page.keyboard.press("1")
    page.wait_for_timeout(400)
    s5 = cam(page)
    check("9 自由骑编号放行 20500", abs(s5 - 20500) < 50, f"camS={s5:.0f}（按 2→1=1 基场景 21=索引 20 段中央）")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\nv418 探针 {len(results)-len(fails)}/{len(results)} 通过" + (f" · FAIL {len(fails)} 项" if fails else " · 全绿"))
if errors:
    print("页面错误:"); [print(" ", e[:120]) for e in errors[:5]]
raise SystemExit(1 if fails or errors else 0)
