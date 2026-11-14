"""pov-ride-world v422 探针——分区胶囊暂停态压灭（跑法 python3 -I prw_v422_probe.py，需 8123 服务）
 1. 版本指纹 422
 2. 挑战局 hold 待发期胶囊不登场（1.2s 定时触发时 hold=true→挂 arm 链，v415 语义保持）
 3. 触屏自由骑局：1.2s 后胶囊登场（pointer:coarse emulation）
 4. 暂停→胶囊每帧压灭（opacity 0；arm 后 900ms 定时器落暂停期照弹的场景同被收敛）
 5. 恢复→剩余窗内胶囊回来
 6. 桌面（非触屏）永不登场（IS_TOUCH 门回归）
"""
import time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123/index.html"
results = []
errors = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def zg(page):
    return page.evaluate("(() => { const z = document.getElementById('zoneGuide'); return { on: z.classList.contains('on'), op: parseFloat(getComputedStyle(z).opacity) }; })()")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])

    # ---- 1~2：挑战局 hold 期（触屏 emulation）----
    ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page = ctx_m.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(f"{BASE}?m=time&t=120&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.challenge", timeout=60000)
    ver = page.evaluate("window.__PRW_FACTORY_VER")
    check("1 版本指纹 ≥422", ver >= 422, f"ver={ver}")
    page.wait_for_timeout(1800)   # 跨过 1.2s 登场定时
    hold = page.evaluate("window.ride._dbg.challenge.hold")
    z = zg(page)
    check("2 hold 待发期胶囊不登场", hold and not z["on"], f"hold={hold} zoneGuide.on={z['on']}")
    # 慢加载时序窗（1.2s 定时早于 hold 置位=真机误弹）headless 复现不了（加载快+rAF 冻结）——v423 修法=URL 静态判定（m=time/dist 挂 arm 链），真机复测闭环
    page.touchscreen.tap(195, 422)   # 点按开始=arm（capture 拦截）+解锁 rAF
    page.wait_for_function("window.ride._dbg.challenge.hold === false", timeout=8000)
    page.wait_for_function("document.getElementById('zoneGuide').classList.contains('on')", timeout=6000)   # arm 后 900ms 登场链（v415 端到端回归）
    check("2b arm 后胶囊正常登场（v415 链未被改坏）", True, "900ms 登场链 on=True")

    # ---- 3~5：自由骑局 登场→暂停压灭→恢复回归 ----
    page.goto(f"{BASE}?nogate=1&v={int(time.time()*1000)}x", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_function("document.getElementById('zoneGuide').classList.contains('on')", timeout=10000)   # 只等 class（headless CSS 过渡冻结不可靠，opacity 断言退役）
    z1 = zg(page)
    check("3 触屏局胶囊登场", z1["on"], f"on={z1['on']} opacity={z1['op']}")
    page.evaluate("window.ride.pause(true)")   # 调试口翻暂停（触屏 tap 有「首次手势只开声不暂停」静默链不可模拟；帧收敛逻辑与暂停来源无关）
    page.wait_for_function("!document.getElementById('zoneGuide').classList.contains('on')", timeout=3000)
    paused = page.evaluate("window.ride._dbg.state.paused")
    z2 = zg(page)
    check("4 暂停态胶囊压灭（class 收敛）", paused and not z2["on"], f"paused={paused} on={z2['on']} opacity={z2['op']}（视觉淡出 CSS 过渡 headless 冻结不判）")
    page.evaluate("window.ride.pause(false)")   # 恢复（show 后 ~1s 内=远在 7500ms 窗内）
    page.wait_for_function("document.getElementById('zoneGuide').classList.contains('on')", timeout=3000)
    z3 = zg(page)
    check("5 恢复后剩余窗内回归", (not page.evaluate("window.ride._dbg.state.paused")) and z3["on"], f"on={z3['on']} opacity={z3['op']}")
    ctx_m.close()

    # ---- 6：桌面永不登场（回归） ----
    ctx_d = browser.new_context(viewport={"width": 1280, "height": 800})
    pd = ctx_d.new_page()
    pd.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pd.goto(f"{BASE}?nogate=1&v={int(time.time()*1000)}y", wait_until="domcontentloaded", timeout=60000)
    pd.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pd.wait_for_timeout(2200)   # 跨过 1.2s 定时
    zd = zg(pd)
    check("6 桌面不登场", not zd["on"] and zd["op"] == 0, f"on={zd['on']} opacity={zd['op']}")
    ctx_d.close()

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\nv422 探针 {len(results)-len(fails)}/{len(results)} 通过" + (f" · FAIL {len(fails)} 项" if fails else " · 全绿"))
if errors:
    print("页面错误:"); [print(" ", e[:120]) for e in errors[:5]]
raise SystemExit(1 if fails or errors else 0)
