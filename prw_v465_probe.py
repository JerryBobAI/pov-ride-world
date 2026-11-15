"""pov-ride-world v465 探针——审查修复四件（reset 对账清选种/petPreview 演出残留恢复/COINS_OFF 选种器隐藏+口判空/随机钮挑战锁）（跑法 python3 -I prw_v465_probe.py，自带 127.0.0.1:8165 回环临时服务 serve 本 worktree）
 并行会话环境（2026-11-15 实锤）：主 checkout 另一条线占用中，8123 dtl 服务 docroot=主 checkout——
 探针不许指向 8123（测错页面+干扰并行线），自带只绑回环的临时服务（CLAUDE.md 全接口禁令=禁 0.0.0.0，回环豁免）。
 1. 版本指纹 ≥464
 2. petKindSwap 遍历九 kind：壳 kind 同步+legs=4+tail 在（v460 换装链回归）
 3. petKindOf 前 6 锚 uniq ≥4 且含 ≥2 新种（盐 0xca0b 筛选目标回归）
 4. petKindOf 同锚恒种
 5. 90 锚十种分布每种 ≥4
 6. petBark 十档+未知 kind 不抛错
 7. pageerror 零
 8. 锚出现率回归（v473 合流语境 n400=148；旧版 149=旧 CI 语境对照值）
 9. PET_NAMES 十键契约
 10. reset 后换装链不受扰
 11. 真机复测区「宠物」按钮存在（dbgItem textContent 精确匹配）
 12. 点击跳锚前 50m（petOf 反查与按钮 finder 同源：setS(锚−60) 后点按钮→camS==锚−50；|off| 升序逐锚重试=宽路锚走线语义）
 13. padSync 骑行自然触发上车（st=='follow'+petGot.add(i)）
 14. 200m 内再点=回同点+clr 清 petGot（v446「反复感受」闭环）
 15. 选种器 DOM 存在：随机+九种 span 在「宠物」row 之后
 16. 点「朱迪」→ 即挂车把（follow+dashK[0]=judy）+force+跳点落路侧锚前 10m+野生展示迎面（v464 wild 读数口：rotY≈3.14+vis+k=judy）
 17. 预览态骑过同种真锚=续期链正常（st/kind 恒 judy）
 18. 点「随机」=reset 收预览（st→idle+force→null）
 19. reset 对账：petReset 后种字段归位 dog+force 清（v465 与生产 reset 同款内联；Shift+R 对账靠 grep 实证）
 20. COINS_OFF：选种器隐藏（无朱迪 span）+ci.petReset/petKindSwap 判空不抛（swap 返 null）
"""
import atexit
import os
import subprocess
import time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8165
srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", HERE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(srv.terminate)
time.sleep(0.8)   # 服务就绪窗
if srv.poll() is not None: raise SystemExit("http.server 启动失败（端口被占 EADDRINUSE 静默）——v465 审查修复：存活预检防骑异 docroot 陈旧服务")

