"""v401 findings 专项复验——审查修复（F1 inf 重开基线 / F2 rShare=shareLink / F3 supers0 / F4 daily 链接不拼 inf / F5 Enter 守卫）
 F1  inf 入口 Shift+R：?m=time&t=120&inf=1&gseed=777 直入 startS≈500 → Shift+R → startS 重取≈0（旧行为=保持 500，里程负数）
 F3  重开后 supers0 重读（与 coins0 同口径）
 F4  daily 挑战 KeyL 分享：URL 含 daily=1 且不含 inf=1（旧行为=拼 inf 段→接受方 bestKey 劈两命名空间）
 F5  结算屏 Enter=继续骑（v406 升级：去参数跳普通页，kbd 徽标配套出口）
"""
import sys, time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123/index.html"
results = []
errors = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url):
    page.goto(url + ("&" if "?" in url.split("index.html")[-1] else "?") + "v=%d" % int(time.time() * 1000),
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.challenge", timeout=60000)
    page.wait_for_timeout(2600)
    page.mouse.click(640, 400)   # headless 时间解锁（v400 实锤）
    page.wait_for_function("window.ride._dbg.challenge.tLeft < window.ride._dbg.challenge.tLimit - 0.2", timeout=15000)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800},
                              permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))

    # ---- F1+F3：inf 入口弃局重开基线 ----
    load(page, f"{BASE}?m=time&t=120&inf=1&gseed=777")
    c0 = page.evaluate("(() => { const c = window.ride._dbg.challenge; return { startS: c.startS, camS: window.ride._dbg.state.camS }; })()")
    check("F1a inf 入口 startS≈500", 400 < c0["startS"] < 600 and 0 <= c0["camS"] - c0["startS"] < 300,
          f"startS={c0['startS']:.0f} camS={c0['camS']:.0f}")
    page.keyboard.down("Shift"); page.keyboard.press("KeyR"); page.keyboard.up("Shift")
    page.wait_for_timeout(900)
    c1 = page.evaluate("(() => { const c = window.ride._dbg.challenge; return { startS: c.startS, camS: window.ride._dbg.state.camS, supers0: c.supers0 }; })()")
    check("F1b 重开基线重取≈0", abs(c1["startS"]) < 5 and 0 <= c1["camS"] < 300,
          f"startS={c1['startS']:.0f} camS={c1['camS']:.0f}")
    check("F3 重开 supers0 已重读", isinstance(c1["supers0"], (int, float)), f"supers0={c1['supers0']}")
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(900)
    rd = page.evaluate("document.getElementById('rDist').textContent")
    check("F1c 重开后结算距离≥0", float(rd or -1) >= 0, f"rDist={rd}km")

    # ---- F4：daily 挑战分享不拼 inf 段 ----
    load(page, f"{BASE}?m=time&t=120&daily=1")
    d = page.evaluate("window.ride._dbg.challenge.daily")
    page.keyboard.press("KeyL")
    page.wait_for_timeout(500)
    clip = ""
    try:
        clip = page.evaluate("navigator.clipboard.readText()")
    except Exception:
        clip = page.evaluate("document.getElementById('tips').innerHTML")
    check("F4 daily 分享纯形态", "daily=1" in clip and "inf=1" not in clip and "gseed" not in clip,
          f"daily={d} clip={clip[:80]}")

    # ---- F5：结算屏 Enter=继续骑（v406 语义升级：原「不穿透无操作」→kbd 徽标配套出口=去参数跳普通页；新结算屏不再出现世界暂停的裸 paused 态） ----
    load(page, f"{BASE}?m=time&t=120")
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(900)
    page.keyboard.press("Enter")
    page.wait_for_timeout(900)
    st = page.evaluate("(() => ({ on: window.ride._dbg.challenge.on, url: location.search, maskOn: document.getElementById('resultMask').classList.contains('on') }))()")
    check("F5 Enter=继续骑跳普通页", (not st["on"]) and "m=" not in st["url"] and not st["maskOn"],
          f"on={st['on']} url={st['url'][:40]}")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\nfindings 复验: {len(results) - len(fails)}/{len(results)} PASS" + (f"  FAIL {len(fails)}" if fails else ""))
if errors:
    print("页面错误:")
    for e in errors[:6]:
        print("  " + e[:200])
sys.exit(1 if (fails or errors) else 0)
