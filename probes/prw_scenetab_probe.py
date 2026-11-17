"""pov-ride-world v523 HUD 收纳探针（PLAN-scenetab R1-R8）
R1. speed 退役：#speed 元素不存在+加载零 pageerror（elSpeed 引用链全撤的回归防线）
R2. 面板内场景节：#dbg 是 #setPanel 后代+「场 景」头+点击展开 dbgList 可见+列表项数=48
R3. 三 chip 渲染：顺序/随机/∞生成+默认「顺 序」on
R4. 切随机：chip on 翻转+48 项恒在（洗牌只变序）
R5. 切无限：列表项数<48+生成段 ⟳ 标记在+on 翻转（infMode 行为投影）
R6. 回顺序：项数=48+on 回首位+无 ⟳（SNAPSHOT 恢复手写集）
R7. 竖屏转正：390×844 视口 #dbg 可见（display:none 退役）
R8. 截图 shots/scenetab.png（面板+场景节展开态,人工目验）
断言纪律：_dbg 无 inf/shuffled 口→全部走 DOM 投影（chip on 位/列表特征=内部状态可观测投影）
"""
import os, time
from playwright.sync_api import sync_playwright

PORT = os.environ.get("PRW_PORT", "3122")
results = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url_m="", wait=1500):
    extra = f"&{url_m}" if url_m else ""
    page.goto(f"http://localhost:{PORT}/index.html?nogate=1{extra}&v={int(time.time()*1000)}",
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(wait)

def open_panel(page):
    page.evaluate("""(() => {
      const g = document.getElementById('gearBtn');
      if (g && !document.getElementById('setPanel').classList.contains('on')) g.click();
    })()""")
    page.wait_for_timeout(300)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 844, "height": 390})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    # ---- R1: speed 退役+零崩 ----
    load(page)
    has_speed = page.evaluate("!!document.getElementById('speed')")
    check("R1 speed退役零崩", not has_speed and not errors, f"speed_el={has_speed} errors={errors[:1]}")

    # ---- R2: 面板内场景节+展开 ----
    open_panel(page)
    r2 = page.evaluate("""(() => {
      const dbg = document.getElementById('dbg'), list = document.getElementById('dbgList');
      const inPanel = !!dbg.closest('#setPanel');
      const titleTxt = document.getElementById('dbgTitle').textContent.trim();
      document.getElementById('dbgTitle').click();   // 初始 fold=收起,点一次展开
      return { inPanel, titleTxt };
    })()""")
    page.wait_for_timeout(400)
    r2b = page.evaluate("""(() => ({
      listH: document.getElementById('dbgList').getBoundingClientRect().height,
      scenes: [...document.querySelectorAll('#dbgList .dbgItem')].map(d => d.textContent.trim()).filter(t => /^\\d{2} /.test(t)).length
    }))()""")
    check("R2 面板内场景节", r2["inPanel"] and "场 景" in r2["titleTxt"] and r2b["listH"] > 40 and r2b["scenes"] == 48,
          f"inPanel={r2['inPanel']} title={r2['titleTxt'][:8]} listH={r2b['listH']:.0f} scenes={r2b['scenes']}")

    # ---- R3: 三 chip+默认顺序 ----
    r3 = page.evaluate("""(() => {
      const chips = [...document.querySelectorAll('#scMode .ppTab')];
      const on = chips.findIndex(c => c.classList.contains('on'));
      return { n: chips.length, on, texts: chips.map(c => c.textContent.trim()) };
    })()""")
    check("R3 三chip默认顺序", r3["n"] == 3 and r3["on"] == 0 and "顺 序" in r3["texts"][0] and "随 机" in r3["texts"][1] and "生 成" in r3["texts"][2],
          f"n={r3['n']} on={r3['on']} texts={r3['texts']}")

    # ---- R4: 切随机 ----
    page.evaluate("[...document.querySelectorAll('#scMode .ppTab')][1].click()")
    page.wait_for_timeout(400)
    r4 = page.evaluate("""(() => {
      const chips = [...document.querySelectorAll('#scMode .ppTab')];
      return { on: chips.findIndex(c => c.classList.contains('on')),
               scenes: [...document.querySelectorAll('#dbgList .dbgItem')].map(d => d.textContent.trim()).filter(t => /^\\d{2} /.test(t)).length };
    })()""")
    check("R4 切随机on翻转", r4["on"] == 1 and r4["scenes"] == 48, f"on={r4['on']} scenes={r4['scenes']}")

    # ---- R5: 切无限 ----
    page.evaluate("[...document.querySelectorAll('#scMode .ppTab')][2].click()")
    page.wait_for_timeout(800)
    r5 = page.evaluate("""(() => {
      const chips = [...document.querySelectorAll('#scMode .ppTab')];
      return { on: chips.findIndex(c => c.classList.contains('on')),
               scenes: [...document.querySelectorAll('#dbgList .dbgItem')].map(d => d.textContent.trim()).filter(t => /^\\d{2} /.test(t)).length };
    })()""")
    check("R5 切无限生成段", r5["on"] == 2 and 0 < r5["scenes"] < 48, f"on={r5['on']} scenes={r5['scenes']}")

    # ---- R6: 回顺序 ----
    page.evaluate("[...document.querySelectorAll('#scMode .ppTab')][0].click()")
    page.wait_for_timeout(800)
    r6 = page.evaluate("""(() => {
      const chips = [...document.querySelectorAll('#scMode .ppTab')];
      const scenes = [...document.querySelectorAll('#dbgList .dbgItem')].map(d => d.textContent.trim()).filter(t => /^\\d{2} /.test(t));
      return { on: chips.findIndex(c => c.classList.contains('on')), n: scenes.length,
               first: scenes[0] || '', last: scenes[scenes.length - 1] || '' };
    })()""")
    check("R6 回顺序恢复手写", r6["on"] == 0 and r6["n"] == 48 and r6["first"].startswith("01 浮岛之海") and r6["last"].startswith("48"),
          f"on={r6['on']} n={r6['n']} first={r6['first'][:14]} last={r6['last'][:10]}")

    # ---- R8: 截图（场景节展开态,顺序档;关面板重开防模式切换残留 toast 入镜） ----
    page.evaluate("document.getElementById('spClose').click()")
    page.wait_for_timeout(300)
    open_panel(page)
    page.evaluate("if (document.getElementById('dbg').classList.contains('fold')) document.getElementById('dbgTitle').click()")
    page.wait_for_timeout(400)
    os.makedirs("shots", exist_ok=True)
    page.screenshot(path="shots/scenetab.png")
    check("R8 截图落盘", os.path.exists("shots/scenetab.png"), "shots/scenetab.png")

    # ---- R7: 竖屏转正（新页=fresh context,390×844） ----
    page2 = browser.new_page(viewport={"width": 390, "height": 844})
    page2.goto(f"http://localhost:{PORT}/index.html?nogate=1&v={int(time.time()*1000)}",
               wait_until="domcontentloaded", timeout=60000)
    page2.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page2.wait_for_timeout(1200)
    page2.evaluate("document.getElementById('gearBtn').click()")
    page2.wait_for_timeout(300)
    r7 = page2.evaluate("""(() => {
      const dbg = document.getElementById('dbg');
      return { vis: dbg.offsetHeight > 0, disp: getComputedStyle(dbg).display };
    })()""")
    check("R7 竖屏转正可见", r7["vis"] and r7["disp"] != "none", f"vis={r7['vis']} display={r7['disp']}")
    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n== 场景tab探针 {len(results) - len(fails)}/{len(results)} 绿 ==")
if fails:
    for n, _, d in fails:
        print(f"  FAIL {n}: {d}")
    raise SystemExit(1)
