"""pov-ride-world 金币收集探针——2026-11-13 金币五轮（v343，跑法 python3 -I prw_coins_probe.py，需 3120 服务在跑）
 1. 加载零报错 + 探针口可用（off=false / total=localStorage / DOM 同步）
 2. 布点确定性：next/nextSup/nextBomb 两次读取一致（纯函数 of s）
 2b. 超级币稀有度 sanity：阈值 0.12 源断言 + nextSup 可得
 3. 普通币判定收集精确：巡航档 34m/s（spd=2）瞬移窗收 1 枚 → Δsession==1 / Δtotal==2 / lastVal==2
 3b. 超级币判定收集：ΔsupS==1 / lastVal==20（锚定 sup 基数 10×spd2）/ DOM coinS+popBig / pov.coinsSuper
 3c. 币声双音色：BIOMES 全表两类都非零 + 两类场景各真实骑行收集一次零报错
 3d. 速度档计值两极：10m/s=+1、112m/s=+5（瞬移判定法，精确对账）
 3e. 路缘倍率：edge 币 @20m/s → 1×2(spd)×2(edge)=+4 精确
 3f. 炸弹：选附近无币弹点瞬移命中 → Δtotal==−10（钳0防御） / body.shake 置位→0.7s 后复位 / session 不变
 4. 已收不复活：暂停冻结后 session 稳定
 5. 暂停门：paused 下 animate 不推进收集
 6. 源断言：tapHitsUI 含 capBtn / 音符币 Extrude / 炸弹模块 / coinSay 浮字 / body.shake CSS
 7. ?coins=0 关断：off=true / HUD 隐藏 / 零报错
 8. ♾️ 生成段：gen(2, seed) 后布点不炸
 9. 大跳 setS：窗重建无报错、next 恢复可用
瞬移判定法说明：resync 后判定窗=[起点±3.2m]，起点=目标−2.9 → 首帧即收且邻币（9m 间距）不进窗 → 无顺收污染，计值全走真实 coinTick 路径
"""
import json, sys, time
from playwright.sync_api import sync_playwright

