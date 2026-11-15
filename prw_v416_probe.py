"""pov-ride-world v416 探针——模式门升格（icon/kbd/快捷键）+ESC 回首页
 1.  指纹 >= 416
 2.  四按钮 mgIco svg 存在（42px 描边 icon 家族）
 3.  kbd 徽标 4 个桌面可见（1/2/3/4）
 4.  键盘 2 → ?m=time&t=120（mgKey 快捷跳转）
 5.  键盘 1 → daily；3 → dist；4 → nogate
 6.  骑行中 ESC → 无参回模式门（gate 显示）
 7.  待发门 ESC → 不 arm 直接回首页（armKey 豁免）
 8.  #modeGate[hidden] 视觉 display:none（回归 v415 修复）
 9.  触屏 kbd 隐藏（media coarse）
"""
import sys, time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3222/index.html"
results, errors = [], []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url, wait=2000):
    page.goto(url + ("&" if "?" in url.split("index.html")[-1] else "?") + "v=%d" % int(time.time() * 1000),
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.challenge", timeout=60000)
    page.wait_for_timeout(wait)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    # ---- 1~3 门升格元素 ----
    load(page, BASE, wait=1200)
    g = page.evaluate("""(() => ({
      ver: window.__PRW_FACTORY_VER,
      icos: document.querySelectorAll('#modeGate .mgIco svg').length,
      kbds: [...document.querySelectorAll('#modeGate .mgBtns kbd')].map(k => ({ t: k.textContent, vis: !!k.offsetParent })),
      gateHidden: document.getElementById('modeGate').hidden
    }))()""")
    check("1 指纹>=416", g["ver"] >= 416, f"ver={g['ver']}")
    check("2 四 icon svg", g["icos"] == 4, f"icos={g['icos']}")
    check("3 kbd 1~4 可见", len(g["kbds"]) == 4 and all(k["vis"] for k in g["kbds"]) and [k["t"] for k in g["kbds"]] == ["1", "2", "3", "4"],
          f"kbds={[k['t'] for k in g['kbds']]}")

    # ---- 4~5 数字快捷键 ----
    page.keyboard.press("Digit2")
    page.wait_for_timeout(900)
    u = page.evaluate("location.search")
    check("4 键盘 2=限时", "m=time" in u and "t=120" in u, f"url={u}")
    for key, frag in (("Digit1", "daily=1"), ("Digit3", "m=dist"), ("Digit4", "nogate=1")):
        load(page, BASE, wait=1100)
        page.keyboard.press(key)
        page.wait_for_timeout(900)
        u2 = page.evaluate("location.search")
        check(f"5 键盘 {key[-1]}={frag}", frag in u2, f"url={u2}")

    # ---- 6 骑行中 ESC 回门 ----
    load(page, f"{BASE}?m=time&t=120", wait=2600)
    page.mouse.click(640, 400)   # arm
    page.wait_for_function("window.ride._dbg.challenge.hold === false", timeout=8000)
    page.keyboard.press("Escape")
    page.wait_for_timeout(1200)
    e1 = page.evaluate("(() => ({ url: location.search, gateHidden: document.getElementById('modeGate').hidden, gateVis: getComputedStyle(document.getElementById('modeGate')).display }))()")
    check("6 骑行 ESC 回模式门", e1["url"] == "" and not e1["gateHidden"] and e1["gateVis"] != "none",
          f"url={e1['url']!r} gateHidden={e1['gateHidden']} display={e1['gateVis']}")

    # ---- 7 待发门 ESC 不 arm ----
    load(page, f"{BASE}?m=time&t=120", wait=2600)
    h0 = page.evaluate("window.ride._dbg.challenge.hold")
    page.keyboard.press("Escape")
    page.wait_for_timeout(1200)
    e2 = page.evaluate("location.search")
    check("7 待发门 ESC 不 arm 回首页", h0 is True and e2 == "", f"hold={h0} url={e2!r}")

    # ---- 8 hidden 视觉回归（case7 ESC 后页面已是无参门=须重新直入挑战再断言） ----
    load(page, f"{BASE}?m=time&t=120", wait=1800)
    h1 = page.evaluate("getComputedStyle(document.getElementById('modeGate')).display")
    check("8 挑战直入门不显示", h1 == "none", f"display={h1}")

    # ---- 10 v417 结算屏 ESC=返回上一层（回该模式待发门） ----
    page.mouse.click(640, 400)   # arm（case8 load 后处于待发门）
    page.wait_for_function("window.ride._dbg.challenge.hold === false", timeout=8000)
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(1600)
    done0 = page.evaluate("window.ride._dbg.challenge.done")
    page.keyboard.press("Escape")
    page.wait_for_timeout(1500)
    e3 = page.evaluate("(() => ({ url: location.search, hold: window.ride._dbg.challenge.hold, on: window.ride._dbg.challenge.on, gateHidden: document.getElementById('modeGate').hidden }))()")
    check("10 结算 ESC 回待发门不回首页", done0 is True and "m=time" in e3["url"] and e3["hold"] is True and e3["gateHidden"],
          f"done={done0} url={e3['url']} hold={e3['hold']} gateHidden={e3['gateHidden']}")

    ctx.close()

    # ---- 9 触屏 kbd 隐藏 ----
    dev = p.devices["iPhone 13"]
    for k in ("viewport", "screen", "is_mobile", "has_touch"):
        dev.pop(k, None)
    ictx = browser.new_context(**dev, viewport={"width": 844, "height": 390},
                               screen={"width": 844, "height": 390}, is_mobile=True, has_touch=True)
    ip = ictx.new_page()
    ip.on("pageerror", lambda e: errors.append("iphone pageerror: " + str(e)))
    ip.goto(f"{BASE}?v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    ip.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    ip.wait_for_timeout(1500)
    tk = ip.evaluate("[...document.querySelectorAll('#modeGate .mgBtns kbd')].map(k => getComputedStyle(k).display)")
    check("9 触屏 kbd 隐藏", tk and all(d == "none" for d in tk), f"displays={tk}")
    ictx.close()
    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\nv416 探针: {len(results) - len(fails)}/{len(results)} PASS" + (f"  FAIL {len(fails)}" if fails else ""))
if errors:
    print("页面错误:")
    for e in errors[:6]:
        print("  " + e[:200])
sys.exit(1 if (fails or errors) else 0)
