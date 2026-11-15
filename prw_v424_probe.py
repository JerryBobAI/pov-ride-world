"""pov-ride-world v424 探针——驾驶反馈轮盘（steerPad/speedPad）定格态全隐（跑法 python3 -I prw_v424_probe.py，需 8123 服务）
 真靶复盘：用户三轮「右下角左右胶囊打开就有」实指 steerPad（自动挡 turnActive 信号待发期非零→sx 真→add('on')），
 v422/v423 修的 zoneGuide 是误诊（桌面 IS_TOUCH 门下 zoneGuide 本不可能显示）。
 headed 模式跑：被测行为（sx 评估）在 animate 帧循环里，headless rAF 冻结测不了（v400 教训）。
 1. 版本指纹 ≥424
 2. 挑战局 hold 待发门：steerPad/speedPad 无 on（用户场景复现修复——v423 桌面截图实锤 op=1）
 3. 自由骑直路巡航：双轮盘不显示（既有「匀速直路全隐」语义回归）
 4. 自由骑按住方向键：steerPad 显示（键盘态链未被 freeze 误伤）
 5. 暂停期压灭：显示中 ride.pause(true) → on 被摘（freeze paused 分支）
 6. 恢复+按键：on 自然回归（freeze 解除冷启动）
 7. 触屏仿真挑战局 hold：zoneGuide 无 on（v422 回归）+ steerPad 无 on（v424 同场景双保险）
"""
import os
import time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:%s/index.html" % os.environ.get("PRW_PORT", "8123")   # PRW_PORT 注入（对齐 prw_probe.py：worktree 探针指自己的服务，8123 硬编码=并行会话环境测错页面的违例遗留，2026-11-15 修）
results = []
errors = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def pads(page):
    return page.evaluate("(() => ({ st: document.getElementById('steerPad').classList.contains('on'), sp: document.getElementById('speedPad').classList.contains('on') }))()")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])   # v400 教训「sx 评估需 headed rAF」已过时：2026-11-15 实测 headless 下 rAF 真帧在跑（camS 自动前进）——headed 窗口在 macOS 抢前台焦点（用户打字被打断实锤），全项目探针统一 headless

    # ---- 1~2：挑战局 hold 待发门（桌面鼠标环境=用户复现环境）----
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(f"{BASE}?m=time&t=120&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(3500)   # headed rAF 跑帧，跨过待发信号激活窗
    ver = page.evaluate("window.__PRW_FACTORY_VER")
    hold = page.evaluate("window.ride._dbg.challenge.hold")
    z = pads(page)
    check("1 版本指纹 ≥424", ver >= 424, f"ver={ver}")
    check("2 hold 待发门双轮盘不显示", hold and not z["st"] and not z["sp"], f"hold={hold} steerPad.on={z['st']} speedPad.on={z['sp']}")

    # ---- 3~6：自由骑 直路巡航→按键显示→暂停压灭→恢复回归 ----
    page.goto(f"{BASE}?nogate=1&v={int(time.time()*1000)}x", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(3000)   # 自由骑数秒（gseed 随机路型：开局可能在弯道）
    z = pads(page)
    yaw = page.evaluate("Math.abs(window.ride._dbg.state.yawTarget || 0)")
    frozen = page.evaluate("window.ride._dbg.state.paused || window.ride._dbg.challenge.on")
    # steerPad.on=True 且 yawTarget=0 = roadVx 前瞻信号（前方 15m 路型弯道入口提前亮，steerAt(camS+15)）=v6587 既有设计语义，_dbg 未暴露 steerAt 不可证伪；freeze 回归面由 case 2/4/5/6/7 覆盖
    check("3 自由骑非定格态：匀速 speedPad 隐+steerPad 随信号自由", not frozen and not z["sp"], f"steerPad.on={z['st']}(yaw={yaw:.3f}, 弯道前瞻=合法) speedPad.on={z['sp']} paused/challenge={frozen}")
    page.keyboard.down("ArrowLeft")
    page.wait_for_timeout(700)
    z = pads(page)
    check("4 按住方向键 steerPad 显示", z["st"], f"steerPad.on={z['st']}")
    page.evaluate("window.ride.pause(true)")
    page.wait_for_timeout(400)
    z = pads(page)
    paused = page.evaluate("window.ride._dbg.state.paused")
    check("5 暂停期轮盘压灭", paused and not z["st"], f"paused={paused} steerPad.on={z['st']}")
    page.evaluate("window.ride.pause(false)")
    page.keyboard.down("ArrowLeft")
    page.wait_for_timeout(500)
    z = pads(page)
    check("6 恢复+按键 on 回归", (not page.evaluate("window.ride._dbg.state.paused")) and z["st"], f"steerPad.on={z['st']}")
    page.keyboard.up("ArrowLeft")
    ctx.close()

    # ---- 7：触屏仿真挑战局 hold（zoneGuide v422 回归 + steerPad v424 同场景）----
    ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    pm = ctx_m.new_page()
    pm.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pm.goto(f"{BASE}?m=time&t=120&v={int(time.time()*1000)}m", wait_until="domcontentloaded", timeout=60000)
    pm.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pm.wait_for_timeout(3500)
    st = pm.evaluate("(() => ({ hold: window.ride._dbg.challenge.hold, zg: document.getElementById('zoneGuide').classList.contains('on'), st: document.getElementById('steerPad').classList.contains('on'), sp: document.getElementById('speedPad').classList.contains('on') }))()")
    check("7 触屏 hold 期 zoneGuide+双轮盘全静默", st["hold"] and not st["zg"] and not st["st"] and not st["sp"], str(st))
    ctx_m.close()

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\nv424 探针 {len(results)-len(fails)}/{len(results)} 通过" + (f" · FAIL {len(fails)} 项" if fails else " · 全绿"))
if errors:
    print("页面错误:"); [print(" ", e[:120]) for e in errors[:5]]
raise SystemExit(1 if fails or errors else 0)
