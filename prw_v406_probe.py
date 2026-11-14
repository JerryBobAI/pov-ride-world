"""pov-ride-world v406 探针——设置面板+挑战历史+三模式+横幅（跑法 python3 -I prw_v406_probe.py，需 worktree 回环服务在跑）
 1.  指纹 406
 2.  ?m=time 直入：challenge.on + setInf 随机串（ride.order 非空=洗牌表）+ startS≈0（真随机裁决）
 3.  两次加载 order 不同（随机性）
 4.  横幅固定暖金：chTime color=rgb(255,217,160) + banner top≈10px + coinHud.ch 下移 58px
 5.  chTag 无 emoji（textContent 纯文字）
 6.  伪造归零结算：pov.chHistory[0] 含 m:'time'+dist/spd/coin/sup/rec 字段
 7.  齿轮按钮：click → setPanel.on + paused=true + 列表 1 行
 8.  点行 → detail 视图（chdDate/chdDist 有值 + panel.detail 类）
 9.  chdBack 返回列表视图
 10. spClose 关面板；done 态 paused 保持 true
 11. done 态 Enter → 跳回普通页（challenge.on=false）
 12. 桌面 kbd 可见（结算屏 rAgain 内 kbd offsetParent 非 null）
 13. ?m=dist 直入：mode='dist' + order=null（顺序串裁决）+ banner='0.00 km'→骑行后递增
 14. dist 冲出路缘 → finish 触发（resultMask on + rTag 含「跑 最 远」）+ rTimeCol 用时列出现
 15. dist best 落盘 pov.best.dist.run
 16. 历史两条（time + dist 各一，tagM 含「跑最远」）
 17. Shift+R dist 重开：t0 重置（横幅回 0.00 km 附近）
 18. iPhone 模拟 kbd display:none（pointer:coarse）
 19. 普通模式齿轮开面板：空态文案 + 关闭恢复骑行（paused=false）
 20. 普通模式 challenge.on=false 零影响
"""
import json, sys, time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3222/index.html"
results, errors = [], []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url, unlock=True):
    page.goto(url + ("&" if "?" in url.split("index.html")[-1] else "?") + "v=%d" % int(time.time() * 1000),
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.challenge", timeout=60000)
    page.wait_for_timeout(2200)
    if unlock:
        page.mouse.click(640, 400)
        page.wait_for_function("""(() => {
          const c = window.ride._dbg.challenge;
          return c.on ? (c.mode === 'dist' || c.tLeft < c.tLimit - 0.2) : window.ride._dbg.state.time > 0.5;
        })()""", timeout=15000)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    # ---- 1~5 限时随机+横幅 ----
    load(page, f"{BASE}?m=time&t=120")
    c0 = page.evaluate("(() => { const c = window.ride._dbg.challenge, r = window.ride; return { on: c.on, startS: c.startS, seq: (window.__biomes || []).map(b => b.name).slice(0, 10).join(','), ver: window.__PRW_FACTORY_VER }; })()")
    check("1 指纹>=406", c0["ver"] >= 406, f"ver={c0['ver']}")
    check("2 限时真随机", c0["on"] and len(c0["seq"]) > 0 and abs(c0["startS"]) < 50,
          f"on={c0['on']} seq={c0['seq'][:30]} startS={c0['startS']:.0f}")
    order1 = c0["seq"]
    load(page, f"{BASE}?m=time&t=120")
    order2 = page.evaluate("(window.__biomes || []).map(b => b.name).slice(0, 10).join(',')")
    check("3 两次加载串不同", order1 != order2, f"{order1[:24]} vs {order2[:24]}")
    b = page.evaluate("""(() => {
      const bt = document.getElementById('chBanner'), ct = document.getElementById('chTime'), hud = document.getElementById('coinHud');
      return { timeColor: getComputedStyle(ct).color, top: getComputedStyle(bt).top, hudTop: getComputedStyle(hud).top,
               tag: document.getElementById('chTag').textContent };
    })()""")
    check("4 横幅固定暖金+贴顶", b["timeColor"] == "rgb(255, 217, 160)" and float(b["top"].replace("px", "")) <= 12 and float(b["hudTop"].replace("px", "")) > 50,
          f"time={b['timeColor']} top={b['top']} hud={b['hudTop']}")
    check("5 chTag 无 emoji", "挑战" in b["tag"] and not any(ord(ch) > 0x2500 and ord(ch) < 0x3000 for ch in b["tag"]),
          f"tag={b['tag'][:20]}")

    # ---- 6 历史落盘 ----
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(1500)
    h0 = page.evaluate("(() => { const h = JSON.parse(localStorage.getItem('pov.chHistory') || '[]'); return { n: h.length, first: h[0] || null }; })()")
    check("6 历史落盘 time", h0["n"] == 1 and h0["first"] and h0["first"]["m"] == "time" and h0["first"]["t"] == 120
          and h0["first"]["dist"] > 0 and "rec" in h0["first"],
          f"n={h0['n']} m={h0['first']['m'] if h0['first'] else '-'} dist={h0['first']['dist'] if h0['first'] else '-'}")

    # ---- 7~12 设置面板+kbd ----
    page.evaluate("document.getElementById('gearBtn').click()")
    page.wait_for_timeout(400)
    pn = page.evaluate("""(() => {
      const p = document.getElementById('setPanel');
      return { on: p.classList.contains('on'), paused: window.ride._dbg.state.paused,
               rows: document.querySelectorAll('#chHistList .chRow').length };
    })()""")
    check("7 齿轮开面板+暂停", pn["on"] and pn["paused"] and pn["rows"] == 1,
          f"on={pn['on']} paused={pn['paused']} rows={pn['rows']}")
    page.evaluate("document.querySelector('#chHistList .chRow').click()")
    page.wait_for_timeout(300)
    d = page.evaluate("""(() => {
      const p = document.getElementById('setPanel');
      return { detail: p.classList.contains('detail'), date: document.getElementById('chdDate').textContent,
               dist: document.getElementById('chdDist').textContent, rec: document.getElementById('chdRec').textContent };
    })()""")
    check("8 详情视图", d["detail"] and len(d["date"]) >= 14 and float(d["dist"] or 0) > 0,
          f"date={d['date']} dist={d['dist']} rec={d['rec']}")
    page.evaluate("document.getElementById('chdBack').click()")
    back = page.evaluate("document.getElementById('setPanel').classList.contains('detail')")
    check("9 返回列表", back is False, f"detail={back}")
    page.evaluate("document.getElementById('spClose').click()")
    page.wait_for_timeout(300)
    closed = page.evaluate("(() => ({ on: document.getElementById('setPanel').classList.contains('on'), paused: window.ride._dbg.state.paused }))()")
    check("10 关面板 done 保持暂停", (not closed["on"]) and closed["paused"], f"on={closed['on']} paused={closed['paused']}")
    kbd = page.evaluate("(() => { const k = document.querySelector('#rAgain kbd'); return k ? { vis: !!k.offsetParent, txt: k.textContent } : null; })()")
    check("12 桌面 kbd 可见", kbd and kbd["vis"] and kbd["txt"] == "R", f"kdb={kbd}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(1200)
    after = page.evaluate("(() => ({ on: window.ride._dbg.challenge.on, url: location.search }))()")
    check("11 done 态 Enter=继续骑", (not after["on"]) and "m=time" not in after["url"], f"url={after['url'][:30]}")

    # ---- 13~17 dist 模式 ----
    load(page, f"{BASE}?m=dist")
    c1 = page.evaluate("(() => { const c = window.ride._dbg.challenge, r = window.ride; return { mode: c.mode, on: c.on, order: r.order, banner: document.getElementById('chTime').textContent, hudCh: document.getElementById('coinHud').classList.contains('ch') }; })()")
    check("13 dist 直入顺序串", c1["on"] and c1["mode"] == "dist" and c1["order"] is None and "km" in c1["banner"] and c1["hudCh"],
          f"mode={c1['mode']} order={'无(顺序)' if c1['order'] is None else '有'} banner={c1['banner']}")
    page.wait_for_timeout(2000)
    km2 = page.evaluate("document.getElementById('chTime').textContent")
    check("13b 里程递增", km2 != "0.00 km", f"banner={km2}")
    page.evaluate("window.ride.setLat(30)")   # 冲出路缘 → 终局
    page.wait_for_timeout(1500)
    fin = page.evaluate("""(() => ({
      maskOn: document.getElementById('resultMask').classList.contains('on'),
      tag: document.getElementById('rTag').textContent,
      timeCol: !document.getElementById('rTimeCol').hidden,
      rTime: document.getElementById('rTime').textContent,
      best: localStorage.getItem('pov.best.dist.run'),
      paused: window.ride._dbg.state.paused
    }))()""")
    check("14 翻车终局+用时列", fin["maskOn"] and "跑 最 远" in fin["tag"] and fin["timeCol"] and ":" in fin["rTime"] and fin["paused"],
          f"tag={fin['tag']} rTime={fin['rTime']} best={fin['best']}")
    check("15 dist best 落盘", fin["best"] is not None and float(fin["best"]) > 0, f"best={fin['best']}")
    hist2 = page.evaluate("(() => { const h = JSON.parse(localStorage.getItem('pov.chHistory') || '[]'); return { n: h.length, tags: [...document.querySelectorAll('#setPanel .chTagM')].map(x => x.textContent) }; })()")
    check("16 历史两条含跑最远", hist2["n"] == 2, f"n={hist2['n']}")
    # 面板列表渲染验证（齿轮开）
    page.evaluate("document.getElementById('gearBtn').click()")
    page.wait_for_timeout(300)
    tags = page.evaluate("[...document.querySelectorAll('#chHistList .chTagM')].map(x => x.textContent)")
    check("16b 列表 tag 跑最远", "跑最远" in tags and "120s" in tags, f"tags={tags}")
    page.evaluate("document.getElementById('spClose').click()")
    # ---- 17 Shift+R dist 重开 ----
    page.keyboard.down("Shift"); page.keyboard.press("KeyR"); page.keyboard.up("Shift")
    page.wait_for_timeout(1200)
    c2 = page.evaluate("(() => ({ banner: document.getElementById('chTime').textContent, done: window.ride._dbg.challenge.done, lat: window.ride._dbg.state.lat }))()")
    check("17 dist 重开复位", not c2["done"] and "km" in c2["banner"] and abs(c2["lat"]) < 21,
          f"banner={c2['banner']} done={c2['done']} lat={c2['lat']:.1f}")

    # ---- 19~20 普通模式（v414 模式门豁免：nogate=1 直入自由骑；先清历史=空态干净） ----
    load(page, BASE + "?nogate=1")
    page.evaluate("localStorage.removeItem('pov.chHistory')")
    n0 = page.evaluate("(() => { const c = window.ride._dbg.challenge; return { on: c.on }; })()")
    page.evaluate("document.getElementById('gearBtn').click()")
    page.wait_for_timeout(300)
    empty = page.evaluate("""(() => ({
      on: document.getElementById('setPanel').classList.contains('on'),
      empty: document.querySelector('#chHistList .chEmpty') ? document.querySelector('#chHistList .chEmpty').textContent : ''
    }))()""")
    page.evaluate("document.getElementById('spClose').click()")
    page.wait_for_timeout(300)
    resumed = page.evaluate("window.ride._dbg.state.paused")
    check("19 普通模式空态+恢复", empty["on"] and "还没有" in empty["empty"] and resumed is False,
          f"empty={empty['empty'][:12]} paused_after={resumed}")
    check("20 普通模式零影响", not n0["on"], f"on={n0['on']}")

    browser.close()

    # ---- 18 iPhone 模拟 kbd 隐藏 ----
    iphone = p.devices["iPhone 13"]
    ctx2 = browser2 = p.chromium.launch(args=["--use-gl=angle"])
    ictx = ctx2.new_context(**iphone, permissions=[])
    ip = ictx.new_page()
    ip.on("pageerror", lambda e: errors.append("iphone pageerror: " + str(e)))
    ip.goto(f"{BASE}?m=time&t=120&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    ip.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    ip.wait_for_timeout(2000)
    ipkbd = ip.evaluate("""(() => {
      const k = document.querySelector('#rAgain kbd');
      return k ? getComputedStyle(k).display : '(无kdb)';
    })()""")
    ipgear = ip.evaluate("(() => { const g = document.getElementById('gearBtn'); return g ? g.getBoundingClientRect().width > 0 : false; })()")
    check("18 iPhone kbd 隐藏+齿轮可用", ipkbd == "none" and ipgear, f"kdb={ipkbd} gear={ipgear}")
    ictx.close(); ctx2.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\nv406 探针: {len(results) - len(fails)}/{len(results)} PASS" + (f"  FAIL {len(fails)}" if fails else ""))
if errors:
    print("页面错误:")
    for e in errors[:6]:
        print("  " + e[:200])
sys.exit(1 if (fails or errors) else 0)
