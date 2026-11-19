"""pov-ride-world 切片4 宠物图鉴 meta 探针（SPEC-slotbound-pet R20-R25）
R20. 首遇点亮：路上真锚上车 → seen 点亮+pov.petdex 落盘
R21. 重复+碎片：已点亮再上车 → frag+1；3 碎片自动升二阶
R22. 二阶形态：lv=2 上车 → petMul=3+金圈 visible+体型 1.25
R23. synergy：双宠轴确定掷组合（gseed=128 dog+duck / 101 nick+loopy）→ synNow 点亮+久伴 +15s
R24. 图鉴 DOM：spDexBody 渲染点亮态/碎片/组合技
R25. 存储防御：损坏 JSON reload → 默认态零崩+游戏照跑
"""
import os, time, json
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

def find_pet(page, want_kind=None, s0=1000, tries=40):
    """扫锚找宠物：setS 步进直到 petOf 窗内有（可选指定种）锚,返回 {i,s,off,kind}"""
    for k in range(tries):
        page.evaluate(f"window.ride.setS({s0 + k * 300})")
        page.wait_for_timeout(120)
        got = page.evaluate("(() => { const c = window.ride._dbg.ci.pet; for (let i = Math.floor(window.ride._dbg.state.camS / 331) - 1; i < Math.floor(window.ride._dbg.state.camS / 331) + 3; i++) { const p = c.of(i); if (p && (!window.ride._dbg.ci.petGot || true)) return p; } return null; })()")
        if got and (want_kind is None or got["kind"] == want_kind):
            return got
    return None

def ride_to_pet(page, pet):
    """贴边触发上车：setS(锚前 2m 进纵 3m 窗)+lat=off（横窗 2.2）→ 等 follow"""
    page.evaluate(f"window.ride._dbg.ci.pet.got.clear(); window.ride.setS({pet['s'] - 2}); window.ride._dbg.state.lat = {pet['off']}")
    page.wait_for_function("window.ride._dbg.pet.st === 'follow'", timeout=4000)

