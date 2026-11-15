"""pov-ride-world v415 探针——模式选择门（v414）+分区引导显隐时机（v415）+KM/H 缩小
 1.  指纹 >= 415
 2.  无参直入 → modeGate 显示（hidden=false）+ modeGateHold 世界定格（state.time≈0）
 3.  门期 zoneGuide 不预演（classList 无 on）
 4.  点 mgTime → 跳 ?m=time&t=120（两段式入口第一段）
 5.  待发门期 challenge.zoneGuideArm 已挂（延后链就绪）+ zoneGuide 不显示
 6.  arm（click）→ zoneGuideArm 被消费（null）=延后链终点触发
 7.  #speed small font-size 9px（KM/H 缩小）
 8.  nogate=1 自由骑 → zoneGuideArm 未挂（原 1.2s 行为保留）
 9.  触屏模拟（iPhone）：自由骑 2.5s 后 zoneGuide.on=true（原行为触屏可见）
 10. 触屏模拟：待发门 3s zoneGuide 仍不在；tap=arm 后 1.8s zoneGuide.on=true（v415 用户可见修复）
 11. 触屏模拟待发门期「左右滑·转向区」胶囊 getBoundingClientRect 高度 0（不可见）
 12. 模式门 mgFree（自由骑白调）→ ?nogate=1
"""
import sys, time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3222/index.html"
results, errors = [], []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url, wait=2200):
    page.goto(url + ("&" if "?" in url.split("index.html")[-1] else "?") + "v=%d" % int(time.time() * 1000),
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.challenge", timeout=60000)
    page.wait_for_timeout(wait)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    # ---- 1~4 模式选择门 ----
    load(page, BASE, wait=1500)
    g = page.evaluate("""(() => ({
      ver: window.__PRW_FACTORY_VER,
      gateHidden: document.getElementById('modeGate').hidden,
      time: window.ride._dbg.state.time,
      zgOn: document.getElementById('zoneGuide').classList.contains('on')
    }))()""")
    check("1 指纹>=415", g["ver"] >= 415, f"ver={g['ver']}")
    check("2 模式门显示+世界定格", (not g["gateHidden"]) and g["time"] < 0.1, f"gateHidden={g['gateHidden']} time={g['time']:.2f}")
    check("3 门期 zoneGuide 不预演", not g["zgOn"], f"zgOn={g['zgOn']}")
    page.evaluate("document.getElementById('mgTime').click()")
    page.wait_for_timeout(900)
    u = page.evaluate("location.search")
    check("4 mgTime 跳限时", "m=time" in u and "t=120" in u, f"url={u}")

    # ---- 5~7 待发门 zoneGuide 延后链+KM/H ----
    load(page, f"{BASE}?m=time&t=120", wait=2600)
    h = page.evaluate("""(() => ({
      hold: window.ride._dbg.challenge.hold,
      zgOn: document.getElementById('zoneGuide').classList.contains('on'),
      kmh: getComputedStyle(document.querySelector('#speed small')).fontSize
    }))()""")
    check("5 待发门不显示引导（桌面不挂链=IS_TOUCH 前置，挂链断言在触屏段）", not h["zgOn"] and h["hold"],
          f"zgOn={h['zgOn']} hold={h['hold']}")
    page.mouse.click(640, 400)   # arm
    page.wait_for_timeout(1800)   # 900ms 延迟+余量
    a = page.evaluate("(() => ({ arm: window.ride._dbg.challenge.zoneGuideArm, hold: window.ride._dbg.challenge.hold }))()")
    check("6 arm 消费 zoneGuideArm", a["arm"] is None and not a["hold"], f"arm={a['arm']} hold={a['hold']}")
    check("7 KM/H 9px", h["kmh"] == "9px", f"fontSize={h['kmh']}")

    # ---- 8 自由骑原行为 ----
    load(page, f"{BASE}?nogate=1", wait=2600)
    f = page.evaluate("(() => ({ arm: window.ride._dbg.challenge.zoneGuideArm, hold: window.ride._dbg.challenge.hold }))()")
    check("8 自由骑 zoneGuideArm 未挂", f["arm"] is None and not f["hold"], f"arm={f['arm']} hold={f['hold']}")

    # ---- 12 mgFree 白调出口 ----
    load(page, BASE, wait=1200)
    page.evaluate("document.getElementById('mgFree').click()")
    page.wait_for_timeout(900)
    u2 = page.evaluate("location.search")
    check("12 mgFree 跳自由骑", "nogate=1" in u2, f"url={u2}")

    ctx.close()

    # ---- 9~11 触屏模拟 ----
    iphone = p.devices["iPhone 13"]
    ictx = browser.new_context(**iphone, permissions=[])
    ip = ictx.new_page()
    ip.on("pageerror", lambda e: errors.append("iphone pageerror: " + str(e)))

    ip.goto(f"{BASE}?nogate=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    ip.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    ip.wait_for_timeout(2500)
    z0 = ip.evaluate("document.getElementById('zoneGuide').classList.contains('on')")
    check("9 触屏自由骑引导照常", z0, f"zgOn={z0}")

    ip.goto(f"{BASE}?m=time&t=120&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    ip.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    ip.wait_for_timeout(3000)   # 越过原 1.2s 定时窗
    z1 = ip.evaluate("""(() => {
      const z = document.getElementById('zoneGuide');
      return { on: z.classList.contains('on'), op: getComputedStyle(z).opacity, arm: typeof window.ride._dbg.challenge.zoneGuideArm };
    })()""")
    check("10 触屏待发门引导不弹+延后链已挂", not z1["on"] and z1["arm"] == "function", f"zgOn={z1['on']} arm={z1['arm']}（evaluate 走 JSON 序列化，function 须用 typeof 读）")
    check("11 转向胶囊不可见（opacity 0）", z1["op"] == "0", f"zoneGuide opacity={z1['op']}（opacity 不改布局，断言算透明度）")
    ip.touchscreen.tap(200, 400)   # arm（触屏点按开始）
    ip.wait_for_timeout(1800)
    z2 = ip.evaluate("(() => ({ on: document.getElementById('zoneGuide').classList.contains('on'), hold: window.ride._dbg.challenge.hold, arm: window.ride._dbg.challenge.zoneGuideArm }))()")
    check("10b arm 后引导登场+链已消费", z2["on"] and not z2["hold"] and z2["arm"] is None, f"zgOn={z2['on']} hold={z2['hold']} arm={z2['arm']}")

    ictx.close()
    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\nv415 探针: {len(results) - len(fails)}/{len(results)} PASS" + (f"  FAIL {len(fails)}" if fails else ""))
if errors:
    print("页面错误:")
    for e in errors[:6]:
        print("  " + e[:200])
sys.exit(1 if (fails or errors) else 0)