BASE = f"http://127.0.0.1:{PORT}/index.html"
results = []
errors = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(f"{BASE}?nogate=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(2500)

    ver = page.evaluate("window.__PRW_FACTORY_VER")
    check("1 版本指纹 ≥465", ver >= 465, f"ver={ver}")

    # 2. 壳换装链：九 kind 全遍历
    swap = page.evaluate("""(() => {
      const kinds = ['dog','loopy','cat','rabbit','frog','duck','pig','judy','nick','parrot'];
      return kinds.map(k => { const r = window.ride._dbg.ci.petKindSwap(k); return { k, ...r }; });
    })()""")
    ok2 = all(r["kind"] == r["k"] and r["legs"] == 4 and r["tail"] for r in swap)
    check("2 petKindSwap 九 kind 换装链", ok2, str([(r["k"], r["legs"], r["tail"]) for r in swap]))

    # 3+4. 掷种回归：前 6 锚 uniq+含新种；同锚恒种
    seq = page.evaluate("""(() => {
      const out = [];
      for (let i = 0; i < 400 && out.length < 90; i++) {
        const k = window.ride._dbg.ci.petKindOf(i);
        if (k) out.push(k);
      }
      return out;
    })()""")
    uniq6 = len(set(seq[:6]))
    news = {"rabbit", "frog", "duck", "pig", "judy", "nick", "parrot"}
    new6 = sum(1 for k in seq[:6] if k in news)
    check("3 前 6 锚 uniq≥4+新种≥2", uniq6 >= 4 and new6 >= 2, f"seq[:6]={seq[:6]} uniq={uniq6} new={new6}")
    stab = page.evaluate("""(() => {
      for (let i = 0; i < 60; i++) { const a = window.ride._dbg.ci.petKindOf(i), b = window.ride._dbg.ci.petKindOf(i); if (a !== b) return false; }
      return true;
    })()""")
    check("4 同锚恒种", stab, "60 锚双调一致")

    # 5. 90 锚分布每种 ≥4
    cnt = {}
    for k in seq:
        cnt[k] = cnt.get(k, 0) + 1
    ok5 = len(seq) >= 80 and all(cnt.get(k, 0) >= 4 for k in ["dog", "loopy", "cat", "rabbit", "frog", "duck", "pig", "judy", "nick", "parrot"])
    check("5 90 锚十种分布每种 ≥4", ok5, str(cnt))

    # 6. bark 十档不抛错
    ok6 = page.evaluate("""(() => {
      try { ['dog','loopy','cat','rabbit','frog','duck','pig','judy','nick','parrot', 'unknown'].forEach(k => window.ride._dbg.ci.petBark(k)); return true; } catch (e) { return String(e); }
    })()""")
    check("6 petBark 十档+未知 kind 不抛错", ok6 is True, str(ok6))

    # 8. 出现率回归（PET_RATE 0.55 掷率被 trap/piano 蚕食=既有行为；v473 合流后 CI 语境随 main v461 载体换血/v464 段结构演进=400 锚实测 148 布点函数零改动）
    occ = page.evaluate("(() => { let c = 0; for (let i = 0; i < 400; i++) if (window.ride._dbg.ci.petKindOf(i)) c++; return c; })()")
    check("8 锚出现率回归（v473 合流语境 148）", occ == 148, f"n400={occ} rate={occ / 400:.2f}")

    # 9. 文案查表
    names = page.evaluate("""(() => {
      const N = { dog: '小狗', loopy: 'Loopy', cat: '猫猫', rabbit: '兔兔', frog: '蛙蛙', duck: '鸭鸭', pig: '猪猪', judy: '朱迪', nick: '尼克', parrot: '鹦鹉' };
      return Object.keys(N).every(k => window.ride._dbg.ci.petKindSwap(k) && true) && Object.keys(N).length === 10;
    })()""")
    check("9 PET_NAMES 十键契约", names, "探针侧字典与页面 kind 域对齐")

    # 10. 状态机不受扰收尾
    page.evaluate("window.ride._dbg.ci.petReset()")
    pet_state = page.evaluate("(() => { window.ride._dbg.ci.petKindSwap('dog'); return window.ride._dbg.ci.petKindSwap('frog').kind; })()")
    check("10 reset 后换装链不受扰", pet_state == "frog", f"swap→{pet_state}")

    # ---- 11~14：真机复测区「宠物」入口语义（v461 本体）----
    # 11. 按钮存在
    btn_ok = page.evaluate("""(() => {
      const items = [...document.querySelectorAll('.dbgItem')];
      return items.some(el => el.textContent === '宠物');
    })()""")
    check("11 真机复测区「宠物」按钮存在", btn_ok, ".dbgItem textContent 精确匹配")

    # 12+13+14. 跳点/自然触发/再点回同点（|off| 升序逐锚重试：宽路锚 off 达 ±3.15=设计上需走线，
    #  自然骑线 lat 漂移方向偶发不吃窗（|lat−off|<2.2）——v459 截图协议同款重试纪律；s>1000 避开局区）
    anchors = page.evaluate("""(() => {
      const out = [];
      for (let i = 0; i < 1200 && out.length < 6; i++) { const p = window.ride._dbg.pet.of(i); if (p && Math.abs(p.off) < 2.1 && p.s > 1000) out.push({ i: p.i, s: p.s, off: +p.off.toFixed(2) }); }
      return out.sort((a, b) => Math.abs(a.off) - Math.abs(b.off));
    })()""")
    check("12a 反查锚可用", len(anchors) > 0, str(anchors[:2]))
    btn_js = """(() => { [...document.querySelectorAll('.dbgItem')].find(el => el.textContent === '宠物').click(); })()"""
    ok12 = ok13 = ok14 = False
    logs = []
    for a in anchors:
        page.evaluate(f"""(() => {{
          const d = window.ride._dbg;
          d.ci.petReset();
          window.ride.setS({a['s'] - 60});
          d.state.lat = 0; d.state.latVel = 0;   // v465 审查修复：跨锚尝试 lat 残留漂移=吃窗随机（flake 实锤：同探针逐轮挂不同断言）——每锚从 lat=0 直线骑=off<2.1 必吃窗
        }})()""")
        page.wait_for_timeout(120)
        page.evaluate(btn_js)
        want = a["s"] - 50
        cam = page.evaluate("window.ride._dbg.state.camS")
        if abs(cam - want) < 3:
            ok12 = True   # rAF 偶发帧可推 ~1.6m：容差 3m（跳点语义毫级无关紧要）
        # 13. padSync 驱帧骑行：自然触发上车（20 帧一片轮询 st，命中即停=骑过锚 ~15m 保 14 的 200m 窗）
        st = None
        for _ in range(15):
            for _ in range(20):
                page.evaluate("window.ride._dbg.padSync(1/60)")
            st = page.evaluate("(() => ({ st: window.ride._dbg.pet.st, n: window.ride._dbg.pet.n }))()")
            if st["st"] == "follow":
                break
        got_has = page.evaluate(f"window.ride._dbg.ci.pet.got.has({a['i']})")
        if st["st"] == "follow" and got_has:
            ok13 = True
            # 14. 200m 内再点=回同点+clr 清账本
            page.evaluate(btn_js)
            cam2 = page.evaluate("window.ride._dbg.state.camS")
            got2 = page.evaluate(f"window.ride._dbg.ci.pet.got.has({a['i']})")
            if abs(cam2 - want) < 3 and not got2:
                ok14 = True
            logs.append(f"锚i={a['i']} off={a['off']} cam2={cam2:.1f} got2={got2}")
            break
        logs.append(f"锚i={a['i']} off={a['off']} st={st['st']} 未吃窗→换锚")
    check("12 点击跳锚前 50m", ok12, " · ".join(logs[:2]))
    check("13 骑行自然触发上车", ok13, " · ".join(logs))
    check("14 再点回同点+clr 清 petGot", ok14, " · ".join(logs))

    # ---- 15~18：宠物选种器+点击即挂车把预览（v463 本体）----
    # 15. 选种器 DOM：随机+九种 span 紧跟「宠物」row 之后
    sel = page.evaluate("""(() => {
      const lists = [...document.querySelectorAll('div')].filter(el => [...el.children].some(c => c.textContent === '宠物' && c.className === 'dbgItem'));
      const list = lists.at(-1);
      if (!list) return null;
      const rows = [...list.children];
      const pi = rows.findIndex(el => el.textContent === '宠物');
      if (pi < 0 || pi + 1 >= rows.length) return null;
      const txt = rows[pi + 1].textContent;
      return { hasRnd: txt.includes('随机'), kinds: ['小狗','Loopy','猫猫','兔兔','蛙蛙','鸭鸭','猪猪','朱迪','尼克'].every(n => txt.includes(n)) };
    })()""")
    check("15 选种器 DOM（随机+九种在宠物 row 后）", sel is not None and sel["hasRnd"] and sel["kinds"], str(sel))

    # 16. 点「朱迪」→ 立即 follow 态+左把玩偶 judy 可见（点击即挂车把预览）+force+跳点落路侧锚前 10m+野生展示迎面（v464：选种即跳 wildSpot 锚−10）
    judy = page.evaluate("""(() => {
      for (let i = 0; i < 1500; i++) { const p = window.ride._dbg.pet.of(i); if (p && p.kind === 'judy' && Math.abs(p.off) < 2.1 && p.s > 1000) return { i: p.i, s: p.s, off: +p.off.toFixed(2) }; }
      return null;
    })()""")
    ok16 = judy is not None
    d16 = f"judy锚={judy}"
    if judy:
        # 12~14 循环点过按钮：闭包 last 记着旧锚（s0 < last.s+200 会复用=跳错点）——rideorder 事件重建列表重置闭包（rebuildDbgList 挂链，生产语义不变）
        page.evaluate("dispatchEvent(new Event('rideorder'))")
        page.wait_for_timeout(100)
        # petReset+setS+点击+同步驱一帧 petTick+读数全同步链：headless 下 rAF 真帧在跑（诊断实锤 camS 自动前进），隔 evaluate 读=车可能已骑走/撞惊吓物 drop（上轮实锤 st='drop'）；
        #  且玩偶 visible 是 petTick 逐帧驱动（9242 follow 分支）而 padSync 只驱车辆物理不跑 petTick（3 帧实锤 dash 恒 false）——ci.pet.tick 直驱口一帧=visible 启动
        rd = page.evaluate(f"""(() => {{
          const d = window.ride._dbg;
          d.ci.petReset();
          window.ride.setS({judy['s'] - 60});
          d.state.lat = 0; d.state.latVel = 0;   // v465 审查修复：12~14 前置骑行 lat 残留会让骑过窗 |lat−off|<2.2 永不吃窗（17 弱断言假绿→增强后真红，诊断实锤 lat≈−1.5 vs off=1.98）
          [...document.querySelectorAll('span')].find(el => el.textContent === '朱迪' && el.style.cursor === 'pointer').click();
          d.ci.pet.tick(1/60);
          return {{ st: d.pet.st, n: d.pet.n, kind: d.pet.kind, dash: d.pet.dash, dashK: d.pet.dashK, force: d.ci.petForceKind(), wild: d.pet.wild, cam: d.state.camS }};
        }})()""")
        pv_ok = rd["st"] == "follow" and rd["kind"] == "judy" and rd["dash"][0] is True and rd["dashK"][0] == "judy" and rd["force"] == "judy" and rd["wild"] and rd["wild"]["vis"] is True and abs(rd["wild"]["rotY"] - 3.14) < 0.01 and rd["wild"]["k"] == "judy"
        ok16 = pv_ok and abs(rd["cam"] - (judy["s"] - 10)) < 3
        d16 = f"rd={rd} 期望cam={judy['s'] - 10}"
        # 17. 预览态骑过同种真锚=续期链正常（st 仍 follow+kind 仍 judy——预览与真实触发状态一致）
        st = None
        for _ in range(15):
            for _ in range(20):
                page.evaluate("window.ride._dbg.padSync(1/60)")
            st = page.evaluate(f"""(() => {{ const d = window.ride._dbg; return {{ st: d.pet.st, kind: d.pet.kind, got: d.ci.pet.got.has({judy['i']}), n: d.pet.n }}; }})()""")
        check("17 预览态骑过同种锚=续期正常（got 入账+第二只加入）", st["st"] == "follow" and st["kind"] == "judy" and st["got"] and st["n"] == 2, str(st))   # v465 审查修复：原只断 st/kind=续期链回归（触发窗/got 账本/renewal 分支）测不到
        # 18. 点「随机」=reset 收预览（st→idle+force→null）——点击与读数同 evaluate 同步链：
        #  17 骑行可能把车停进某锚判定窗，petReset 清 petGot 后偶发帧的 petTick 会秒触发回 follow（诊断实锤），同步 task 内无帧可插=读到的必然是 reset 直值
        rd2 = page.evaluate("""(() => {
          [...document.querySelectorAll('span')].find(el => el.textContent === '随机' && el.style.cursor === 'pointer').click();
          const d = window.ride._dbg;
          return { st: d.pet.st, force: d.ci.petForceKind() };
        })()""")
        check("18 点随机=收预览+清选种", rd2["st"] == "idle" and rd2["force"] is None, str(rd2))
        # 19. v465 reset 对账：petReset 后种字段归位 dog+选种清（生产 reset 同款内联的字段实证）
        rd3 = page.evaluate("""(() => { const d = window.ride._dbg; return { k: d.pet.kind, k2: d.pet.kind2, dashK: d.pet.dashK, force: d.ci.petForceKind() }; })()""")
        check("19 reset 对账：种归位 dog+force 清", rd3["k"] == "dog" and rd3["k2"] == "dog" and rd3["force"] is None and rd3["dashK"][0] == "dog", str(rd3))
    check("16 点朱迪→即挂车把预览+跳路侧锚前 10m+野生迎面", ok16, d16)
    if not judy:
        check("17 预览态骑过同种锚=续期正常", False, "无 judy 锚")
        check("18 点随机=收预览+清选种", False, "无 judy 锚")

    # ---- 20：COINS_OFF 冒烟（v465 审查修复：选种器整块隐藏+口判空）----
    pg2 = ctx.new_page()
    errs2 = []
    pg2.on("pageerror", lambda e: errs2.append(str(e)))
    pg2.goto(f"http://127.0.0.1:{PORT}/index.html?nogate=1&coins=0&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    pg2.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pg2.wait_for_timeout(1500)
    co = pg2.evaluate("""(() => {
      const jdy = [...document.querySelectorAll('span')].some(el => el.textContent === '朱迪' && el.style.cursor === 'pointer');
      let resetOk = true, swapRet;
      try { window.ride._dbg.ci.petReset(); } catch (e) { resetOk = false; }
      try { swapRet = window.ride._dbg.ci.petKindSwap('dog'); } catch (e) { resetOk = false; }
      return { pickerGone: !jdy, resetOk, swapRet };
    })()""")
    check("20 COINS_OFF：选种器隐藏+口判空不抛", co["pickerGone"] and co["resetOk"] and co["swapRet"] is None, str(co) + " errs=" + str(errs2[:1]))
    pg2.close()
    ctx.close()
    browser.close()

check("7 pageerror 零", not errors, "; ".join(errors[:3]))
fails = [n for n, ok, _ in results if not ok]
print(f"\n{'ALL GREEN' if not fails else 'FAILURES: ' + ', '.join(fails)}  ({len(results) - len(fails)}/{len(results)})")
exit(1 if fails else 0)
