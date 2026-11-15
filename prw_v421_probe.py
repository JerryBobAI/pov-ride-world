"""pov-ride-world v421 探针——右上角速度块竖排成方形（跑法 python3 -I prw_v421_probe.py，需 8123 服务）
 1. 版本指纹 421
 2. #speed computed：font 26px / flex column / 右对齐
 3. small（KM/H）：margin-top 2px 竖排第二行
 4. 量测读数：速度块宽 ≤ 齿轮宽+8px 且宽高比 ≤1.5（=方形诉求落地，CSS 改动必读 rect——css-override 记忆规矩）
 5. 右上角截图自检（贴路径不 open）
"""
import time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123/index.html"
results = []
errors = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(f"{BASE}?nogate=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(2600)

    ver = page.evaluate("window.__PRW_FACTORY_VER")
    check("1 版本指纹 ≥421", ver >= 421, f"ver={ver}")   # 放宽为下界=行为探针长期可回归（当前代目见 v422 探针）

    cs = page.evaluate("""(() => {
      const sp = getComputedStyle(document.getElementById('speed'));
      const sm = getComputedStyle(document.querySelector('#speed small'));
      return { fs: sp.fontSize, dir: sp.flexDirection, ai: sp.alignItems, smMt: sm.marginTop, smFs: sm.fontSize };
    })()""")
    check("2 #speed 26px+column+右对齐", cs["fs"] == "26px" and cs["dir"] == "column" and cs["ai"] == "flex-end", str(cs))
    check("3 KM/H 竖排第二行", cs["smMt"] == "2px" and cs["smFs"] == "8px", str(cs))

    m = page.evaluate("""(() => {
      const sp = document.getElementById('speed').getBoundingClientRect();
      const g = document.getElementById('gearBtn').getBoundingClientRect();
      return { sw: +sp.width.toFixed(1), sh: +sp.height.toFixed(1), gw: +g.width.toFixed(1), gh: +g.height.toFixed(1) };
    })()""")
    ratio = m["sw"] / max(m["sh"], 1)
    check("4 方形量测（宽≤齿轮+8，宽高比≤1.5）", m["sw"] <= m["gw"] + 8 and ratio <= 1.5,
          f"speed={m['sw']}x{m['sh']} ratio={ratio:.2f} gear={m['gw']}x{m['gh']}")

    page.screenshot(path="v421_corner.png", clip={"x": 1280 - 260, "y": 0, "width": 260, "height": 140})
    print("   截图: v421_corner.png（右上角 260x140 裁剪）")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\nv421 探针 {len(results)-len(fails)}/{len(results)} 通过" + (f" · FAIL {len(fails)} 项" if fails else " · 全绿"))
if errors:
    print("页面错误:"); [print(" ", e[:120]) for e in errors[:5]]
raise SystemExit(1 if fails or errors else 0)
