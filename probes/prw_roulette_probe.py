"""pov-ride-world 切片1 轮盘时刻探针（SPEC-slotbound-roulette R1-R6）
R1. 同 gseed 两次开局 → runMods 三轴一致（gseed 耦合，SPEC §1.1）
R2. 轮盘局自动挡过段 → 浮窗弹出；手动挡过段 → 不弹；非轮盘局 → 全程不弹（D2/D4）
R3. 3s 不抽 → 保底组合 + toast（兜底）
R4. ROLLING 中切挡 / 暂停 → 立即 FALLBACK（D3 打断即兜底）
R5. 点按停轴：pointer 落哪列停哪列，三列全停 → APPLY（D7）
R6. 结算屏构筑评分行（非常规轴数 ×100 = 0/100/200/300）
"""
import json, os, time
from playwright.sync_api import sync_playwright

PORT = os.environ.get("PRW_PORT", "5200")
results = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load_roulette(page, gseed):
    page.goto(f"http://localhost:{PORT}/index.html?m=roll&gseed={gseed}&v={int(time.time()*1000)}",
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(1200)

def first_roll_apply(page):
    """v518 时序:load 即滚(待发门选轴)→ 三列点停 → apply → v528 注 Space 过按键门 → 读 runMods"""
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    for i in range(3):
        page.evaluate(f"window.ride._dbg.rollStop({i})")
    page.wait_for_function("window.ride._dbg.roll.st === 'idle'", timeout=3000)
    mods = page.evaluate("window.ride._dbg.runMods")
    page.keyboard.press("Space")   # v528 首抽落档按键门:任意键→arm 放行(旧 3.6s 自动 arm 已删,hold 保持直到玩家操作)
    page.wait_for_function("!window.ride._dbg.challenge.hold", timeout=3000)
    return mods

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 1280, "height": 800})

    # ---- R1: 同 gseed 两次开局同构筑 ----
    load_roulette(page, 777)
    rm1 = first_roll_apply(page)
    load_roulette(page, 777)
    rm2 = first_roll_apply(page)
    keys1 = {k: rm1[k]["id"] for k in ("coin", "pet", "item")} if rm1 else {}
    keys2 = {k: rm2[k]["id"] for k in ("coin", "pet", "item")} if rm2 else {}
    check("R1 同gseed同构筑", keys1 == keys2 and bool(keys1), f"{keys1} vs {keys2}")
    load_roulette(page, 778)
    rm3 = first_roll_apply(page)
    keys3 = {k: rm3[k]["id"] for k in ("coin", "pet", "item")} if rm3 else {}
    ids_ok = keys3 and all(v.startswith(p) for v, p in [(keys3.get("coin"), "coin_"), (keys3.get("pet"), "pet_"), (keys3.get("item"), "item_")])
    check("R1b 异seed构筑合法", bool(ids_ok), f"seed778={keys3} (分布记录,不作硬差异断言)")

    # ---- R2: 自动挡过段弹 / 手动挡不弹 ----
    load_roulette(page, 777)
    first_roll_apply(page)   # v518 首抽清账(load 即滚,停完 apply+自动放行)
    # 自动挡跨段(首抽占用段0,setS 跳到段1) → rolling
    page.evaluate("window.ride._dbg.state.auto = true; window.ride.setS(1980)")
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=8000)
    vis = page.evaluate("window.ride._dbg.roll.vis")
    check("R2a 自动挡过段弹出", vis is True, f"vis={vis} st=rolling")
    page.evaluate("window.ride._dbg.rollFall()")   # 清账进下一子项
    # 手动挡跨段(段2) → 不弹
    page.evaluate("window.ride._dbg.state.auto = false; window.ride.setS(2980)")
    page.wait_for_timeout(1800)
    st_m = page.evaluate("({st: window.ride._dbg.roll.st, vis: window.ride._dbg.roll.vis})")
    check("R2b 手动挡过段不弹", st_m["st"] == "idle" and st_m["vis"] is False, f"{st_m}")
    # 非轮盘局全程不弹（?m=time 直入）
    page.goto(f"http://localhost:{PORT}/index.html?m=time&t=120&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.evaluate("window.ride._dbg.challenge.arm(); window.ride._dbg.state.auto = true")
    page.wait_for_timeout(600)
    page.evaluate("window.ride.setS(1980)")
    page.wait_for_timeout(2500)
    st_t = page.evaluate("({st: window.ride._dbg.roll.st, vis: window.ride._dbg.roll.vis, visEl: !document.getElementById('rollGate').hidden})")
    check("R2c 非轮盘局不弹", st_t["st"] == "idle" and not st_t["vis"] and st_t["visEl"] is False, f"{st_t}")

    # ---- R3: 3s 超时 → 保底 ----
    load_roulette(page, 777)
    first_roll_apply(page)   # v518 清账+出待发门(选轴期不跑超时=初手零压力;超时兜底语义只对骑行中续抽成立)
    page.wait_for_function("window.ride._dbg.challenge.hold === false", timeout=6500)   # v519 自动 arm(2.6s 排程)跑完再开续抽=防快进吞抽竞态(定值 wait 短于排程=R3 实锤;真实链路 rollMaybe hold 卫门不弹无此窗口)
    page.evaluate("window.ride._dbg.state.auto = true; window.ride._dbg.rollStart()")
    page.wait_for_function("window.ride._dbg.roll.st === 'idle' && window.ride._dbg.runMods.coin.id === 'coin_std'", timeout=6000)   # 兜底落档即读(骑行 say 事件会把「保底」顶出通道,晚读必丢)
    rm = page.evaluate("window.ride._dbg.runMods")
    fb = rm and rm["coin"]["id"] == "coin_std" and rm["pet"]["id"] == "pet_single" and rm["item"]["id"] == "item_std" and rm["rarity"] == 0
    st3 = page.evaluate("window.ride._dbg.roll.st")
    check("R3 超时兜底保底组合", bool(fb) and st3 == "idle", f"runMods={ {k: rm[k]['id'] if rm else None for k in ('coin','pet','item')} } rarity={rm['rarity'] if rm else None} st={st3}")
    say_txt = page.evaluate("""() => {
      const s = window.ride._dbg.ci.say, el = document.getElementById('coinSay');
      const cur = (s.cur() || {}).txt || '', q = (s.q || []).map(x => x.txt || '').join('|'), dom = el ? el.textContent : '';
      return cur + '|' + q + '|' + dom;
    }""")
    check("R3b 保底toast", "保底" in say_txt or "Pity roll" in say_txt, f"say通道={say_txt!r} (en/zh 双语对照,headless 默认 en=v588 i18n 后环境常态)")

    # ---- R4: ROLLING 中切挡/暂停 → FALLBACK ----
    n0 = page.evaluate("window.ride._dbg.roll.n")
    page.evaluate("window.ride._dbg.rollStart()")
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    page.evaluate("window.ride._dbg.state.auto = false")   # 切挡打断
    page.wait_for_timeout(400)
    rm4a = page.evaluate("({mods: window.ride._dbg.runMods.coin.id + '/' + window.ride._dbg.runMods.item.id, st: window.ride._dbg.roll.st, n: window.ride._dbg.roll.n})")
    check("R4a 切挡兜底", rm4a["st"] == "idle" and rm4a["mods"] == "coin_std/item_std" and rm4a["n"] == n0 + 1, f"{rm4a} (n0={n0})")
    n1 = rm4a["n"]
    page.evaluate("window.ride._dbg.state.auto = true; window.ride._dbg.rollStart()")
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    page.evaluate("window.ride._dbg.state.paused = true")   # 暂停打断
    page.wait_for_timeout(400)
    rm4b = page.evaluate("({st: window.ride._dbg.roll.st, mods: window.ride._dbg.runMods.coin.id, n: window.ride._dbg.roll.n})")
    check("R4b 暂停兜底", rm4b["st"] == "idle" and rm4b["mods"] == "coin_std" and rm4b["n"] == n1 + 1, f"{rm4b} (n1={n1})")
    page.evaluate("window.ride._dbg.state.paused = false")   # 复位,后续子项继续
    vis4 = page.evaluate("!document.getElementById('rollGate').hidden")
    check("R4c 兜底后浮窗收起", vis4 is False, f"hidden={vis4}")

    # ---- R5: 点按停轴（真实 pointer 落列;v518 hold 态点列=armDown 豁免放行链真实验证）----
    load_roulette(page, 777)
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    page.evaluate("window.ride._dbg.state.auto = true")
    box = page.locator("#rgColPet").bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.wait_for_timeout(300)
    r5a = page.evaluate("window.ride._dbg.roll.axes")
    check("R5a 点列停列(仅宠物列停)", r5a and r5a[1]["stop"] is True and r5a[0]["stop"] is False and r5a[2]["stop"] is False, f"{[(a['key'], a['stop']) for a in r5a]}")
    for sel in ("#rgColCoin", "#rgColItem"):
        b = page.locator(sel).bounding_box()
        page.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    page.wait_for_function("window.ride._dbg.roll.st === 'idle'", timeout=3000)
    r5b = page.evaluate("window.ride._dbg.runMods")
    check("R5b 三列全停APPLY", r5b is not None and "coin" in r5b, f"st=idle runMods.coin={r5b['coin']['id'] if r5b else None}")

    # ---- R6: 结算构筑评分 ----
    n_roll = page.evaluate("window.ride._dbg.roll.n")
    rar = page.evaluate("window.ride._dbg.runMods.rarity")
    page.keyboard.press("Space")   # v528 按键门:落档展示保持到玩家操作,注键=放行
    page.wait_for_function("window.ride._dbg.challenge.hold === false", timeout=3000)
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(2500)   # finish + 900ms 冻结
    r6 = page.evaluate("""() => ({
      vis: !document.getElementById('rBldCol').hidden,
      val: parseFloat(document.getElementById('rBld').textContent),
      tag: document.getElementById('rTag').textContent
    })""")
    check("R6 构筑评分行", r6["vis"] is True and r6["val"] == rar * 100 and ("轮盘" in r6["tag"].replace(" ", "").replace("　", "") or "ROULETTE" in r6["tag"]), f"{r6} rarity={rar}")

    # ---- R7 数值链抽查：h→档→乘子真写进 runMods ----
    load_roulette(page, 777)
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    # rollPick 顺序减权：coin 累计域 std[0,.4) sup[.4,.6) note[.6,.8) mag[.8,1)；pet single[0,.4)；item std[0,.4) rich[.4,.6)
    # h=[.85,.1,.5] → coin_mag/pet_single/item_rich；rarity=非保底档计数=2
    page.evaluate("const d = window.ride._dbg; d.rollSetH(0, 0.85); d.rollSetH(1, 0.1); d.rollSetH(2, 0.5);")
    for i in range(3):
        page.evaluate(f"window.ride._dbg.rollStop({i})")
    page.wait_for_function("window.ride._dbg.roll.st === 'idle'", timeout=3000)
    r7 = page.evaluate("""() => { const m = window.ride._dbg.runMods; return {
      ids: m.coin.id + '/' + m.pet.id + '/' + m.item.id,
      magnet: m.coin.magnetRMul, rich: m.item.densityMul, rarity: m.rarity }; }""")
    check("R7 数值链(h→档→乘子)", r7["ids"] == "coin_mag/pet_single/item_rich" and r7["magnet"] == 1.8 and r7["rich"] == 2 and r7["rarity"] == 2, f"{r7}")

    # ---- R8/R9 蓄幸运真实链路：手动挡极速收币 +2 / 自动挡不蓄 ----
    load_roulette(page, 777)
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_timeout(400)
    page.evaluate("window.ride._dbg.luckSet(0)")
    anchor = page.evaluate("(() => { const p = window.ride.coins().nextPlain; return p && p.s != null ? Math.round(p.s) : null; })()")
    if anchor:
        page.evaluate(f"window.ride._dbg.state.auto = false; window.ride._dbg.state.speed = 80; window.ride.setS({anchor - 2}); window.ride.coins().resync()")
        luck0 = page.evaluate("window.ride._dbg.luck")
        got = 0
        for _ in range(14):   # 2.8s 保速等收集帧
            page.evaluate("window.ride._dbg.state.speed = 80; window.ride._dbg.state.auto = false")
            page.wait_for_timeout(200)
            if page.evaluate("window.ride._dbg.luck") >= luck0 + 2:
                got = 1
                break
        r8 = page.evaluate("window.ride._dbg.luck")
        check("R8 手动挡极速收币蓄+2", got == 1, f"luck {luck0}→{r8} (anchor={anchor} spd5 门限 speed≥75)")
    else:
        check("R8 手动挡极速收币蓄+2", False, "nextPlain 无锚")
    # R9 对照:自动挡同链路不蓄
    page.evaluate("window.ride._dbg.luckSet(0); window.ride._dbg.state.auto = true")
    anchor2 = page.evaluate("(() => { const p = window.ride.coins().nextPlain; return p && p.s != null ? Math.round(p.s) : null; })()")
    if anchor2:
        page.evaluate(f"window.ride.setS({anchor2 - 2}); window.ride.coins().resync()")
        page.wait_for_timeout(1600)
        r9 = page.evaluate("window.ride._dbg.luck")
        check("R9 自动挡收币也蓄(v632 放开)", r9 >= 1, f"luck={r9} (v632 裁决「双挡循环哲学退役」:每币+1 基础蓄/speed≥75 极速+2,老断言「自动挡不蓄」作废)")
    else:
        check("R9 自动挡收币不蓄", False, "nextPlain 无锚")

    # ---- R10 rollApply 消费:luck 偏移落档 + apply 清零 ----
    load_roulette(page, 777)
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    page.evaluate("window.ride._dbg.luckSet(0); const d = window.ride._dbg; d.rollSetH(0, 0.30); d.rollSetH(1, 0.10); d.rollSetH(2, 0.50);")
    for i in range(3):
        page.evaluate(f"window.ride._dbg.rollStop({i})")
    page.wait_for_function("window.ride._dbg.roll.st === 'idle'", timeout=3000)
    coin0 = page.evaluate("window.ride._dbg.runMods.coin.id")
    check("R10a luck=0 时 h0.30→coin_std", coin0 == "coin_std", f"h=0.30→x=30<std w40=std 基线 {coin0}")
    load_roulette(page, 777)
    page.evaluate("window.ride._dbg.challenge.arm()")   # v518 快进=清首抽账(点浮窗外开始语义)
    page.wait_for_function("window.ride._dbg.roll.st === 'idle'", timeout=3000)
    # 时序:先 luckSet(80) 再 rollStart——roll.luck 快照定格于 rollStart(弹出瞬间揭示值=实际用值,rolling 中再涨算下一抽)
    page.evaluate("window.ride._dbg.luckSet(80); window.ride._dbg.state.auto = true; window.ride._dbg.rollStart()")
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    page.evaluate("const d = window.ride._dbg; d.rollSetH(0, 0.30); d.rollSetH(1, 0.10); d.rollSetH(2, 0.50);")
    for i in range(3):
        page.evaluate(f"window.ride._dbg.rollStop({i})")
    page.wait_for_function("window.ride._dbg.roll.st === 'idle'", timeout=3000)
    page.evaluate("window.ride._dbg.state.speed = 0")   # v632 后自动挡也蓄=apply 后立即停车防读数被新收币污染（arm 已放行车速快,100ms 间隔足够收币）
    r10 = page.evaluate("({coin: window.ride._dbg.runMods.coin.id, luck: window.ride._dbg.luck})")
    check("R10b luck=80 偏移落档+apply清零+手气回填", r10["coin"] == "coin_sup" and r10["luck"] == 10, f"{r10} (h=0.30 luck80→sup 偏移实锤;本构 rarity=2 → apply 清 0 后 v634 手气回填 +10=读 10;若清零失效会读 80+10=90=强区分)")

    # ---- R11 rollFall 保留 + rgLuck DOM 揭示 ----
    page.evaluate("window.ride._dbg.luckSet(45); window.ride._dbg.state.auto = true; window.ride._dbg.rollStart()")
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    r11a = page.evaluate("({txt: document.getElementById('rgLuck').textContent, on: document.getElementById('rgLuck').classList.contains('on')})")
    check("R11a 浮窗揭示幸运45", "45" in r11a["txt"] and ("1.45" in r11a["txt"] or "+45%" in r11a["txt"]) and r11a["on"] is True, f"{r11a}")
    page.evaluate("window.ride._dbg.rollFall()")
    page.wait_for_timeout(300)
    r11b = page.evaluate("window.ride._dbg.luck")
    check("R11b rollFall保留luck", r11b == 45, f"luck={r11b} (兜底不没收)")

    # ---- R12 v518 待发门选轴时序:load 即滚+车停+选轴期零超时+停完自动放行 ----
    load_roulette(page, 777)
    st12 = page.evaluate("({st: window.ride._dbg.roll.st, hold: window.ride._dbg.challenge.hold})")
    cam_a = page.evaluate("window.ride._dbg.state.camS")
    page.wait_for_timeout(500)
    cam_b = page.evaluate("window.ride._dbg.state.camS")
    check("R12a load即滚+待发门定格", st12["st"] == "rolling" and st12["hold"] is True and cam_a == cam_b,
          f"st={st12} camS {cam_a}→{cam_b} (首抽在待发门开滚,世界定格=先抽再开始)")
    for i in range(3):
        page.evaluate(f"window.ride._dbg.rollStop({i})")
    vis12 = page.evaluate("!document.getElementById('rollGate').hidden")
    tip12 = page.evaluate("[document.querySelector('#rgColCoin .rgTip').textContent.length, document.querySelector('#rgColPet .rgTip').textContent.length, document.querySelector('#rgColItem .rgTip').textContent.length]")
    check("R12b' apply后浮窗保留+三列tip", vis12 is True and all(t > 3 for t in tip12), f"vis={vis12} tips={tip12} (v519 落档展示态读得清)")
    page.keyboard.press("Space")   # v528 按键门:任意键放行(旧 3.6s 自动 arm 已删)
    page.wait_for_function("window.ride._dbg.challenge.hold === false", timeout=3000)
    page.wait_for_timeout(1000)
    cam_c = page.evaluate("window.ride._dbg.state.camS")
    check("R12b 三列停完任意键出发", cam_c > cam_b + 15, f"camS {cam_b}→{cam_c} (注键放行车开跑,起步加速期阈值放宽)")
    # R12c 选轴期零超时:重开一局,放着不停 4s,不触发兜底(holdGate 豁免 3s 超时)
    load_roulette(page, 779)
    page.wait_for_timeout(4200)
    st12c = page.evaluate("({st: window.ride._dbg.roll.st, hold: window.ride._dbg.challenge.hold, n: window.ride._dbg.roll.n})")
    check("R12c 选轴期不超时兜底", st12c["st"] == "rolling" and st12c["hold"] is True and st12c["n"] == 0,
          f"st={st12c} (4s>3s 仍 rolling=玩家零压力慢慢选)")
    # R12d 落档后首触拉手动(v520 真机「轮盘局操控全失效」实锤:旧整局豁免吞掉 grabSwitch=落档后触屏拖动恒走扭头分支拉不到手动)
    load_roulette(page, 781)
    page.wait_for_timeout(600)
    page.evaluate("window.ride._dbg.challenge.arm()")   # 直呼 arm(内含快进 rollStop×3→rollApply 落档;v528 落档后浮窗由按键门保持,arm 直调即收)
    page.wait_for_function("window.ride._dbg.challenge.hold === false", timeout=6000)
    auto_a = page.evaluate("window.ride._dbg.state.auto")
    page.mouse.click(100, 700)   # 浮窗外空白点按=v387 联动(开始玩=拉手动)
    page.wait_for_timeout(300)
    auto_b = page.evaluate("window.ride._dbg.state.auto")
    check("R12d 落档后首触拉手动", auto_a is True and auto_b is False,
          f"arm后 auto={auto_a}(保持自动=搓轴期卫门裁决) 首触后 auto={auto_b}(拉手动=触屏操控生效)")

    # ---- R13 v672 en rgVal 高度跳变（轮盘机高度闪根因）：rolling 轮换中长英文名 1↔2 行，机身高度必须恒定 ----
    page13 = browser.new_page(viewport={"width": 1280, "height": 800})
    page13.add_init_script("localStorage.setItem('pov.lang','en')")   # 强制 en 态（headless 默认 navigator.language 也是 en，显式设防语义漂移）
    load_roulette(page13, 900)
    page13.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    hs, names = [], set()
    for _ in range(12):   # 1.44s 采样窗（3s 兜底前）
        hs.append(page13.evaluate("document.getElementById('rollGate').offsetHeight"))
        for t in page13.evaluate("[...document.querySelectorAll('#rollGate .rgVal')].map(e => e.textContent)"):
            names.add(t)
        page13.wait_for_timeout(120)
    vis = page13.evaluate("document.getElementById('rollGate').hidden")
    check("R13 en 滚动中机身高度恒定+候选轮换在跑", vis is False and len(set(hs)) == 1 and len(names) > 1,
          f"高度集合={set(hs)} 候选数={len(names)} 例={sorted(names)[:6]}")
    page13.close()

    # ---- R12+ 主探针 74 项回归(脚本外跑,此处仅占位提示) ----

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'=' * 46}\n轮盘探针 {len(results) - len(fails)}/{len(results)} PASS" + (f" · {len(fails)} FAIL" if fails else " · 全绿"))
