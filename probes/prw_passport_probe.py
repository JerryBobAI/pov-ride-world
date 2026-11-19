"""pov-ride-world 切片A 骑行护照探针（SPEC-passport §1.3 R1-R6）
R1. 计数对齐：passport().total 与 ppGrid 格子数一致（=BIOMES 手写段数）
R2. 空账本：?forget=1 清 seen → seen=0 全格灰暗 ppNo
R3. 真锚到段：setS 跳段 → seenMap 落盘+亮格含场景名+首抵日期
R4. toggle 链路：spPassHead 真点击 → spPassBody 展开且已渲染
R5. 存储防御：pov.seen 损坏 JSON reload → 默认态零崩+游戏照跑
R6. 截图：护照节展开态 shots/passport-sliceA.png（人工目验）
"""
import os, time, json
from playwright.sync_api import sync_playwright

PORT = os.environ.get("PRW_PORT", "5200")   # 默认对齐本地静态服务惯例端口（2026-11-19 审查：3121 旧默认=追合时超时假故障根因）
results = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url_m, wait=1200):
    page.goto(f"http://localhost:{PORT}/index.html?{url_m}&v={int(time.time()*1000)}",
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(wait)

def open_passport(page):
    """真开面板（gearBtn=setPanel(true) 真实入口,on class 显隐）+点护照 toggle"""
    page.evaluate("""(() => {
      const g = document.getElementById('gearBtn');
      if (g && !document.getElementById('setPanel').classList.contains('on')) g.click();
      if (!document.getElementById('spPass').classList.contains('open')) document.getElementById('spPassHead').click();
    })()""")
    page.wait_for_timeout(300)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 844, "height": 390})   # 手机横屏档（验收纪律:双 viewport 之一,护照节为移动端入口）
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    # ---- R1+R2: 空账本全灰暗 ----
    load(page, "forget=1")
    open_passport(page)
    pp = page.evaluate("window.ride._dbg.passport()")
    dom = page.evaluate("""(() => {
      const body = document.getElementById('spPassBody');
      const tabOn = body.querySelector('.ppTab.on');
      return { grid: body.querySelectorAll('.ppStamp').length,
               no: body.querySelectorAll('.ppStamp.ppNo').length,
               shown: !document.getElementById('spPassBody').hidden,
               head: tabOn ? tabOn.textContent : '' };
    })()""")
    check("R1 计数对齐", pp["total"] >= 40 and dom["grid"] == pp["total"], f"total={pp['total']} grid={dom['grid']}")
    # 注意:load 后游戏自动骑行中,首抵钩持续记账(产品正确行为)——断言「未抵数=总-已抵」自洽性,不锁空账本;计数在页签文本(切片B)
    check("R2 未抵格自洽+页签计数", dom["no"] == dom["grid"] - pp["seen"] and str(pp["seen"]) in dom["head"] and str(pp["total"]) in dom["head"],
          f"seen={pp['seen']} no={dom['no']} grid={dom['grid']} head={dom['head']}")

    # ---- R3+R4: 真锚到段落盘+亮格+toggle 链路 ----
    page.evaluate("window.ride.setS(2500)")   # 段2 中段:首抵钩 :3179 记 seenMap[2]
    page.wait_for_timeout(400)
    saved = page.evaluate("JSON.parse(localStorage.getItem('pov.seen') || '{}')")
    pp2 = page.evaluate("window.ride._dbg.passport()")
    # toggle 状态归一:先收起再展开(前次 open 已展开,再 click 会收起=探针状态机错位防御)
    page.evaluate("document.getElementById('spPass').classList.remove('open'); document.getElementById('spPassBody').hidden = true")
    open_passport(page)
    lit = page.evaluate("""(() => {
      const lit = document.querySelectorAll('#spPassBody .ppStamp:not(.ppNo)');
      const tabOn = document.querySelector('#spPassBody .ppTab.on');
      return { n: lit.length, first: lit[0] ? lit[0].textContent : '', head: tabOn ? tabOn.textContent : '',
               body: !document.getElementById('spPassBody').hidden };
    })()""")
    check("R3a setS 跳段落盘", saved.get("2") is not None and pp2["seen"] >= 1, f"saved['2']={saved.get('2')} seen={pp2['seen']}")
    check("R3b 亮格+日期", lit["n"] >= 1 and "2026." in lit["first"], f"n={lit['n']} first={lit['first'][:30]}")
    check("R4 toggle 展开链路", lit["body"] and str(pp2["seen"]) in lit["head"], f"shown={lit['body']} head={lit['head']}")

    # ---- R5: 存储防御 ----
    page.evaluate("localStorage.setItem('pov.seen', '{{{bad json')")
    errors.clear()
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(800)
    pp3 = page.evaluate("window.ride._dbg.passport()")
    cam_ok = page.evaluate("typeof window.ride._dbg.state.camS === 'number'")
    # seen 不锁 0:reload 后自动骑行会立即重新记账(产品正确行为);核心断言=默认态零崩
    check("R5 损坏JSON默认态零崩", not errors and cam_ok and isinstance(pp3["seen"], int), f"errors={errors[:1]} seen={pp3['seen']} cam={cam_ok}")

    # ---- R7: 事件页渲染（evSeen 白盒注入→reload→切 ev tab→亮灰断言） ----
    page.evaluate("localStorage.setItem('pov.evSeen', '{\"whale\":1,\"aurora\":1}')")
    load(page, "nogate=1")
    open_passport(page)
    page.evaluate("window.ride._dbg.ppTab('ev'); window.ride._dbg.passportRender()")
    ev_dom = page.evaluate("""(() => {
      const lit = document.querySelectorAll('#spPassBody .ppStamp:not(.ppNo)');
      const no = document.querySelectorAll('#spPassBody .ppStamp.ppNo').length;
      return { lit: [...lit].map(d => d.querySelector('b').textContent), no, tabOn: document.querySelector('.ppTab.on') ? document.querySelector('.ppTab.on').textContent.trim() : '' };
    })()""")
    check("R7 事件页亮灰", "巨鲸掠空" in ev_dom["lit"] and "极光幕布" in ev_dom["lit"] and ev_dom["no"] == 16 and "事 件" in ev_dom["tabOn"],
          f"lit={ev_dom['lit']} no={ev_dom['no']} tab={ev_dom['tabOn']}")

    # ---- R8: 天时记账（passportSample 直调真锚:weatherIndexAt(camS)+lightNow.i 落 pov.ppwx） ----
    page.evaluate("window.ride._dbg.ppSample()")
    wx = page.evaluate("window.ride._dbg.ppwx()")
    saved_wx = page.evaluate("JSON.parse(localStorage.getItem('pov.ppwx') || '{}')")
    check("R8 天时记账落盘", len(wx["w"]) >= 1 and len(wx["l"]) >= 1 and (saved_wx.get("w") or saved_wx.get("l")),
          f"w={wx['w']} l={wx['l']} saved={'有' if saved_wx else '无'}")

    # ---- R9: 天时页渲染（切 wx tab→天气/时段两组亮灰自洽） ----
    page.evaluate("window.ride._dbg.ppTab('wx'); window.ride._dbg.passportRender()")
    wx_dom = page.evaluate("""(() => {
      const no = document.querySelectorAll('#spPassBody .ppStamp.ppNo').length;
      const all = document.querySelectorAll('#spPassBody .ppStamp').length;
      const groups = [...document.querySelectorAll('#spPassBody .gGroup')].map(d => d.textContent);
      return { no, all, groups };
    })()""")
    check("R9 天时页两组自洽", wx_dom["all"] == 17 and wx_dom["no"] == 17 - (len(wx["w"]) + len(wx["l"])) and any("天 气" in g for g in wx_dom["groups"]) and any("时 段" in g for g in wx_dom["groups"]),
          f"all={wx_dom['all']} no={wx_dom['no']} groups={wx_dom['groups']}")

    # ---- R6: 截图（展开态,真锚亮格+灰暗格混合;R5 reload 后门页复现——nogate=1 重进跳门） ----
    load(page, "nogate=1")
    page.evaluate("window.ride.setS(2500); window.ride.setS(6500); window.ride.setS(12500)")   # 亮 3 段
    page.wait_for_timeout(400)
    open_passport(page)
    page.wait_for_timeout(300)
    os.makedirs("shots", exist_ok=True)
    page.screenshot(path="shots/passport-sliceA.png")
    check("R6 截图落盘", os.path.exists("shots/passport-sliceA.png"), "shots/passport-sliceA.png")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n== 护照探针 {len(results) - len(fails)}/{len(results)} 绿 ==")
if fails:
    for n, _, d in fails:
        print(f"  FAIL {n}: {d}")
    raise SystemExit(1)