TS = int(time.time())
URL = "http://localhost:3120/index.html?s=1&v=%d" % TS
results = []
errors = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride.coins", timeout=60000)
    page.wait_for_timeout(3000)  # 等场景建完+进场序列

    d = "window.ride"

    # 瞬移判定收集 helper（atomic 帧命中）：speed 瞬设锚定计值档+targetSpeed=0 命中即减速；
    # setS+resync 后 await 1 个 rAF（判定窗滑移覆盖目标=帧 1 命中）立即 pause → 零顺收
    # 几何：起点=目标−2.9，帧 1 窗 hi=s1+3.2 覆盖目标、下一枚（+11.9）距 hi≥5.8m，任何帧长（≤112m/s×50ms=5.6m）都安全
    # 基线：pre 必须读在 evaluate 外（收集发生在 evaluate 内的帧 1，internal 读=收后值 → Δ 恒 0）
    def snap(s_target, off, speed):
        pre = page.evaluate(f"{d}.coins()")
        page.evaluate(f"""(async () => {{
          const st = window.ride._dbg.state;
          st.auto = false; st.paused = false; st.latVel = 0; st.lat = {off};
          st.targetSpeed = 0; st.speed = {speed};
          window.ride.setS({s_target});
          window.ride.coins().resync();
          await new Promise(r => requestAnimationFrame(r));
          window.ride.pause(true);
        }})()""")
        page.wait_for_timeout(400)
        return pre, page.evaluate(f"{d}.coins()")

    # ---- 1: 加载零报错 + 探针口 ----
    c0 = page.evaluate(f"{d}.coins()")
    dom0 = page.evaluate("document.getElementById('coinN').textContent")
    ls0 = page.evaluate("(() => { try { return localStorage.getItem('pov.coins') } catch (e) { return null } })()")
    check("1 加载零报错+探针口", c0["off"] is False and dom0 == str(c0["total"]) and ls0 == str(c0["total"]) and "lastVal" in c0,
          f"coins={json.dumps(c0)} dom={dom0} ls={ls0}")
    s0, t0 = c0["session"], c0["total"]

    # ---- 2: 布点确定性（next/nextSup/nextBomb 两读一致）----
    n1 = page.evaluate(f"(() => {{ const r = window.ride.coins(); return {{ n: r.next, sup: r.nextSup, bomb: r.nextBomb }}; }})()")
    n2 = page.evaluate(f"(() => {{ const r = window.ride.coins(); return {{ n: r.next, sup: r.nextSup, bomb: r.nextBomb }}; }})()")
    ok2 = n1 == n2 and n1["n"] is not None and n1["sup"] is not None and n1["bomb"] is not None
    check("2 布点确定性(含炸弹)", ok2, f"next={json.dumps(n1['n'])} sup={json.dumps(n1['sup'])} bomb={json.dumps(n1['bomb'])} 两读一致={n1 == n2}")

    # ---- 2b: 超级币阈值源断言 ----
    supsrc = page.evaluate("fetch(location.pathname).then(r => r.text())")
    thr = "ihash(strId, 0xc02a) < 0.12" in supsrc
    check("2b 超级币阈值 0.12", thr, f"阈值0.12在位={thr}")

    # ---- 3: 普通币判定收集精确（34m/s → spd=2 → 普通非边=+2）----
    np3 = page.evaluate(f"{d}.coins().nextPlain")
    b3, c3 = snap(np3["s"] - 2.9, np3["off"], 34)
    ds3, dt3 = c3["session"] - b3["session"], c3["total"] - b3["total"]
    dom3 = page.evaluate("document.getElementById('coinN').textContent")
    pop3 = page.evaluate("document.getElementById('coinHud').classList.contains('pop')")
    ok3 = ds3 == 1 and dt3 == 2 and c3["lastVal"] == 2 and dom3 == str(c3["total"]) and pop3
    check("3 普通币 +2 精确", ok3,
          f"session {b3['session']}→{c3['session']} total {b3['total']}→{c3['total']} lastVal={c3['lastVal']} dom={dom3} pop={pop3}")

    # ---- 3b: 超级币判定收集（34m/s → 10×spd2=+20；sup 串中央非边 → 无 edge 乘子）----
    ss0 = page.evaluate(f"{d}.coins().supS")
    st0 = page.evaluate(f"{d}.coins().supT")
    nsup = page.evaluate(f"{d}.coins().nextSup")
    b3b, c3b = snap(nsup["s"] - 2.9, nsup["off"], 34)
    domS = page.evaluate("document.getElementById('coinS').textContent")
    popBig = page.evaluate("document.getElementById('coinHud').classList.contains('popBig')")
    lsSup = page.evaluate("(() => { try { return localStorage.getItem('pov.coinsSuper') } catch (e) { return null } })()")
    ok3b = (c3b["supS"] - ss0 == 1 and c3b["supT"] - st0 == 1 and c3b["lastVal"] == 20
            and domS == str(c3b["supT"]) and popBig and lsSup == str(c3b["supT"]))
    check("3b 超级币 +20 精确+徽章", ok3b,
          f"supS {ss0}→{c3b['supS']} supT {st0}→{c3b['supT']} lastVal={c3b['lastVal']}(锚 sup 基数10) dom={domS} popBig={popBig} ls={lsSup}")

    # ---- 3c: 币声双音色（分配两类都非零 + 两类场景各真实骑行收集一次零报错）----
    cov = page.evaluate(f"{d}.coinTones()")
    def ride_collect(s_center):
        page.evaluate(f"""() => {{
          window.ride.setS({s_center});
          const st = window.ride._dbg.state, nx = window.ride.coins().next;
          st.auto = false; st.paused = false; st.latVel = 0; st.lat = nx.off; st.targetSpeed = 34;
          window.ride.setS(Math.max(0, nx.s - 30)); }}""")
        page.wait_for_timeout(2500)
        page.evaluate(f"{d}.pause(true)")
        page.wait_for_timeout(400)
        return page.evaluate(f"{d}.coins()")
    cA = ride_collect(cov["ib"])
    cB = ride_collect(cov["ip"])
    ok3c = cov["nb"] > 0 and cov["np"] > 0 and cA["session"] > c3b["session"] and cB["session"] > cA["session"] and not errors
    check("3c 币声双音色覆盖", ok3c,
          f"blip 段 {cov['nb']} piano 段 {cov['np']}（首段 s={cov['ib']}/{cov['ip']}）；两类各骑收一次 session {c3b['session']}→{cA['session']}→{cB['session']}（频谱/悦耳度留真机）")

    # ---- 3d: 速度档计值两极（10m/s→spd1=+1；112m/s→spd5=+5）----
    npSlo = page.evaluate(f"{d}.coins().nextPlain")
    bSlo, cSlo = snap(npSlo["s"] - 2.9, npSlo["off"], 10)
    npFst = page.evaluate(f"{d}.coins().nextPlain")
    bFst, cFst = snap(npFst["s"] - 2.9, npFst["off"], 112)
    okSlo = cSlo["session"] - bSlo["session"] == 1 and cSlo["total"] - bSlo["total"] == 1 and cSlo["lastVal"] == 1
    okFst = cFst["session"] - bFst["session"] == 1 and cFst["total"] - bFst["total"] == 5 and cFst["lastVal"] == 5
    check("3d 速度档计值两极", okSlo and okFst,
          f"慢速10: {bSlo['total']}→{cSlo['total']} lastVal={cSlo['lastVal']}；极速112: {bFst['total']}→{cFst['total']} lastVal={cFst['lastVal']}")

    # ---- 3e: 路缘倍率（edge 币 @22m/s → 1×2(spd)×2(edge)=+4；22 非 20=档内安全值，targetSpeed=0 帧内减速不跨档）----
    nedge = page.evaluate(f"{d}.coins().nextEdge")
    b3e, c3e = snap(nedge["s"] - 2.9, nedge["off"], 22)
    ds3e, dt3e = c3e["session"] - b3e["session"], c3e["total"] - b3e["total"]
    ok3e = ds3e == 1 and dt3e == 4 and c3e["lastVal"] == 4
    check("3e 路缘 ×2 +4 精确", ok3e,
          f"edge币 s={nedge['s']:.0f} off={nedge['off']:.1f} session {b3e['session']}→{c3e['session']} total {b3e['total']}→{c3e['total']} lastVal={c3e['lastVal']}")

    # ---- 3f: 炸弹（选附近无币弹点 → 瞬移命中：Δtotal==−10、shake 置位→复位、session 不变）----
    bombPt = None
    for _ in range(6):  # 最多换 6 个窗找「5m 内无币」的弹点（币串密度 ~62%，命中率高）
        r = page.evaluate(f"{d}.coins()")
        b, w = r["nextBomb"], r["win"]
        if b is None:
            break
        near = [c for c in w if abs(c["s"] - b["s"]) < 5]
        if not near:
            bombPt = b
            break
        page.evaluate(f"window.ride.setS({b['s'] + 37})")  # 换窗跳过这枚
        page.wait_for_timeout(300)
    if bombPt is None:
        check("3f 炸弹命中扣分+震屏", False, "6 窗内无干净弹点（布点 hash 异常？）")
    else:
        b3f = page.evaluate(f"""(async () => {{
          const st = window.ride._dbg.state;
          const before = {{ total: window.ride.coins().total, session: window.ride.coins().session, shake: window.ride.coins().shake }};   // setS 前同步读=爆前基准（无帧干扰）
          st.auto = false; st.paused = false; st.latVel = 0; st.lat = {bombPt['off']};
          st.targetSpeed = 0; st.speed = 34;
          window.ride.setS({bombPt['s'] - 1});   // 判定窗 ±2.2m：−1m 起步帧 1 即爆（resync 由 bombRebuild 尾部自愈+独立 bombAnchor）
          window.ride.coins().resync();
          await new Promise(r => requestAnimationFrame(r));   // 帧 1：窗滑移覆盖弹点=命中
          st.speed = 0; st.targetSpeed = 0;   // 钳停（飞行演出 1.0s 内车静止=零顺收零二次命中；airT 推进不依赖车速照常落地）
          return {{ before, hit: window.ride.coins() }};
        }})()""")
        page.wait_for_timeout(1400)   # 飞行 1.0s 完成+落地 shake 窗 [1.0, 1.65s]
        page.evaluate(f"{d}.pause(true)")
        mid3f = page.evaluate(f"{d}.coins()")
        page.evaluate(f"{d}.pause(false)")
        page.wait_for_timeout(700)  # unpause 跑完 0.65s 抖动衰减（bombShakeT 归零依赖帧循环）
        page.evaluate(f"{d}.pause(true)")
        end3f = page.evaluate(f"{d}.coins()")
        dt3f = b3f["hit"]["total"] - b3f["before"]["total"]
        ok3f = (b3f["before"]["total"] >= 10 and dt3f == -10 and b3f["hit"]["air"] is True and b3f["before"]["shake"] is False
                and mid3f["shake"] is True and end3f["shake"] is False and mid3f["session"] == b3f["before"]["session"]
                and mid3f["total"] == end3f["total"])
        check("3f 炸弹 −10+飞行落地双震", ok3f,
              f"弹点 s={bombPt['s']:.0f} total {b3f['before']['total']}→{b3f['hit']['total']}（Δ={dt3f}）air={b3f['hit']['air']} shake {b3f['before']['shake']}→{mid3f['shake']}→{end3f['shake']} session 稳定={mid3f['session'] == b3f['before']['session']}")

    # ---- 4+5: 已收不复活 + 暂停门 ----
    s4 = end3f["session"]
    page.wait_for_timeout(1000)
    c4 = page.evaluate(f"{d}.coins()")
    check("4/5 暂停冻结+不重复计", c4["session"] == s4, f"暂停 1s session {s4}→{c4['session']}")

    # ---- 9: 大跳 setS（?s= 链路）----
    page.evaluate(f"{d}.pause(false)")
    page.evaluate(f"window.ride.setS(24500)")
    page.wait_for_timeout(800)
    c9 = page.evaluate(f"{d}.coins()")
    check("9 大跳窗重建", c9["next"] is not None and c9["winN"] > 0 and not errors, f"next={json.dumps(c9['next'])} winN={c9['winN']}")

    # ---- 8: ♾️ 生成段（gen 后布点不炸）----
    page.evaluate(f"window.ride.gen(2, 424242); window.ride.setS(49500)")
    page.wait_for_timeout(800)
    c8 = page.evaluate(f"{d}.coins()")
    check("8 生成段布点", c8["next"] is not None and not errors, f"next={json.dumps(c8['next'])} winN={c8['winN']}")

    # ---- 6: 源断言（capBtn / 音符币 / 炸弹模块 / 浮字 / 震屏 CSS）----
    src = page.evaluate("fetch(location.pathname).then(r => r.text())")
    ok6 = "['modeBtn', 'feelBtn', 'capBtn', 'tipsInfo', 'dbg']" in src
    ok6b = "coinNoteMesh" in src and "ExtrudeGeometry" in src and "absellipse" in src
    ok6c = "bombBoom" in src and "bombBlast" in src and "bombSmoke" in src and "bombTick" in src
    ok6d = "coinSay" in src and "body.shake" in src and "@keyframes bombShake" in src and "coinSayUp" in src
    ok6e = "bombSparkMesh" in src and "bombAirY" in src and "bombLand" in src and "bombFlash" in src and "popLoss" in src
    check("6 源断言(capBtn/音符币/炸弹/浮字/震屏/飞行演出)", ok6 and ok6b and ok6c and ok6d and ok6e,
          f"capBtn={ok6} 音符币={ok6b} 炸弹模块={ok6c} 浮字+震屏CSS={ok6d} 六轮三件套+飞行={ok6e}")

    # ---- 截图（币串纵深 / 超级币近景 / 炸弹黑球近景）----
    page.evaluate(f"""() => {{
      const st = window.ride._dbg.state, nx = window.ride.coins().next;
      st.auto = false; st.paused = false; st.latVel = 0; st.lat = nx.off * 0.9; st.targetSpeed = 34;
      window.ride.setS(Math.max(0, nx.s - 72)); }}""")
    page.wait_for_timeout(1150)  # 72m @34m/s≈2.1s，1.15s 时距串心 ~40m=串在眼前纵深展开
    page.screenshot(path="artifacts/coins-shot.png")
    print("SHOT  artifacts/coins-shot.png")
    page.evaluate(f"""() => {{
      const st = window.ride._dbg.state, ns = window.ride.coins().nextSup;
      st.latVel = 0; st.lat = ns.off; st.targetSpeed = 34;
      window.ride.setS(Math.max(0, ns.s - 25)); }}""")
    page.wait_for_timeout(400)  # 25m 起步 0.4s≈13.6m → 超级币距 ~11m 近景
    page.screenshot(path="artifacts/coins-sup-shot.png")
    print("SHOT  artifacts/coins-sup-shot.png")
    nbomb = page.evaluate(f"{d}.coins().nextBomb")
    page.evaluate(f"""() => {{
      const st = window.ride._dbg.state, nb = {{ s: {nbomb['s']}, off: {nbomb['off']} }};
      st.latVel = 0; st.lat = nb.off; st.targetSpeed = 8; st.speed = 8;
      window.ride.setS(nb.s - 12); }}""")
    page.wait_for_timeout(500)  # 准静止 12m 近景：黑球+红光脉动目验
    page.screenshot(path="artifacts/coins-bomb-shot.png")
    print("SHOT  artifacts/coins-bomb-shot.png")
    page.evaluate(f"{d}.pause(true)")

    # ---- 7: ?coins=0 关断（新页）----
    page2 = browser.new_page(viewport={"width": 1280, "height": 800})
    errs2 = []
    page2.on("pageerror", lambda e: errs2.append(str(e)))
    page2.goto("http://localhost:3120/index.html?s=1&coins=0&v=%d" % TS, wait_until="domcontentloaded", timeout=60000)
    page2.wait_for_function("window.ride && window.ride.coins", timeout=60000)
    page2.wait_for_timeout(1500)
    c7 = page2.evaluate(f"{d}.coins()")
    disp7 = page2.evaluate("getComputedStyle(document.getElementById('coinHud')).display")
    check("7 coins=0 关断", c7["off"] is True and c7["winN"] == 0 and disp7 == "none" and not errs2,
          f"off={c7['off']} winN={c7['winN']} display={disp7} errs2={errs2}")

    browser.close()

check("0 全程零 pageerror", not errors, f"errors={errors}")
fails = [r for r in results if not r[1]]
print(f"\n{len(results) - len(fails)}/{len(results)} PASS" + ("  —— 全绿" if not fails else "  —— 有 FAIL"))
sys.exit(1 if fails else 0)