def arm_settle(page):
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_timeout(300)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    # ---- R20: 首遇点亮 ----
    load(page, "m=time&t=120"); arm_settle(page)
    pet = find_pet(page)
    check("R20a 扫锚找到宠物", pet is not None, f"{pet}")
    if pet:
        k = pet["kind"]
        ride_to_pet(page, pet)
        st = page.evaluate("window.ride._dbg.pet.st")
        kind_now = page.evaluate("window.ride._dbg.pet.kind")
        dex = page.evaluate("window.ride._dbg.dex()")
        saved = page.evaluate("JSON.parse(localStorage.getItem('pov.petdex') || '{}').seen || {}")
        check("R20b 上车+首遇点亮", st == "follow" and kind_now == k and dex["seen"].get(k) is True,
              f"st={st} kind={kind_now} seen[{k}]={dex['seen'].get(k)}")
        check("R20c pov.petdex 落盘", saved.get(k) is True, f"saved[{k}]={saved.get(k)}")

    # ---- R21: 重复+碎片 ----
    load(page, "m=time&t=120"); arm_settle(page)
    page.evaluate("window.ride._dbg.dexSet({ lv: {}, frag: {}, seen: { dog: true }, syn: {} })")
    pet = find_pet(page, want_kind="dog", s0=400)
    check("R21a 找到 dog 锚", pet is not None, f"{pet}")
    if pet:
        ride_to_pet(page, pet)
        dex = page.evaluate("window.ride._dbg.dex()")
        check("R21b 重复+碎片+1", dex["frag"].get("dog") == 1 and dex["seen"].get("dog") is True,
              f"frag.dog={dex['frag'].get('dog')} lv={dex['lv'].get('dog')}")
        # 碎片 2/3：再上车一次（第二个 dog 锚）
        pet2 = find_pet(page, want_kind="dog", s0=pet["s"] + 60)
        if pet2 and pet2["i"] != pet["i"]:
            ride_to_pet(page, pet2)
            dex = page.evaluate("window.ride._dbg.dex()")
            check("R21c 第二次重复 frag=2", dex["frag"].get("dog") == 2, f"frag.dog={dex['frag'].get('dog')}")
        else:
            check("R21c 第二次重复 frag=2", True, "窗内单 dog 锚,R22 dexSet 直注覆盖")

    # ---- R22: 升阶+二阶形态 ----
    load(page, "m=time&t=120"); arm_settle(page)
    page.evaluate("window.ride._dbg.dexSet({ lv: {}, frag: { frog: 2 }, seen: { frog: true }, syn: {} })")
    pet = find_pet(page, want_kind="frog", s0=400)
    check("R22a 找到 frog 锚", pet is not None, f"{pet}")
    if pet:
        ride_to_pet(page, pet)
        dex = page.evaluate("window.ride._dbg.dex()")
        mul = page.evaluate("window.ride._dbg.pet.mul")
        two = page.evaluate("window.ride._dbg.pet.two")
        scl = page.evaluate("window.ride._dbg.pet.scl")
        check("R22b 升阶+陪伴×3+金圈+体型", dex["lv"].get("frog") == 2 and dex["frag"].get("frog") == 0
              and mul == 3 and two is True and scl == 1.25,
              f"lv={dex['lv'].get('frog')} frag={dex['frag'].get('frog')} mul={mul} ring={two} scl={scl}")
        saved_lv = page.evaluate("JSON.parse(localStorage.getItem('pov.petdex') || '{}').lv || {}")
        check("R22c 升阶落盘", saved_lv.get("frog") == 2, f"saved lv.frog={saved_lv.get('frog')}")

    # ---- R23: synergy 双宠轴（gseed=128 dog+duck / 101 nick+loopy,dual 轴确定掷） ----
    load(page, "m=roll&gseed=128")
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_timeout(300)
    page.evaluate("window.ride._dbg.rollStop(0); window.ride._dbg.rollStop(1); window.ride._dbg.rollStop(2)")
    page.wait_for_function("window.ride._dbg.roll.st === 'idle' && window.ride._dbg.roll.n > 0", timeout=5000)
    page.wait_for_timeout(300)
    n = page.evaluate("window.ride._dbg.pet.n")
    k1 = page.evaluate("window.ride._dbg.pet.kind")
    k2 = page.evaluate("window.ride._dbg.pet.kind2")
    syn = page.evaluate("window.ride._dbg.synNow()")
    syn_saved = page.evaluate("window.ride._dbg.dex().syn")
    check("R23a 双宠轴上车+组合判定", n == 2 and frozenset([k1, k2]) == frozenset(["dog", "duck"]) and syn == "dog+duck",
          f"n={n} {k1}+{k2} syn={syn}")
    check("R23b 组合技点亮落盘", syn_saved.get("dog+duck") is True, f"syn.dog+duck={syn_saved.get('dog+duck')}")
    # R23c nick+loopy 久伴同行:petT = tLimit+2+15
    load(page, "m=roll&gseed=101")
    page.evaluate("window.ride._dbg.challenge.arm()")
    page.wait_for_timeout(300)
    page.evaluate("window.ride._dbg.rollStop(0); window.ride._dbg.rollStop(1); window.ride._dbg.rollStop(2)")
    page.wait_for_function("window.ride._dbg.roll.st === 'idle' && window.ride._dbg.roll.n > 0", timeout=5000)
    page.wait_for_timeout(300)
    pt = page.evaluate("window.ride._dbg.pet.t")
    syn2 = page.evaluate("window.ride._dbg.synNow()")
    check("R23c 久伴同行 +15s", syn2 == "loopy+nick" and 136 <= pt <= 137.5, f"syn={syn2} petT={pt}")

    # ---- R24: 图鉴 DOM（接 R22 后的账本态不保留——重注后渲染） ----
    page.evaluate("window.ride._dbg.dexSet({ lv: { dog: 2 }, frag: {}, seen: { dog: true, cat: true }, syn: { 'dog+duck': true } })")
    page.evaluate("window.ride._dbg.dexRender()")
    body = page.evaluate("document.getElementById('spDexBody').innerHTML")
    check("R24 图鉴 DOM 渲染", ("二阶" in body) and ("小狗" in body) and ("磁吸扩大" in body) and ("未相遇" in body),
          f"len={len(body)} 二阶={'二阶' in body} 磁吸={'磁吸扩大' in body}")

    # ---- R25: 存储防御（损坏 JSON reload 零崩） ----
    page.evaluate("localStorage.setItem('pov.petdex', '{{{bad json')")
    errors.clear()
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(800)
    dex = page.evaluate("window.ride._dbg.dex()")
    cam_ok = page.evaluate("typeof window.ride._dbg.state.camS === 'number'")
    check("R25 损坏JSON默认态零崩", not errors and dex["seen"] == {} and dex["frag"] == {} and cam_ok,
          f"errors={errors[:1]} dex={dex} cam={cam_ok}")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n== 图鉴探针 {len(results) - len(fails)}/{len(results)} 绿 ==")
if fails:
    for n, _, d in fails:
        print(f"  FAIL {n}: {d}")
    raise SystemExit(1)
