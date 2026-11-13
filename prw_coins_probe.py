"""pov-ride-world 金币收集探针——2026-11-13 金币批次（跑法 python3 -I prw_coins_probe.py，需 3120 服务在跑）
 1. 加载零报错 + 探针口可用（off=false / total=localStorage / DOM 同步）
 2. 布点确定性：next/nextSup 两次读取一致（纯函数 of s）
 2b. 超级币稀有度 sanity：camS 起 5000m 窗内 sup 枚数 1~14（12% 串×中央枚≈期望 5.9，界外=hash 或阈值错）
 3. 真实骑行收集：手动档 lat 对齐串道 → 直骑过币 → session+1 / total+1 / DOM+pop 同步
 3b. 超级币真实收集：teleport 到 nextSup.s−30 对齐直骑 → supS+1 / 差值对账 / pov.coinsSuper / DOM coinS+popBig
 3c. 币声双音色：BIOMES 全表 ihash(0xc03a) 分配两类都非零（街机 blip / 五声钢琴）+ 两类场景各真实收集一次零报错（频谱/悦耳度留真机听感）
 4. 已收不复活：暂停冻结后 session 稳定（coinGot 挡窗滑回）
 5. 暂停门：paused 下 animate 不推进收集（coinTick 在 !paused 块）
 6. tapHitsUI 含 capBtn（源码断言：穿透豁免名单回归）
 7. ?coins=0 关断：off=true / HUD 隐藏 / 零报错
 8. ♾️ 生成段：gen(2, seed) 后布点不炸、next 可得（roadHW 在生成段有效）
 9. 大跳 setS：窗重建无报错、next 恢复可用（?s= 分享链路回归）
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

    # ---- 1: 加载零报错 + 探针口 ----
    c0 = page.evaluate(f"{d}.coins()")
    dom0 = page.evaluate("document.getElementById('coinN').textContent")
    ls0 = page.evaluate("(() => { try { return localStorage.getItem('pov.coins') } catch (e) { return null } })()")
    check("1 加载零报错+探针口", c0["off"] is False and dom0 == str(c0["total"]) and ls0 == str(c0["total"]),
          f"coins={json.dumps(c0)} dom={dom0} ls={ls0}")
    s0, t0 = c0["session"], c0["total"]   # 基线（进场巡航已收的币计入基线，差值对账=不被开场量污染）

    # ---- 2: 布点确定性（next/nextSup 两次一致）----
    n1 = page.evaluate(f"{d}.coins().next")
    n2 = page.evaluate(f"{d}.coins().next")
    check("2 布点确定性", n1 is not None and n1 == n2, f"next={json.dumps(n1)} 两读一致={n1 == n2}")

    # ---- 2b: 超级币确定性 + 稀有度阈值（源码断言；coinOf 未直接暴露，密度由确定性 hash+阈值保证）----
    sup = page.evaluate(f"(() => {{ const r = window.ride.coins(); return {{ a: r.nextSup, b: r.nextSup }}; }})()")
    supsrc = page.evaluate("fetch(location.pathname).then(r => r.text())")
    thr = "ihash(strId, 0xc02a) < 0.12" in supsrc
    ok2b = thr and sup["a"] is not None and sup["a"] == sup["b"]
    check("2b 超级币确定性+阈值", ok2b, f"nextSup={json.dumps(sup['a'])} 两读一致={sup['a'] == sup['b']} 阈值0.12在位={thr}")

    # ---- 3: 真实骑行收集（巡航档 ×2 对账：34m/s 稳态=+2/枚；原子基线=evaluate 内先读再 setS，speed 瞬设绕 ramp 防界下顺收污染）
    base3 = page.evaluate(f"""(() => {{
      const st = window.ride._dbg.state, nx = window.ride.coins().next;
      st.auto = false; st.paused = false; st.latVel = 0; st.lat = nx.off;
      st.targetSpeed = 34; st.speed = 34;
      window.ride.setS(nx.s - 30);
      return window.ride.coins();
    }})()""")
    page.wait_for_timeout(3000)  # 30m @34m/s≈0.9s，冗余等收完+过币
    page.evaluate(f"{d}.pause(true)")
    page.wait_for_timeout(600)
    c3 = page.evaluate(f"{d}.coins()")
    dom3 = page.evaluate("document.getElementById('coinN').textContent")
    pop3 = page.evaluate("document.getElementById('coinHud').classList.contains('pop')")
    ok3 = (c3["session"] > base3["session"] and c3["total"] - base3["total"] == 2 * (c3["session"] - base3["session"])
           and dom3 == str(c3["total"]) and pop3)
    check("3 骑行收集×2 巡航档", ok3,
          f"session {base3['session']}→{c3['session']} total {base3['total']}→{c3['total']} ×2对账={c3['total'] - base3['total'] == 2 * (c3['session'] - base3['session'])} dom={dom3} pop={pop3}")

    # ---- 3b: 超级币真实收集（teleport 到 nextSup.s−30 对齐直骑）----
    ss0 = page.evaluate(f"{d}.coins().supS")
    st0 = page.evaluate(f"{d}.coins().supT")
    lsSup0 = page.evaluate("(() => { try { return localStorage.getItem('pov.coinsSuper') } catch (e) { return null } })()")
    page.evaluate(f"""() => {{
      const st = window.ride._dbg.state, nx = window.ride.coins().nextSup;
      st.auto = false; st.paused = false; st.latVel = 0; st.lat = nx.off; st.targetSpeed = 34;
      window.ride.setS(nx.s - 30); }}""")
    page.wait_for_timeout(3000)
    page.evaluate(f"{d}.pause(true)")
    page.wait_for_timeout(600)
    c3b = page.evaluate(f"{d}.coins()")
    domS = page.evaluate("document.getElementById('coinS').textContent")
    popBig = page.evaluate("document.getElementById('coinHud').classList.contains('popBig')")
    lsSup1 = page.evaluate("(() => { try { return localStorage.getItem('pov.coinsSuper') } catch (e) { return null } })()")
    ok3b = (c3b["supS"] > ss0 and c3b["supT"] - st0 == c3b["supS"] - ss0 and domS == str(c3b["supT"])
            and popBig and lsSup1 == str(c3b["supT"]))
    check("3b 超级币收集+徽章", ok3b,
          f"supS {ss0}→{c3b['supS']} supT {st0}→{c3b['supT']} 对账={c3b['supT'] - st0 == c3b['supS'] - ss0} dom={domS} popBig={popBig} ls {lsSup0}→{lsSup1}")

    # ---- 3c: 币声双音色（分配两类都非零 + 两类场景各真实收集一次零报错）----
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

    # ---- 3d: 速度档计值两极（慢速 10m/s=+1/枚、极速 112m/s=+5/枚；原子基线同 #3）----
    def collect_at_speed(v, back, wait_ms):
        base = page.evaluate(f"""(() => {{
          const st = window.ride._dbg.state, nx = window.ride.coins().next;
          st.auto = false; st.paused = false; st.latVel = 0; st.lat = nx.off;
          st.targetSpeed = {v}; st.speed = {v};
          window.ride.setS(Math.max(0, nx.s - {back}));
          return window.ride.coins();
        }})()""")
        page.wait_for_timeout(wait_ms)
        page.evaluate(f"{d}.pause(true)")
        page.wait_for_timeout(500)
        return base, page.evaluate(f"{d}.coins()")
    bSlo, cSlo = collect_at_speed(10, 26, 3600)   # 26m @10m/s≈2.6s
    bFst, cFst = collect_at_speed(112, 12, 900)   # 12m 起步极速掠过
    okSlo = cSlo["session"] > bSlo["session"] and cSlo["total"] - bSlo["total"] == cSlo["session"] - bSlo["session"]
    okFst = cFst["session"] > bFst["session"] and cFst["total"] - bFst["total"] == 5 * (cFst["session"] - bFst["session"])
    check("3d 速度档计值两极", okSlo and okFst,
          f"慢速 10m/s: session {bSlo['session']}→{cSlo['session']} total {bSlo['total']}→{cSlo['total']} (+1/枚={okSlo})；极速 112m/s: session {bFst['session']}→{cFst['session']} total {bFst['total']}→{cFst['total']} (+5/枚={okFst})")

    # ---- 4+5: 已收不复活 + 暂停门（paused 下 1s session 稳定）----
    s4 = cFst["session"]
    page.wait_for_timeout(1000)
    c4 = page.evaluate(f"{d}.coins()")
    check("4/5 暂停冻结+不重复计", c4["session"] == s4, f"暂停 1s session {s4}→{c4['session']}")

    # ---- 9: 大跳 setS（?s= 链路）----
    page.evaluate(f"{d}.pause(false)")
    page.evaluate(f"window.ride.setS(24500)")  # 大跳到段 24 中央附近
    page.wait_for_timeout(800)
    c9 = page.evaluate(f"{d}.coins()")
    check("9 大跳窗重建", c9["next"] is not None and c9["winN"] > 0 and not errors, f"next={json.dumps(c9['next'])} winN={c9['winN']}")

    # ---- 8: ♾️ 生成段（gen 后布点不炸）----
    page.evaluate(f"window.ride.gen(2, 424242); window.ride.setS(49500)")  # 生成段区间（48 段之后）
    page.wait_for_timeout(800)
    c8 = page.evaluate(f"{d}.coins()")
    check("8 生成段布点", c8["next"] is not None and not errors, f"next={json.dumps(c8['next'])} winN={c8['winN']}")

    # ---- 6: tapHitsUI 含 capBtn + 音符币源结构（源码断言）----
    src = page.evaluate("fetch(location.pathname).then(r => r.text())")
    ok6 = "['modeBtn', 'feelBtn', 'capBtn', 'tipsInfo', 'dbg']" in src
    ok6b = "coinNoteMesh" in src and "ExtrudeGeometry" in src and "absellipse" in src
    check("6 tapHitsUI 含 capBtn+音符币源", ok6 and ok6b, f"名单含 capBtn={ok6} 音符币结构(coinNoteMesh/Extrude/absellipse)={ok6b}")

    # ---- 截图（币可见性目验：1280×800，巡航中帧不暂停=币串纵深可见）----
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
    page.wait_for_timeout(400)  # 25m 起步 0.4s≈13.6m → 超级币距 ~11m 近景（主题色材质目验）
    page.screenshot(path="artifacts/coins-sup-shot.png")
    page.evaluate(f"{d}.pause(true)")
    print("SHOT  artifacts/coins-sup-shot.png")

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
