"""pov-ride-world v629 幸运可感知探针（ITERATION_SPEC 10.179）
S1. 轮盘局顶排常显：arm+luckSet(37) 骑行中 → #luckSlot 显形 + 条宽 37%+数字（挑战 tick 每帧同步链;v640 进度条）
S2. 零值也常显：luckSet(0) → 条 0%+数字 0（空条自然态+非隐藏=值变才写 DOM 缓存链）
S3. 局外隐藏：自由骑（无挑战局）→ #luckSlot hidden（D6 局外隐藏哲学保留）
S4. 静态文案断言：rgLuck 星级口径+零值引导词条+涨值后缀词条在源（纯字符串替换,运行时触发依赖真实骑到轮盘段,静态足矣）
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
    slot = page.evaluate("(() => { const s = document.getElementById('luckSlot'); return { hidden: s.hidden, n: s.querySelector('b').textContent, w: (s.querySelector('i')||{}).style ? s.querySelector('i').style.width : '' }; })()")
    check("S1 轮盘局顶排常显条37%+数字37", not slot["hidden"] and slot["n"] == "37" and slot["w"] == "37%",
          f"hidden={slot['hidden']} n={slot['n']}(挑战 tick 每帧同步+luckSet 断言口;v640 进度条连续填充)")
    page.evaluate("window.ride._dbg.luckSet(0)")
    page.wait_for_timeout(400)
    slot2 = page.evaluate("(() => { const s = document.getElementById('luckSlot'); return { hidden: s.hidden, n: s.querySelector('b').textContent, w: (s.querySelector('i')||{}).style ? s.querySelector('i').style.width : '' }; })()")
    check("S2 零值也常显条0%+数字0", not slot2["hidden"] and slot2["n"] == "0" and slot2["w"] == "0%",
          f"hidden={slot2['hidden']} n={slot2['n']}(0 也显=空条自然态;缓存键 '37'→'0'=值变才写)")

    # ---- S3: 自由骑局外隐藏 ----
    load(page, "nogate=1")
    page.wait_for_timeout(400)
    slot3 = page.evaluate("(() => { const s = document.getElementById('luckSlot'); return { hidden: s.hidden, n: s.querySelector('b').textContent, w: (s.querySelector('i')||{}).style ? s.querySelector('i').style.width : '' }; })()")
    check("S3 局外隐藏", slot3["hidden"],
          f"hidden={slot3['hidden']}(自由骑无轮盘局=D6 局外隐藏保留)")

    browser.close()

# ---- S4: 静态文案断言 ----
src = open("index.html", encoding="utf-8").read()
s4 = all(x in src for x in ("✦ 运气 {stars} · 高档概率 +{m}%", "每币+1 · 贴边+3 极速+2 连收+4", " · ✦运+{n}", "luckFill"))
check("S4 静态文案四件齐", s4, "rgLuck 星级浮窗口径+零值引导+涨值后缀词条+luckStars 同步")

fails = [r for r in results if not r[1]]
print(f"\n== v640 幸运进度条探针 {len(results) - len(fails)}/{len(results)} 绿 ==")
if fails:
    for n, _, d in fails:
        print(f"  FAIL {n}: {d}")
    raise SystemExit(1)
