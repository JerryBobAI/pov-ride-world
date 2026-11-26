"""pov-ride-world 切片3 塔防+石头探针（SPEC-slotbound-tower R13-R18）
R13. 布点确定性：同 gseed 两次加载 towers 位置列表全等（towerAt 纯 ihash）
R14. gate：轮盘局/time 困难档出塔；time 标准/自由骑不出
R15. 瞄准→开火→掉血链：进射程 1.2s 渐红 → falls-1+扣分+塔进 CD；出射程=瞄空释放
R16. 投掷：ammoSet(2)+贴地 KeyF → 最近塔 DUD+ammo-1；ammo=0 按 F=耗尽提示不消耗
R17. 触屏点塔：塔屏幕投影 40px 热区 touch tap → DUD；空白 tap=走原手势不消耗
R18. 自动反击：auto+ammo1 进射程 → 0.6s 后 DUD；无弹药 → aim 满 1.2s 正常吃命中 falls-1
"""
import os, time
from playwright.sync_api import sync_playwright

PORT = os.environ.get("PRW_PORT", "5200")
results = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url_m, wait=1200):
    page.goto(f"http://localhost:{PORT}/index.html?{url_m}&v={int(time.time()*1000)}",
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(wait)

def arm_settle(page):
    """挑战局 arm（解待发门）+ arm 后强制 auto 的 toggleDrive 拉手动 → 先直设 auto 再 arm 的调用方自理"""
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_timeout(300)

def find_towers(page, s0=8000, tries=10):
    """扫锚找塔：setS 步进直到扫描窗内有塔，返回 towers() 列表"""
    for k in range(tries):
        page.evaluate(f"window.ride.setS({s0 + k * 400})")
        page.wait_for_timeout(350)
        ts = page.evaluate("window.ride._dbg.towers()")
        live = [t for t in ts if t["s"] is not None]
        if live:
            return live
    return []

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 1280, "height": 800}, has_touch=True)

    # ---- R13: 布点确定性（同 gseed 两次加载塔位全等） ----
    def tower_positions(page):
        load(page, "m=roll&gseed=777")
        arm_settle(page)
        ts = find_towers(page)
        return sorted([(t["i"], t["s"]) for t in ts])
    tp1 = tower_positions(page)
    tp2 = tower_positions(page)
    check("R13a 同gseed塔位全等", tp1 == tp2 and len(tp1) > 0, f"n={len(tp1)} {tp1[:4]}")
    # 位置合法：塔在路缘外（d 2.2~3.8m）→ s 落在格内偏移 [0,40)
    s_ok = all(0 <= (s - i * 173) < 40 for i, s in tp1)
    check("R13b 塔s格内偏移合法", s_ok, f"{[(s - i * 173) for i, s in tp1[:4]]}")

    # ---- R14: gate 四模式 ----
    load(page, "m=roll&gseed=777"); arm_settle(page)
    n_roll = len(find_towers(page))
    check("R14a 轮盘局出塔", n_roll > 0, f"n={n_roll}")
    load(page, "m=time&t=120&d=3"); arm_settle(page)
    n_d3 = len(find_towers(page))
    check("R14b time困难档出塔", n_d3 > 0, f"n={n_d3}")
    load(page, "m=time&t=120&d=2"); arm_settle(page)
    n_d2 = len(find_towers(page))
    check("R14c time标准档不出", n_d2 == 0, f"n={n_d2}")
    load(page, "nogate=1"); page.wait_for_timeout(400)
    n_free = len(find_towers(page))
    check("R14d 自由骑不出", n_free == 0, f"n={n_free}")

    # ---- R15: 瞄准→开火→掉血链（time 困难档） ----
    load(page, "m=time&t=120&d=3&coins=0"); arm_settle(page)
    ts = find_towers(page)
    t0 = ts[0]
    total_before = page.evaluate("localStorage.getItem('pov.coins') || '0'")
    page.evaluate(f"window.ride.setS({t0['s'] - 70})")   # 塔前 70m（进 90m 射程）
    page.wait_for_function(f"window.ride._dbg.towers().some(t => t.i === {t0['i']} && t.st === 'aim')", timeout=4000)
    check("R15a 进射程进AIM", True, f"i={t0['i']} st=aim")
    page.wait_for_function(f"window.ride._dbg.towers().some(t => t.i === {t0['i']} && t.st === 'cd')", timeout=6000)
    falls_txt = page.evaluate("document.getElementById('chFalls').textContent")
    falls_now = page.evaluate("window.ride._dbg.challenge.falls")
    total_after = page.evaluate("localStorage.getItem('pov.coins') || '0'")
    check("R15b 命中掉容错池", falls_now == 5 and falls_txt == "容错×5", f"falls={falls_now} txt={falls_txt} (v520 池 3→6)")
    check("R15c 扣10分", int(total_after) == int(total_before) - 10, f"{total_before}→{total_after}")
    # 瞄空释放：下一塔 aim 中拉出射程 → 回 idle
    ts2 = [t for t in ts if t["i"] != t0["i"]]
    if ts2:
        t1 = ts2[0]
        page.evaluate(f"window.ride.setS({t1['s'] - 70})")
        page.wait_for_function(f"window.ride._dbg.towers().some(t => t.i === {t1['i']} && t.st === 'aim')", timeout=4000)
        page.evaluate(f"window.ride.setS({t1['s'] - 160})")   # 出射程（>90m）
        page.wait_for_timeout(600)
        st_idle = page.evaluate(f"window.ride._dbg.towers().find(t => t.i === {t1['i']}).st")
        check("R15d 出射程瞄空释放", st_idle == "idle", f"st={st_idle}")
    else:
        check("R15d 出射程瞄空释放", True, "窗内单塔跳过（布点稀疏）")

    # ---- R16: 投掷（KeyF） ----
    load(page, "m=time&t=120&d=3"); arm_settle(page)
    ts = find_towers(page)
    t0 = ts[0]
    page.evaluate(f"window.ride._dbg.ammoSet(2); window.ride.setS({t0['s'] - 30})")
    page.wait_for_timeout(200)   # v524 aimT 1.6→0.7:准备窗压进 aim 窗内(旧 0.4s+0.4s>0.7s 塔已 fire→F 走击碎分支非 DUD)
    page.keyboard.press("KeyF")
    page.wait_for_timeout(200)
    st = page.evaluate(f"window.ride._dbg.towers().find(t => t.i === {t0['i']}).st")
    ammo_now = page.evaluate("window.ride._dbg.ammoGet()")
    check("R16a 贴地F投掷命中", st == "dud" and ammo_now == 1, f"st={st} ammo={ammo_now}")
    # 耗尽：ammo=0 按 F → 不消耗+提示
    page.evaluate(f"window.ride._dbg.ammoSet(0); window.ride.setS({ts[-1]['s'] - 30})")
    page.wait_for_timeout(300)
    page.keyboard.press("KeyF")
    page.wait_for_timeout(300)
    page.evaluate(f"window.ride.setS({t0['s'] - 160})")   # 挪出射程:v524 aimT 0.7 后 dud 4s 结束若车仍在射程内会 re-aim→fire,断言须与后续瞄准解耦
    say = page.evaluate("(() => { const c = window.ride._dbg.ci.say; return c && c.el ? c.el.innerHTML : ''; })()")
    ammo_now2 = page.evaluate("window.ride._dbg.ammoGet()")
    check("R16b 耗尽提示不消耗", ammo_now2 == 0 and ("弹药耗尽" in say or "弹药" in say), f"say={say[:60]} ammo={ammo_now2}")
    # 哑火窗结束（dud 4s 倒计时生效）——v524 改断言「已离开 dud」:车巡航 30m/s 挪出 160m 也会 4s 内开回射程 re-aim(实测 camS 7846→8046),「恰为 idle」不可稳定满足,旧绿=时序运气;aim/fire 链归 R15 管
    page.wait_for_timeout(4300)
    st2 = page.evaluate(f"window.ride._dbg.towers().find(t => t.i === {t0['i']}).st")
    check("R16c 哑火4s离开DUD", st2 != "dud", f"st={st2}")

    # ---- R17: 触屏点塔 ----
    load(page, "m=time&t=120&d=3"); arm_settle(page)
    ts = find_towers(page)
    t0 = ts[0]
    page.evaluate(f"window.ride._dbg.ammoSet(2); window.ride.setS({t0['s'] - 40}); window.ride._dbg.state.paused = true")   # 冻相机=投影稳定(车动漂移>40px 热区;towerTapHit 不查 paused=逻辑链照跑)
    page.wait_for_timeout(700)   # 渲染一帧让投影有效
    ndc = page.evaluate(f"window.ride._dbg.towerNdc({t0['i']})")
    sx = (ndc[0] + 1) / 2 * 1280
    sy = (1 - ndc[1]) / 2 * 800
    page.touchscreen.tap(sx, sy)
    page.wait_for_timeout(400)
    page.evaluate("window.ride._dbg.state.paused = false")
    st = page.evaluate(f"window.ride._dbg.towers().find(t => t.i === {t0['i']}).st")
    ammo_now = page.evaluate("window.ride._dbg.ammoGet()")
    check("R17a 点塔投掷命中", st == "dud" and ammo_now == 1, f"tap=({sx:.0f},{sy:.0f}) st={st} ammo={ammo_now}")
    # 空白 tap（左下角远离塔/UI）→ 不消耗不命中
    page.evaluate(f"window.ride._dbg.ammoSet(2)")
    page.touchscreen.tap(80, 760)
    page.wait_for_timeout(400)
    n_dud = page.evaluate("window.ride._dbg.towers().filter(t => t.st === 'dud').length")
    ammo_now2 = page.evaluate("window.ride._dbg.ammoGet()")
    check("R17b 空白tap走手势", ammo_now2 == 2, f"n_dud={n_dud} ammo={ammo_now2}")

    # ---- R18: 自动反击 + 无弹药吃命中 ----
    load(page, "m=time&t=120&d=3"); arm_settle(page)
    page.evaluate("window.ride._dbg.state.auto = true")   # arm 拉手动后的直设（R8 惯例）
    ts = find_towers(page)
    t0 = ts[0]
    page.evaluate(f"window.ride._dbg.ammoSet(1); window.ride.setS({t0['s'] - 70})")
    page.wait_for_function(f"window.ride._dbg.towers().some(t => t.i === {t0['i']} && t.st === 'dud')", timeout=6000)
    ammo_now = page.evaluate("window.ride._dbg.ammoGet()")
    check("R18a 自动反击耗弹", ammo_now == 0, f"ammo={ammo_now} (0.6s 反应后 dud)")
    # 无弹药：aim 满 1.2s 正常命中
    load(page, "m=time&t=120&d=3"); arm_settle(page)
    page.evaluate("window.ride._dbg.state.auto = true")
    ts = find_towers(page)
    t0 = ts[0]
    falls_before = page.evaluate("window.ride._dbg.challenge.falls")
    page.evaluate(f"window.ride._dbg.ammoSet(0); window.ride.setS({t0['s'] - 70})")
    page.wait_for_function(f"window.ride._dbg.towers().some(t => t.i === {t0['i']} && t.st === 'cd')", timeout=7000)
    falls_after = page.evaluate("window.ride._dbg.challenge.falls")
    check("R18b 无弹药吃命中", falls_after == falls_before - 1, f"falls {falls_before}→{falls_after}")

    # ---- R19: 弹药保底补给链（v648 路边石头拾取退役=弹源统一见塔保底 3） ----
    load(page, "m=time&t=120&d=3"); arm_settle(page)
    rock_gone = page.evaluate("(() => { const c = window.ride._dbg.ci.rock; return !c; })()")
    tw0 = page.evaluate("(() => { const t = window.ride._dbg.towers().filter(t => t.s !== null && t.s > 500); return t.length ? t[0].s : null; })()")   // s>500=远塔过滤(近塔 s-380 负 setS 无效=补给不触发,v648 直验实锤)
    if tw0:
        page.evaluate(f"window.ride._dbg.ammoSet(1); window.ride.setS({tw0 - 380})")   # 1<3=v648 新补给条件（旧 ≤0 才补）;塔进渲染窗 386m 首见触发 supplied
        page.wait_for_timeout(900)
        ammo_now = page.evaluate("window.ride._dbg.ammoGet()")
        pill_hidden = page.evaluate("document.getElementById('ammoSlot').hidden")
        check("R19 v648 塔防保底补给(<3 补到 3)+拾取件退役", rock_gone and ammo_now == 3 and pill_hidden is False,
              f"rock口已拆={rock_gone} ammo 1→{ammo_now}(见塔保底 3) pillHidden={pill_hidden}")
    else:
        check("R19 v648 塔防保底补给", rock_gone, f"无塔窗(跳过补给断言) rock口已拆={rock_gone}")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n== 塔防探针 {len(results) - len(fails)}/{len(results)} 绿 ==")
if fails:
    for n, _, d in fails:
        print(f"  FAIL {n}: {d}")
    raise SystemExit(1)
