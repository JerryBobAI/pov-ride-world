"""pov-ride-world v629 幸运可感知探针（ITERATION_SPEC 10.179）
S1. 轮盘局顶排常显：arm+luckSet(37) 骑行中 → #luckSlot 显形 + 数字 '37/100'（挑战 tick 每帧同步链）
S2. 零值也常显：luckSet(0) → '0/100'（满分概念+非隐藏=值变才写 DOM 缓存链）
S3. 局外隐藏：自由骑（无挑战局）→ #luckSlot hidden（D6 局外隐藏哲学保留）
S4. 静态文案断言：rgLuck 满分口径 n/100+零值引导词条+涨值后缀词条在源（纯字符串替换,运行时触发依赖真实骑到轮盘段,静态足矣）
"""
import os, time
from playwright.sync_api import sync_playwright

PORT = os.environ.get("PRW_PORT", "5200")
results = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url_m, wait=900):
    page.goto(f"http://127.0.0.1:{PORT}/index.html?{url_m}&v={int(time.time()*1000)}",
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.evaluate("window.ride._dbg.audio && window.ride._dbg.audio.ctx && window.ride._dbg.audio.ctx.resume()")
    page.wait_for_timeout(wait)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()

    # ---- S1+S2: 轮盘局常显链 ----
    load(page, "m=roll&gseed=777")
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.evaluate("window.ride._dbg.luckSet(37)")
    page.evaluate("window.ride.setS(8000)")
    page.wait_for_timeout(500)
    slot = page.evaluate("(() => { const s = document.getElementById('luckSlot'); return { hidden: s.hidden, n: s.querySelector('b').textContent }; })()")
    check("S1 轮盘局顶排常显37/100", not slot["hidden"] and slot["n"] == "37/100",
          f"hidden={slot['hidden']} n={slot['n']}(挑战 tick 每帧同步+luckSet 断言口)")
    page.evaluate("window.ride._dbg.luckSet(0)")
    page.wait_for_timeout(400)
    slot2 = page.evaluate("(() => { const s = document.getElementById('luckSlot'); return { hidden: s.hidden, n: s.querySelector('b').textContent }; })()")
    check("S2 零值也常显0/100", not slot2["hidden"] and slot2["n"] == "0/100",
          f"hidden={slot2['hidden']} n={slot2['n']}(0 也显=满分概念;缓存键变化 '37/100'→'0/100'=值变才写)")

    # ---- S3: 自由骑局外隐藏 ----
    load(page, "nogate=1")
    page.wait_for_timeout(400)
    slot3 = page.evaluate("(() => { const s = document.getElementById('luckSlot'); return { hidden: s.hidden, n: s.querySelector('b').textContent }; })()")
    check("S3 局外隐藏", slot3["hidden"],
          f"hidden={slot3['hidden']}(自由骑无轮盘局=D6 局外隐藏保留)")

    browser.close()

# ---- S4: 静态文案断言 ----
src = open("index.html", encoding="utf-8").read()
s4 = all(x in src for x in ("✦ 幸运 {n}/100", "手动骑蓄运:贴边+3 极速+2 连收+4", " · ✦运+{n}", "luckHudSyncTick"))
check("S4 静态文案四件齐", s4, "rgLuck 满分口径+零值引导+涨值后缀词条+同步函数")

fails = [r for r in results if not r[1]]
print(f"\n== v629 幸运可感知探针 {len(results) - len(fails)}/{len(results)} 绿 ==")
if fails:
    for n, _, d in fails:
        print(f"  FAIL {n}: {d}")
    raise SystemExit(1)
