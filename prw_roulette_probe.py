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

PORT = os.environ.get("PRW_PORT", "3120")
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
    """arm（首抽自动开始）→ 三列点停 → 读 runMods"""
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    for i in range(3):
        page.evaluate(f"window.ride._dbg.rollStop({i})")
    page.wait_for_function("window.ride._dbg.roll.st === 'idle'", timeout=3000)
    return page.evaluate("window.ride._dbg.runMods")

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
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    for i in range(3):
        page.evaluate(f"window.ride._dbg.rollStop({i})")   # 首抽清账
    page.wait_for_function("window.ride._dbg.roll.st === 'idle'", timeout=3000)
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
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_function("window.ride._dbg.roll.st === 'rolling'", timeout=3000)
    page.evaluate("window.ride._dbg.state.auto = true")
    page.wait_for_timeout(3600)
    rm = page.evaluate("window.ride._dbg.runMods")
    fb = rm and rm["coin"]["id"] == "coin_std" and rm["pet"]["id"] == "pet_single" and rm["item"]["id"] == "item_std" and rm["rarity"] == 0
    st3 = page.evaluate("window.ride._dbg.roll.st")
    check("R3 超时兜底保底组合", bool(fb) and st3 == "idle", f"runMods={ {k: rm[k]['id'] if rm else None for k in ('coin','pet','item')} } rarity={rm['rarity'] if rm else None} st={st3}")
    say_txt = page.evaluate("""() => {
      const s = window.ride._dbg.ci.say, el = document.getElementById('coinSay');
      const cur = (s.cur() || {}).txt || '', q = (s.q || []).map(x => x.txt || '').join('|'), dom = el ? el.textContent : '';
      return cur + '|' + q + '|' + dom;
    }""")
    check("R3b 保底toast", "保底" in say_txt, f"say通道={say_txt!r}")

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

    # ---- R5: 点按停轴（真实 pointer 落列）----
    load_roulette(page, 777)
    page.evaluate("window.ride._dbg.challenge.arm()")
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
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(2500)   # finish + 900ms 冻结
    r6 = page.evaluate("""() => ({
      vis: !document.getElementById('rBldCol').hidden,
      val: parseFloat(document.getElementById('rBld').textContent),
      tag: document.getElementById('rTag').textContent
    })""")
    check("R6 构筑评分行", r6["vis"] is True and r6["val"] == rar * 100 and "轮盘" in r6["tag"].replace(" ", "").replace("　", ""), f"{r6} rarity={rar}")

    # ---- R7 数值链抽查：h→档→乘子真写进 runMods ----
    load_roulette(page, 777)
    page.evaluate("window.ride._dbg.challenge.arm()")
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

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'=' * 46}\n轮盘探针 {len(results) - len(fails)}/{len(results)} PASS" + (f" · {len(fails)} FAIL" if fails else " · 全绿"))
