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
 3g. 缺口绊落：直落缺口心 → 扣 5+减速一半+弹回落地（轻惩罚档）
 3h. 跳跃飞越：缺口前 14m 起跳 → total 不变+speed 不减+正常落地
 3i. 减速带真航向冲击：直落带心 → latVel 走线偏移>1.2+yaw 视觉抖动>0.05+减速档 22→13.2~18.7+扣 2 分（v356 计分三件套；十三轮冲量收敛断言下界 1.2）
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

    # 瞬移判定收集 helper（v368 两段式）：起点=目标−0.5（COIN_DS=1.8 窗内深处）。
    # 段 1（speed=0 空 1 帧）：消化 teleport 后的首次 rebuild——resync 只重置 prevS 不重置 anchor，
    # coinTick 顶部 |s−anchor|>9 会以「帧末位置」重跑 rebuild 并把 prevS 重置为帧末（rebuild 尾部 prevS=s），
    # 高速大步进帧=帧末已跨过币 → 窗排除币（90m/s 恒 FAIL 的根因，游戏侧打点实锤）。
    # 起点=目标−2：窗 [−3.8, −0.2] 不含目标（差 0.2）/前一枚（±9）=判定空转，仅 anchor 归位（v2 起点 −0.5 时空帧把币以 speed=0 档 1 收走：3d 极速 +6/3b lastVal=10 实锤）。
    # 段 2（speed 瞬设锚定计值档+targetSpeed=0）：起点=目标+0.5（币后方）——窗 lo=min(prevS,s)−1.8=币−1.3 恒罩币（与推进大小彻底无关）；
    # anchor(币−2) 距段 2 帧 2.5m：帧内推进 <6.5m（90m/s×72ms 慢帧容限）不触发二次 rebuild；零顺收：前一枚 −9 距 lo 7.7m、后一枚 +9 距 hi≥2.2m（推<6.5m）
    # 基线：pre 必须读在 evaluate 外（收集发生在 evaluate 内，internal 读=收后值 → Δ 恒 0）
    def freeze():
        page.evaluate(f"(() => {{ const st = window.ride._dbg.state; st.speed = 0; st.targetSpeed = 0; window.ride.pause(true); }})()")
    def snap(s_target, off, speed):
        pre = page.evaluate(f"{d}.coins()")
        page.evaluate(f"""(async () => {{
          const st = window.ride._dbg.state;
          st.auto = false; st.paused = false; st.latVel = 0; st.lat = {off};
          st.targetSpeed = 0; st.speed = 0;
          window.ride.setS({s_target} - 60);   // 跳板：远跳强制 rebuild 归位 anchor（防 auto 残留 camS 倒挂）
          await new Promise(r => requestAnimationFrame(r));
          window.ride.setS({s_target} - 2);   // 段 1：窗外起点（必 rebuild+判定空转，窗 [−3.8,−0.2]）
          await new Promise(r => requestAnimationFrame(r));
          window.ride.setS({s_target} + 0.5);   // 段 2：币后方 0.5m（窗 lo=币−1.3 恒罩币）
          window.ride.coins().resync();   // anchor=prevS=币+0.5（v368 resync 一并归位 anchor）
          st.speed = {speed};
          await new Promise(r => requestAnimationFrame(r));   // 段 2 判定帧（prevS 桥接罩币）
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
    freeze()
    np3 = page.evaluate(f"{d}.coins().nextPlain")
    page.evaluate(f"{d}.coins().comboReset()")   # v385：默认手动改变加载期巡航轨迹=前序连击点位漂移，此收币恰好踩 5 触发里程碑污染 lastVal（136 行 3c v367 同款雷）；币值对账独立于连击态
    b3, c3 = snap(np3["s"], np3["off"], 34)   # v368 起点=币位（窗内 −0.5 由 snap 内部定，调用点不再带偏移——旧 −2.9 与内部 −0.5 叠加=币在窗外 1.6m，低速帧够不着）
    ds3, dt3 = c3["session"] - b3["session"], c3["total"] - b3["total"]
    dom3 = page.evaluate("document.getElementById('coinN').textContent")
    pop3 = page.evaluate("document.getElementById('coinHud').classList.contains('pop')")
    ok3 = ds3 == 1 and dt3 == 2 and c3["lastVal"] == 2 and dom3 == str(c3["total"]) and pop3
    check("3 普通币 +2 精确", ok3,
          f"session {b3['session']}→{c3['session']} total {b3['total']}→{c3['total']} lastVal={c3['lastVal']} dom={dom3} pop={pop3}")

    # ---- 3b: 超级币判定收集（34m/s → 10×spd2=+20；sup 串中央非边 → 无 edge 乘子）----
    ss0 = page.evaluate(f"{d}.coins().supS")
    st0 = page.evaluate(f"{d}.coins().supT")
    freeze()
    nsup = page.evaluate(f"{d}.coins().nextSup")
    page.evaluate(f"{d}.coins().comboReset()")   # 同场景 3：sup 币对账独立于连击态
    b3b, c3b = snap(nsup["s"], nsup["off"], 34)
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

    # ---- 3d: 速度档计值两极（10m/s→spd1=+1；90m/s→spd5=+5；档界 75）----
    page.evaluate(f"{d}.coins().comboReset()")   # v368：连击归零（v367 里程碑每 5 连 bonus 污染精确对账：3c 残留 comboN=3 时顺收 2 枚恰触发 +5=lastVal 被 bonus 覆盖）
    npSlo = page.evaluate(f"{d}.coins().nextPlain")
    bSlo, cSlo = snap(npSlo["s"], npSlo["off"], 10)
    page.evaluate(f"{d}.coins().comboReset()")
    npFst = page.evaluate(f"{d}.coins().nextPlain")
    bFst, cFst = snap(npFst["s"], npFst["off"], 90)   # 90 非 112：慢帧防御（>76ms 帧让 112 单帧位移>8.5m=COIN_STEP 触发窗重建 prevS 重置跨过币；90 容忍到 94ms，档界 75 不变=仍 spd5）
    okSlo = cSlo["session"] - bSlo["session"] == 1 and cSlo["total"] - bSlo["total"] == 1 and cSlo["lastVal"] == 1
    okFst = cFst["session"] - bFst["session"] == 1 and cFst["total"] - bFst["total"] == 5 and cFst["lastVal"] == 5
    check("3d 速度档计值两极", okSlo and okFst,
          f"慢速10: {bSlo['total']}→{cSlo['total']} lastVal={cSlo['lastVal']}；极速90: {bFst['total']}→{cFst['total']} lastVal={cFst['lastVal']}")

    # ---- 3-combo: 连击串级结算（v369：漏串断连/串内续连/空档不断连；v371 补 d 串内半漏断连；v376 门限=收满整串，b/c 期望值 4→8）----
    # 布点动态找：三连串区（k/k+1/k+2 皆有串）测断连与续连；「有串-空档-有串」测空档不断连
    def find_cells(pat, tries=40):
        # pat=[True,True,True] 或 [True,False,True]；hasStr 查布点 + nextPlain 验首串确有未收 plain
        # （首版只查 hasStr 会撞上早前测试已收空的串：win 过滤后取不够枚数 assert 炸）
        k = int(page.evaluate(f"{d}.coins().nextPlain")["s"] // 63)   # COIN_STEP×COIN_STRN=63m/cell
        for _ in range(tries):
            if all(page.evaluate(f"{d}.coins().hasStr({k} + {i})") == want for i, want in enumerate(pat)):
                page.evaluate(f"window.ride.setS({k} * 63 + 5)")
                nx = page.evaluate(f"{d}.coins().nextPlain")
                if nx is not None and int(nx["s"] // 63) == k:
                    return k
            k += 1
        return None
    # cell_coins：setS(串内 +5 空转位——窗 [+3.2,+6.8] 不罩首枚(+9)/尾枚(−9)) → rAF 消化 rebuild → win 按 cell 取未收前 n 枚
    # （v369 首版用 nextPlain 取币被「前一 cell 有串」坑：setS(k*63−10) 时 nextPlain 返回 k−1 串的币=收错串、断言侥幸/误报混合）
    def cell_coins(k, n):
        # paused 时 coinTick 整个跳过（rebuild 不跑）→ win=旧 slots——必须先 unpause+speed=0 再等帧（空转位窗 [+3.2,+6.8] 不罩首枚(+9)/尾枚(−9)）
        return page.evaluate(f"""(async () => {{
          const st = window.ride._dbg.state;
          st.paused = false; st.speed = 0; st.targetSpeed = 0; st.latVel = 0;
          window.ride.setS({k} * 63 + 5);
          await new Promise(r => requestAnimationFrame(r));
          return window.ride.coins().win.filter(c => Math.floor(c.s / 63) === {k}).slice(0, {n});
        }})()""")
    # a. 漏串断连：串 k 收 2 枚 → 跳过串 k+1（收 0 枚）→ 串 k+2 收 1 枚 → 结算 k+1 got=0<3 → 断 → comboN=1
    kA = find_cells([True, True, True])
    assert kA is not None, "40 cell 内无三连串区（布点 hash 异常？）"
    page.evaluate(f"{d}.coins().comboReset()")
    csA = cell_coins(kA, 2)
    assert len(csA) == 2, f"串 k 无 2 枚可收（win 异常？）"
    snap(csA[0]["s"], csA[0]["off"], 34)
    snap(csA[1]["s"], csA[1]["off"], 34)
    page.evaluate(f"window.ride.setS({kA + 2} * 63)")   # 瞬移跳过串 k+1（setS 瞬移=rebuild 尾 prevS=s 防顺收）
    csA3 = cell_coins(kA + 2, 1)
    assert len(csA3) == 1, "串 k+2 无可收币"
    _, cA3 = snap(csA3[0]["s"], csA3[0]["off"], 34)   # 串 k+2 收 1 枚：先结算 k+1 got=0<3 → 断
    okA = cA3["comboN"] == 1
    check("3-combo a 漏串断连", okA,
          f"三连串区 k={kA}：串 k 收 2 枚跳串 k+1 收 1 枚 → comboN 应=1（断后+1）实={cA3['comboN']}")
    # b. 串内续连（v376 门限=收满整串）：a 在串 k+2 已收 1(got=1) → 补收 6 枚凑满 7 → 串 k+3 收 1 枚 → 结算 k+2 got=7≥7 → 续 → comboN=8
    csB = cell_coins(kA + 2, 6)
    assert len(csB) == 6, "串 k+2 剩余不足 6 枚"
    for cb in csB:
        snap(cb["s"], cb["off"], 34)
    csB3 = cell_coins(kA + 3, 1)   # 三连区已验 hasStr(k+3)
    assert len(csB3) == 1, "串 k+3 无可收币"
    _, cB3 = snap(csB3[0]["s"], csB3[0]["off"], 34)
    okB = cB3["comboN"] == 8
    check("3-combo b 串内续连", okB,
          f"串 k+2 收满整串 7 枚后串 k+3 收 1 枚 → comboN 应=8 实={cB3['comboN']}")
    # c. 空档不断连（v376 前置收满整串）：串 kM 收满 7 枚 → 跳过空档 kM+1（无串不结算）→ 串 kM+2 收 1 枚 → comboN=8
    kC = find_cells([True, False, True])
    assert kC is not None, "40 cell 内无「有串-空档-有串」区（布点 hash 异常？）"
    page.evaluate(f"{d}.coins().comboReset()")
    csC = cell_coins(kC, 7)
    assert len(csC) == 7, "串 kM 不足 7 枚可收"
    for cb in csC:
        snap(cb["s"], cb["off"], 34)
    page.evaluate(f"window.ride.setS({kC + 2} * 63)")
    csC2 = cell_coins(kC + 2, 1)
    assert len(csC2) == 1, "串 kM+2 无可收币"
    _, cC2 = snap(csC2[0]["s"], csC2[0]["off"], 34)   # 串 kM+2 收 1 枚：kM got=7≥7 续 + kM+1 无串 skip
    okC = cC2["comboN"] == 8
    check("3-combo c 空档不断连", okC,
          f"空档区 k={kC}：串 kM 收满 7 枚跨空档收 1 枚 → comboN 应=8 实={cC2['comboN']}")
    # d. 串内半漏断连（v371 用户场景直复现）：串 kD 只收 2 枚（骑线偏一侧=蛇形串擦尾端、其余漏）→ 串 kD+1 收 1 枚 → 结算 kD 自身 got=2<3 → 断 → comboN=1（旧版下界豁免收过币的串 → comboN=3 虚标）
    kD = find_cells([True, True])
    assert kD is not None, "40 cell 内无两连串区（布点 hash 异常？）"
    page.evaluate(f"{d}.coins().comboReset()")
    csD = cell_coins(kD, 2)
    assert len(csD) == 2, "串 kD 无 2 枚可收"
    snap(csD[0]["s"], csD[0]["off"], 34)
    snap(csD[1]["s"], csD[1]["off"], 34)
    csD3 = cell_coins(kD + 1, 1)
    assert len(csD3) == 1, "串 kD+1 无可收币"
    _, cD3 = snap(csD3[0]["s"], csD3[0]["off"], 34)   # 串 kD+1 收 1 枚：先结算 kD 自身 got=2<3 → 断
    okD = cD3["comboN"] == 1
    check("3-combo d 串内半漏断连", okD,
          f"两连串区 k={kD}：串 kD 只收 2 枚（半漏）跨串收 1 枚 → comboN 应=1（旧版豁免=3 虚标）实={cD3['comboN']}")

    # ---- 3e: 路缘倍率（edge 币 @22m/s → 1×2(spd)×2(edge)=+4；22 非 20=档内安全值，targetSpeed=0 帧内减速不跨档）----
    freeze()
    nedge = page.evaluate(f"{d}.coins().nextEdge")
    page.evaluate(f"{d}.coins().comboReset()")   # 同场景 3：edge 币对账独立于连击态
    b3e, c3e = snap(nedge["s"], nedge["off"], 26)
    ds3e, dt3e = c3e["session"] - b3e["session"], c3e["total"] - b3e["total"]
    ok3e = ds3e == 1 and dt3e == 4 and c3e["lastVal"] == 4
    check("3e 路缘 ×2 +4 精确", ok3e,
          f"edge币 s={nedge['s']:.0f} off={nedge['off']:.1f} session {b3e['session']}→{c3e['session']} total {b3e['total']}→{c3e['total']} lastVal={c3e['lastVal']}")

    # ---- 3f: 炸弹（选附近无币弹点 → 瞬移命中：Δtotal==−10、shake 置位→复位、session 不变）----
    page.evaluate("(() => { const st = window.ride._dbg.state; st.speed = 0; st.targetSpeed = 0; window.ride.pause(false); })()")   # 衰减依赖帧循环：paused 时 bombShakeT/airT 不走（3f 尾 unpause 注释实锤）——speed=0 空骑零顺收
    page.wait_for_function("!window.ride.coins().air && !window.ride.coins().shake", timeout=5000)   # 3-combo 的 snap 骑行帧可能撞上布点炸弹→演出/震屏残留污染 3f 的爆前 shake 基线（撞炸完整流程 1.65s）
    bombPt = None
    for _ in range(16):  # 最多换 6 个窗找「5m 内无币」的弹点（币串密度 ~62%，命中率高）
        r = page.evaluate(f"{d}.coins()")
        b = r["nextBomb"]
        if b is None:
            break
        near = [c for c in page.evaluate(f"{d}.coins().coinsNear({b['s'] - 6}, {b['s'] + 6})") if abs(c["off"] - b["off"]) < 1.4]   # 纯函数枚举+lat<1.4（爆前滑移贴地=COIN_DL 域；win=slots 快照受 resync 陈旧陷阱不可用）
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

    # ---- 3j: 跳跃越炸弹（十三轮补丁：jumpY≥0.55 空中安全=贴地才炸；用户真机「跳了还是被炸」实锤视觉欺骗）----
    bombPt2 = None
    for _ in range(6):
        r = page.evaluate(f"(() => {{ const t = {d}.traps(), c = {d}.coins(); return {{ b: c.nextBomb, w: c.win, g: t.nextGap }}; }})()")
        b = r["b"]
        if b is None:
            break
        near = [c for c in page.evaluate(f"{d}.coins().coinsNear({b['s'] - 12}, {b['s'] + 5})") if abs(c["off"] - b["off"]) < 2.8]   # 纯函数枚举=骑行判定域 [−10.8, +4.4]+lat<2.8（跳跃腾空磁吸=COIN_DL_AIR 域）；win=slots 快照受 resync 陈旧陷阱不可用
        if not near and not (r["g"] and abs(r["g"]["s"] - b["s"]) < 10):   # 弹点判定域无币+±10m 无缺口（缺口绊落会污染跳跃态）
            bombPt2 = b
            break
        page.evaluate(f"window.ride.setS({b['s'] + 37})")  # 换窗跳过这枚
        page.wait_for_timeout(300)
    if bombPt2 is None:
        check("3j 跳跃越炸弹不炸", False, "6 窗内无干净弹点")
    else:
        b3j = page.evaluate(f"""(async () => {{
          const st = window.ride._dbg.state;
          const before = {{ total: window.ride.coins().total, session: window.ride.coins().session }};
          st.auto = false; st.paused = false; st.latVel = 0; st.lat = {bombPt2['off']};
          st.jumpAir = false; st.jumpY = 0; st.jumpVy = 0;   // 清 refresh 残留
          st.targetSpeed = 34; st.speed = 34;
          window.ride.setS({bombPt2['s'] - 9});
          await new Promise(r => requestAnimationFrame(r));   // 帧 A：自愈 anchor
          window.ride.traps().jump();            // 起跳：安全窗 0.5s×34m/s=17m ≫ 4.4m 判定窗，弹心距 9m=峰值区通过
          let minJy = 99, lastT = before.total;
          const trace = [];   // 逐帧收币 trace（total 变化点→定位顺收/误收的币位置，FAIL 诊断口）
          for (let k = 0; k < 1200; k++) {{
            await new Promise(r => requestAnimationFrame(r));
            const cs = st.camS, t = window.ride.coins().total;
            if (t !== lastT) {{ trace.push({{ cs: Math.round(cs * 10) / 10, t, jy: Math.round(st.jumpY * 100) / 100 }}); lastT = t; }}
            if (Math.abs(cs - {bombPt2['s']}) < 3) minJy = Math.min(minJy, st.jumpY);   // 判定窗内最低高度
            if (cs > {bombPt2['s']} + 2.6) break;   // 穿过判定窗后缘
          }}
          st.speed = 0; st.targetSpeed = 0;   // 钳停零顺收
          return {{ before, minJy, air: window.ride.coins().air, total: window.ride.coins().total, session: window.ride.coins().session, trace }};
        }})()""")
        page.evaluate(f"{d}.pause(true)")
        a3j = page.evaluate(f"(() => {{ const c = {d}.coins(); return {{ total: c.total, air: c.air, shake: c.shake }}; }})()")
        dt3j = a3j["total"] - b3j["before"]["total"]
        ok3j = (b3j["minJy"] > 0.55 and b3j["air"] is False and dt3j == 0 and a3j["air"] is False and a3j["shake"] is False
                and b3j["session"] == b3j["before"]["session"])
        check("3j 跳跃越炸弹不炸", ok3j,
              f"弹点 s={bombPt2['s']:.0f} 判定窗最低 jumpY={b3j['minJy']:.2f}(>0.55 空中) 过窗 air={b3j['air']} Δtotal={dt3j}（不炸不扣分）落地 air={a3j['air']} shake={a3j['shake']} trace={b3j.get('trace')}")

    # ---- 3g/3h/3i: 陷阱三断言（缺口绊落轻惩罚 / 跳跃飞越 / 坑洼方向冲击；弹点前置无币过滤同 3f）----
    def refresh_at(s_abs):
        # 钳停→解除暂停→setS→2 帧（自愈刷新 win）→再暂停（移动零骑行顺收）
        page.evaluate(f"""(async () => {{
          const st = window.ride._dbg.state;
          st.speed = 0; st.targetSpeed = 0;
          window.ride.pause(false);
          let sp = {s_abs};
          for (let k = 0; k < 5; k++) {{   // 落点避陷阱：静止撞缺口/坑洼会意外绊落污染 jumpAir
            const t = window.ride.traps();
            const bad = (t.nextGap && Math.abs(t.nextGap.s - sp) < 3)
                     || (t.nextBump && Math.hypot(t.nextBump.s - sp, t.nextBump.off - st.lat) < 1.2);
            if (!bad) break;
            sp += 13;
          }}
          window.ride.setS(sp);
          await new Promise(r => requestAnimationFrame(r));
          await new Promise(r => requestAnimationFrame(r));
          st.speed = 0; st.targetSpeed = 0;
          window.ride.pause(true);
        }})()""")
        page.wait_for_timeout(120)
    def clean_gap():
        for _ in range(16):
            r = page.evaluate(f"(() => {{ const t = {d}.traps(), c = {d}.coins(); return {{ g: t.nextGap, w: c.win }}; }})()")
            if r["g"] is None:
                refresh_at(page.evaluate("window.ride._dbg.state.camS") + 300)
                continue
            refresh_at(r["g"]["s"] - 60)   # 落位推进 nextGap（v369 起 win 弃用：slots 快照受 resync 陈旧陷阱）
            r = page.evaluate(f"(() => {{ const t = {d}.traps(); return {{ g: t.nextGap }}; }})()")
            if not [c for c in page.evaluate(f"{d}.coins().coinsNear({r['g']['s'] - 62}, {r['g']['s'] + 3.2})") if abs(c["off"]) < 2.8]:   # 真实判定接触域并集：帧A窗 [−61.8,−58.2]+起步窗 [−4.3,+3.0]（34m/s 两帧 3.7m 推进）+绊落滞空窗 [−1.9,+1.7]；lat<2.8（骑段贴地 1.4 ⊂ 滞空腾空磁吸 2.8=取宽）
                return r["g"]
            refresh_at(r["g"]["s"] + 53)
        return None
    def clean_bump():
        for _ in range(14):
            r = page.evaluate(f"(() => {{ const t = {d}.traps(), c = {d}.coins(); return {{ b: t.nextBump, w: c.win }}; }})()")
            if r["b"] is None:
                refresh_at(page.evaluate("window.ride._dbg.state.camS") + 300)
                continue
            refresh_at(r["b"]["s"] - 60)   # 落位推进 nextBump（v369 起 win 弃用同 clean_gap）
            r = page.evaluate(f"(() => {{ const t = {d}.traps(); return {{ b: t.nextBump }}; }})()")
            if not [c for c in page.evaluate(f"{d}.coins().coinsNear({r['b']['s'] - 62}, {r['b']['s'] + 2})") if abs(c["off"] - r["b"]["off"]) < 1.4]:   # 真实判定接触域并集：帧A窗 [−61.8,−58.2]+入坑窗 [−2.75,+1.1]；lat<1.4（3i 贴地骑 COIN_DL 域）
                return r["b"]
            refresh_at(r["b"]["s"] + (58 if _ % 2 else 29))   # 双格跳扩扫描范围（坑洼格 29m 密，6 次单格难找空窗）
        return None

    gpt = clean_gap()
    if gpt is None:
        check("3g 缺口绊落轻惩罚", False, "6 窗内无 ±12m 无币缺口")
    else:
        b3g = page.evaluate(f"""(async () => {{
          const st = window.ride._dbg.state;
          st.jumpAir = false; st.jumpY = 0; st.jumpVy = 0;   // 清 refresh_at 可能残留的弹回态
          window.ride.pause(false);
          const before = {{ total: window.ride.coins().total }};
          st.auto = false; st.paused = false; st.latVel = 0; st.lat = 0;
          st.targetSpeed = 34; st.speed = 34;
          window.ride.setS({gpt['s']} - 60);
          await new Promise(r => requestAnimationFrame(r));   // 帧 A：自愈（|−60|>53）anchor=起点 slots 重建
          window.ride.setS({gpt['s']} - 2.5);   // 落带前（帧骑 ≤1.7m<带宽 2.6=必有帧命中带内绊落）
          await new Promise(r => requestAnimationFrame(r));
          await new Promise(r => requestAnimationFrame(r));   // 两帧：穿带判定
          const tdbg = window.ride.traps();
          const hit = {{ air: window.ride.coins().jumpAir, speed: st.speed, total: window.ride.coins().total, jy: st.jumpY, gaps: (tdbg.gaps || []).slice(0, 5),
                        gapAnchor: tdbg.gapAnchor, gapGot: tdbg.gapGot, fallT: tdbg.fallT, camS: st.camS, paused: st.paused, gapW: tdbg.gapW }};
          st.speed = 0; st.targetSpeed = 0;   // 绊落帧钳停（弹回物理不依赖车速照常落地=零顺收）
          return {{ before, hit }};
        }})()""")
        page.wait_for_timeout(600)   # 弹回滞空 ~0.43s 走完=落地
        page.evaluate(f"{d}.pause(true)")
        a3g = page.evaluate(f"(() => {{ const t = {d}.traps(); return {{ air: t.jumpAir, jy: t.jumpY, total: {d}.coins().total }}; }})()")
        dt3g = a3g["total"] - b3g["before"]["total"]
        ok3g = (dt3g == -5 and b3g["hit"]["air"] is True and 14 <= b3g["hit"]["speed"] <= 21
                and a3g["air"] is False and a3g["jy"] == 0)
        check("3g 缺口绊落轻惩罚", ok3g,
              f"缺口 s={gpt['s']:.0f} total {b3g['before']['total']}→{a3g['total']}（Δ={dt3g}）绊落帧 air={b3g['hit']['air']} speed={b3g['hit']['speed']:.1f}jy={b3g['hit'].get('jy')} anchor={b3g['hit'].get('gapAnchor')} got={b3g['hit'].get('gapGot')} fallT={b3g['hit'].get('fallT')} camS={b3g['hit'].get('camS')} 落地 air={a3g['air']} jy={a3g['jy']}")

    gpt2 = clean_gap()
    if gpt2 is None:
        check("3h 跳跃飞越缺口", False, "无干净缺口")
    else:
        b3h = page.evaluate(f"""(async () => {{
          const st = window.ride._dbg.state;
          st.jumpAir = false; st.jumpY = 0; st.jumpVy = 0;   // 清 refresh_at 可能残留的弹回态
          window.ride.pause(false);
          const before = {{ total: window.ride.coins().total }};
          st.auto = false; st.paused = false; st.latVel = 0; st.lat = 0;
          st.targetSpeed = 34; st.speed = 34;   // 恢复巡航（起跳前必须有速度前提）
          window.ride.setS({gpt2['s']} - 74);
          await new Promise(r => requestAnimationFrame(r));   // 帧 A：自愈 anchor=起点
          st.speed = 0; st.targetSpeed = 0;   // 钳停：帧 B 窄带化
          st.targetSpeed = 34; st.speed = 34;   // 帧 B 恢复巡航（起跳骑行前提）
          window.ride.setS({gpt2['s'] - 14});   // 缺口前 14m
          await new Promise(r => requestAnimationFrame(r));   // 帧 B：自愈 anchor=起点带
          window.ride.traps().jump();            // 滞空 0.68s：到缺口 ≈0.41s 时 jumpY≈1.2m>0.55=安全空中
          await new Promise(r => requestAnimationFrame(r));
          let snap = null; const rows = [];
          for (let k = 0; k < 2000; k++) {{   // 进带即抓（帧率无关）；2000 帧硬上限防死循环
            await new Promise(r => requestAnimationFrame(r));
            const cs = st.camS;
            if (Math.abs(cs - {gpt2['s']}) < 20) rows.push({{ k, cs: +cs.toFixed(1), jy: +st.jumpY.toFixed(2), sp: +st.speed.toFixed(0), tot: window.ride.coins().total }});
            if (cs > {gpt2['s'] + gpt2['gw'] / 2 + 0.6:.2f}) {{ snap = {{ jy: st.jumpY, speed: st.speed, total: window.ride.coins().total }}; break; }}   // 穿过洞后缘才抓（十三轮洞深随机 gw：钳停点洞外落地=完整飞越）
          }}
          st.speed = 0; st.targetSpeed = 0;   // 快照后钳停=零顺收
          return {{ before, air0: window.ride.coins().jumpAir, snap, rows }};
        }})()""")
        page.wait_for_timeout(900)   # 0.68s 滞空走完=落地
        page.evaluate(f"{d}.pause(true)")
        a3h = page.evaluate(f"(() => {{ const t = {d}.traps(); const c = {d}.coins(); return {{ air: t.jumpAir, jy: t.jumpY, total: c.total, lastVal: c.lastVal, session: c.session }}; }})()")
        sn = b3h["snap"]
        for _r in b3h["rows"]:
            if _r["tot"] != b3h["before"]["total"]:
                sn_first = _r
                break
        else:
            sn_first = None
        print(f"    [3h 顺收诊断] before={b3h['before']['total']} 首变帧={sn_first}")
        ok3h = (b3h["air0"] is True and sn is not None and sn["jy"] > 0.55 and sn["speed"] > 30
                and sn["total"] == b3h["before"]["total"] and a3h["air"] is False and a3h["jy"] == 0)
        check("3h 跳跃飞越缺口", ok3h,
              f"缺口 s={gpt2['s']:.0f} 前 14m 起跳 air0={b3h['air0']} 过带快照 jy={sn['jy'] if sn else None:.2f}(>0.55 空中) speed={sn['speed'] if sn else None:.0f}(未绊落减速) total 不变={sn['total'] == b3h['before']['total'] if sn else None} 落地 air={a3h['air']} jy={a3h['jy']} Δtotal={sn['total'] - b3h['before']['total']} lastVal={a3h.get('lastVal')} session→{a3h.get('session')} rows尾={b3h['rows'][-3:]}")

    bpt = clean_bump()
    if bpt is None:
        check("3i 减速带真航向冲击（走线+减速+扣2）", False, "无 ±5m 无币坑洼")
    else:
        b3i = page.evaluate(f"""(async () => {{
          const st = window.ride._dbg.state;
          window.ride.pause(false);
          const before = {{ total: window.ride.coins().total, yaw: st.yaw, speed: st.speed }};
          st.jumpAir = false; st.jumpY = 0; st.jumpVy = 0;   // 清 refresh_at 可能残留的弹回态
          st.auto = false; st.paused = false; st.latVel = 0; st.lat = {bpt['off']};
          st.targetSpeed = 22; st.speed = 22;
          window.ride.setS({bpt['s']} - 60);
          await new Promise(r => requestAnimationFrame(r));   // 帧 A：自愈 anchor=起点
          st.speed = 0; st.targetSpeed = 0;   // 钳停：帧 B 瞬移带退化窄带（coinRebuild 重置 prevS）
          st.targetSpeed = 22; st.speed = 22;   // 恢复巡航（骑行入坑）
          window.ride.setS({bpt['s']} - 1.2);
          await new Promise(r => requestAnimationFrame(r));
          await new Promise(r => requestAnimationFrame(r));   // 两帧：入坑判定
          const hitSpd = st.speed;   // 钳停前抓撞击后车速（减速档 22×[0.6,0.85]=13.2~18.7）
          const hitLatVel = st.latVel;   // 钳停前抓横向速度（十三轮真航向冲击：latVel 冲量收敛 1.8/2.6/3.4，档位未知断 |v|>1.2）
          st.speed = 0; st.targetSpeed = 0; st.latVel = 0;   // 帧后钳停（pause 往返间隙零顺收）
          return {{ before, hit: window.ride.traps(), total: window.ride.coins().total, hitSpd, hitLatVel }};
        }})()""")
        page.evaluate(f"{d}.pause(true)")
        dyaw = abs(b3i["hit"]["yaw"] - b3i["before"]["yaw"])
        sp3i = b3i["hitSpd"]
        lv3i = abs(b3i["hitLatVel"])
        dt3i = b3i["before"]["total"] - b3i["total"]
        ok3i = dyaw > 0.05 and lv3i > 1.2 and dt3i == 2 and 12 <= sp3i <= 19.5   # 十三轮：yaw 收敛+latVel 下界 1.2（衰减适配）；v356 减速带扣 2 分（浮字 bad2 ⚠ 橙板）
        check("3i 减速带真航向冲击（走线+减速+扣2）", ok3i,
              f"带 s={bpt['s']:.0f} yaw Δ={dyaw:.3f}(>0.05 视觉抖动) latVel |{b3i['hitLatVel']:.1f}|>1.2（走线真偏移）入带 22→{sp3i:.1f}（减速档生效）Δtotal=−{dt3i}（扣2={dt3i == 2}）")

    # ---- 4+5: 已收不复活 + 暂停门（基线读当前：前面 3g/3h/3i 会改 session，不能引用 end3f 时点）----
    s4 = page.evaluate(f"{d}.coins()")["session"]
    page.wait_for_timeout(1000)   # 全程处于 #3i 末尾的 pause(true) 态
    c4 = page.evaluate(f"{d}.coins()")
    check("4/5 暂停冻结+不重复计", c4["session"] == s4 and c4["total"] == page.evaluate(f"{d}.coins()")["total"], f"暂停 1s session {s4}→{c4['session']} 冻结={c4['session'] == s4}")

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
    ok6 = "['modeBtn', 'feelBtn', 'capBtn', 'tipsInfo', 'dbg', 'jumpBtn']" in src
    ok6b = "coinNoteMesh" in src and "ExtrudeGeometry" in src and "absellipse" in src
    ok6c = "bombBoom" in src and "bombBlast" in src and "bombSmoke" in src and "bombTick" in src
    ok6d = "coinSay" in src and "body.shake" in src and "@keyframes bombShake" in src and "coinSayUp" in src
    ok6e = "bombSparkMesh" in src and "bombAirY" in src and "bombLand" in src and "bombFlash" in src and "popLoss" in src
    ok6f = "'jumpBtn'" in src and "e.code === 'Space') { e.preventDefault(); jumpKick();" in src and "gapTrip" in src and "bumpHit" in src and "jumpKick" in src
    ok6g = "bombGlowMesh" in src and "bumpHitMaxT" in src and "BUMP_ANCHORS" in src and "GAP_ANCHORS" in src and "bumpSceneSlots" in src and "0xb0f6" in src and "0xb0f5" in src and "0xb0fa" in src and "0xd0dc" in src and "AdditiveBlending" in src
    ok6h = "−2 分</b> · 减速带" in src and "连中" in src and "coinComboN = 0" in src and "coinSay.gold" in src and "coinSay.bad2" in src and "coinSay.bad" in src and " 连中</b>" in src and "<b>+" in src and "elCoinSay.innerHTML" in src and "coinComboCell" in src and "coinCellGot" in src and "coinOf(kk * COIN_STRN)" in src and "coinComboN % 5 === 0" in src and "coinComboN >= 20 ? 15 : coinComboN" in src and "gaugeModeDrawn" in src and "auto ? '自动' : '手动'" in src and "drawGauge(dispKmh, mNow)" in src and "coinComboCell < 0 ? cell : coinComboCell;" in src and "?vcheck=" in src and "location.reload()" in src and "comboSuffixSp" in src and "state.jumpY <= 0.55 ? COIN_DL_AIR : COIN_DL" in src and "coinCellGot.get(kk) || 0) < COIN_STRN" in src and "coinSettle(cellNow)" in src and "e.code !== 'KeyG'" in src and "'KeyD': 'ArrowRight'" not in src and "KeyD: 'ArrowRight'" in src and "state.auto) toggleDrive()" in src and "sessionStorage.setItem('pov.updated'" in src and "源码已更新" in src and "grabSwitch" in src and "#toast { position: fixed; top: 52%" in src
    _gt = src[src.index("const gapTrip"):]
    _gt = _gt[:_gt.index("\n};")]
    _bb = src[src.index("const bombBoom"):]
    _bb = _bb[:_bb.index("\n};")]
    ok6i = _gt.index("const comboLost") < _gt.index("coinComboN = 0") and _bb.index("const comboLost") < _bb.index("coinComboN = 0")   # v360 修复防复发：comboLost 须在清零前读值（v359 gapTrip 顺序错=恒空串）
    check("6 源断言(capBtn/音符币/炸弹/浮字/震屏/飞行演出/陷阱跳跃/九轮光圈+锚点+缺口锚点化+v356 计分三件套+v360 连击徽章+断连读值顺序)", ok6 and ok6b and ok6c and ok6d and ok6e and ok6f and ok6g and ok6h and ok6i,
          f"capBtn={ok6} 音符币={ok6b} 炸弹模块={ok6c} 浮字+震屏CSS={ok6d} 六轮三件套+飞行={ok6e} 陷阱跳跃={ok6f} 九~十三轮={ok6g} v356计分+四档浮字+v367分数前置5连里程碑={ok6h} 断连读值顺序={ok6i}")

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
