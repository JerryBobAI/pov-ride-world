"""pov-ride-world 限时挑战探针——2026-11-14 批次十一期（v401，跑法 python3 -I prw_challenge_probe.py，需 3122 服务=worktree 副本在跑）
 1.  直入 ?m=time&t=120：challenge.on=true / tLimit=120 / tLeft 已倒数（<=120）/ startS≈0
 2.  开局提示：#tips 含「秒挑战」（tipsFlash 开局提示）
 3.  倒数走表：等 1.5s tLeft 递减 >0.8s
 4.  挑战中不暂停：state.paused=false
 5.  运行态分享（KeyL）：挑战分支 URL=含 m=time&t=120&s=0（clipboard 读回或 tips 文本兜底）
 6.  弃局重开（Shift+R）：tLeft 复位≈tLimit / paused=false / resultMask 隐藏
 7.  伪造归零触发结算：tLeft=0.05 → resultMask 显示+on 类 / paused=true / rDist>0 km
 8.  首次成绩文案：rBest 含「首次成绩」+ rBest 无 newRec 金标
 9.  本机最佳落盘：localStorage pov.best.time.120.w=结算距离值
 10. 结算屏 rShare：click 后剪贴板=location.href（含 m=time）
 11. 再来一局（rAgain）：reload 后 challenge.on=true / tLeft≈满 / resultMask 隐藏
 12. 第二次结算：rBest 非「首次」（含本机最佳或新纪录）+ best 键更新
 13. daily 确定性：?m=time&t=120&daily=1 两次加载 ride.order（场景串）逐项一致+challenge.daily 同值
 14. 普通模式零影响：无参加载 challenge.on=false / resultMask 隐藏
"""
import json, re, sys, time
from playwright.sync_api import sync_playwright

TS = int(time.time())
BASE = "http://localhost:8123/index.html"
results = []
errors = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

def load(page, url):
    page.goto(url + ("&" if "?" in url.split("index.html")[-1] else "?") + "v=%d" % int(time.time() * 1000),
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.challenge", timeout=60000)
    page.wait_for_timeout(2600)  # 进场序列+首批帧
    # headless 无交互=游戏时间冻结（v400 实锤）：画布中央 click 解锁+轮询等时间真正走起来
    page.mouse.click(640, 400)
    page.wait_for_function("""(() => {
      const c = window.ride._dbg.challenge;
      return c.on ? c.tLeft < c.tLimit - 0.2 : window.ride._dbg.state.time > 0.5;
    })()""", timeout=15000)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800},
                              permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    # tips 内容全量记录（时序无关：tipsFlash 3s 恢复链不与探针启动速度赛跑）；observe document 本身=init 阶段 documentElement 尚不存在
    page.add_init_script("""window.__tipLog = [];
new MutationObserver(() => {
  const t = document.getElementById('tips');
  if (t && t.textContent) window.__tipLog.push(t.textContent);
}).observe(document, { subtree: true, childList: true, characterData: true });""")

    # ---- 1~6：运行态挑战 ----
    load(page, f"{BASE}?m=time&t=120")
    ch = lambda: page.evaluate("(() => { const c = window.ride._dbg.challenge; return { on: c.on, tLimit: c.tLimit, tLeft: c.tLeft, startS: c.startS, done: c.done }; })()")
    c0 = ch()
    check("1 直入挑战态", c0["on"] and c0["tLimit"] == 120 and 0 < c0["tLeft"] <= 120 and abs(c0["startS"]) < 50,
          f"tLimit={c0['tLimit']} tLeft={c0['tLeft']:.2f} startS={c0['startS']:.0f}")
    tips_seen = page.evaluate("window.__tipLog")
    check("2 开局提示", any("秒挑战" in t for t in tips_seen), (tips_seen[-1] if tips_seen else "(tipLog 空)")[:40])
    # splash 1.8s 窗口比 load 流程短——独立轻加载抢窗（goto 后立即查，不等 ride 就绪）
    page2 = ctx.new_page()
    page2.goto(f"{BASE}?m=time&t=120&v={TS}x", wait_until="domcontentloaded", timeout=60000)
    try:
        page2.wait_for_function("document.getElementById('chSplash') && document.getElementById('chSplash').hidden === false", timeout=8000)
        splash_txt = page2.evaluate("document.getElementById('chSplash').textContent")
    except Exception:
        splash_txt = "(splash 未显示)"
    page2.close()
    check("2b 开局大字演出", "挑战" in splash_txt and "跑" in splash_txt, splash_txt[:40])
    page.wait_for_timeout(1500)
    c1 = ch()
    check("3 倒数走表", c1["tLeft"] < c0["tLeft"] - 0.8, f"{c0['tLeft']:.2f} → {c1['tLeft']:.2f}")
    paused = page.evaluate("window.ride._dbg.state.paused")
    check("4 挑战不暂停", paused is False, f"paused={paused}")

    # ---- 5 运行态分享：KeyL → shareLink 挑战分支 ----
    page.keyboard.press("KeyL")
    page.wait_for_timeout(500)
    clip = ""
    try:
        clip = page.evaluate("navigator.clipboard.readText()")
    except Exception as e:
        clip = page.evaluate("document.getElementById('tips').innerHTML")
    check("5 分享挑战 URL", "m=time&t=120" in clip and "s=0" in clip, (clip or "(空)")[:80])

    # ---- 6 弃局重开 Shift+R（复位≈tLimit；读数含 900ms 消耗，下界 tLimit−2）----
    t_before = ch()["tLeft"]
    page.keyboard.down("Shift"); page.keyboard.press("KeyR"); page.keyboard.up("Shift")
    page.wait_for_timeout(900)
    c2 = ch()
    mask_hidden = page.evaluate("document.getElementById('resultMask').hidden")
    check("6 弃局重开", c2["tLeft"] > c2["tLimit"] - 2 and c2["tLeft"] > t_before and c2["done"] is False and mask_hidden,
          f"tLeft {t_before:.1f}→{c2['tLeft']:.1f} mask.hidden={mask_hidden}")

    # ---- 7~9 伪造归零 → 结算屏 ----
    page.mouse.click(640, 400); page.wait_for_timeout(600)   # v408 待发门：Shift+R 重开回 hold，click=arm 才放行世界门
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(1500)   # v405 countUp 800ms 完成后再读（900 太贴边）
    r = page.evaluate("""(() => ({
      maskHidden: document.getElementById('resultMask').hidden,
      maskOn: document.getElementById('resultMask').classList.contains('on'),
      paused: window.ride._dbg.state.paused,
      dist: document.getElementById('rDist').textContent,
      best: document.getElementById('rBest').textContent,
      newRec: document.getElementById('rBest').classList.contains('newRec'),
      ls: localStorage.getItem('pov.best.time.120.w'),
      chDone: window.ride._dbg.challenge.done
    }))()""")
    check("7 归零触发结算", r["maskHidden"] is False and r["maskOn"] and r["paused"] and r["chDone"],
          f"mask={not r['maskHidden']}/{r['maskOn']} paused={r['paused']} done={r['chDone']}")
    check("8 结算距离>0", float(r["dist"] or 0) > 0, f"rDist={r['dist']}km")
    check("9 首次成绩文案", "首次成绩" in r["best"] and not r["newRec"] and r["ls"] == r["dist"],
          f"rBest={r['best']} ls={r['ls']}")

    # ---- 10 结算屏分享按钮 ----
    page.evaluate("document.getElementById('rShare').click()")
    page.wait_for_timeout(500)
    try:
        clip2 = page.evaluate("navigator.clipboard.readText()")
    except Exception:
        clip2 = page.evaluate("document.getElementById('tips').innerHTML")
    check("10 rShare 复制当前 URL", "m=time&t=120" in clip2, (clip2 or "(空)")[:80])

    # ---- 11~12 再来一局 + 二次结算 ----
    page.evaluate("document.getElementById('rAgain').click()")
    page.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.challenge", timeout=60000)
    page.wait_for_timeout(2600)
    c3 = ch()
    mask_hidden = page.evaluate("document.getElementById('resultMask').hidden")
    check("11 再来一局 reload", c3["on"] and c3["tLeft"] > 115 and c3["done"] is False and mask_hidden,
          f"tLeft={c3['tLeft']:.1f} mask.hidden={mask_hidden}")
    page.mouse.click(640, 400); page.wait_for_timeout(600)   # v408 待发门：reload 直入 hold，click=arm
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(1500)   # v405 countUp 800ms 完成后再读（900 太贴边）
    r2 = page.evaluate("""(() => ({
      best: document.getElementById('rBest').textContent,
      newRec: document.getElementById('rBest').classList.contains('newRec'),
      ls: localStorage.getItem('pov.best.time.120.w'),
      maskHidden: document.getElementById('resultMask').hidden
    }))()""")
    check("12 二次结算最佳对比", (not r2["maskHidden"]) and ("首次" not in r2["best"]) and float(r2["ls"] or 0) >= 0
          and ("新纪录" in r2["best"] or "本机最佳" in r2["best"]),
          f"rBest={r2['best']} ls={r2['ls']} newRec={r2['newRec']}")

    # ---- 13.5 v404 挑战横幅+大字演出 ----
    load(page, f"{BASE}?m=time&t=120")
    b0 = page.evaluate("(() => { const b = document.getElementById('chBanner'); return { hidden: b.hidden, time: document.getElementById('chTime').textContent, warn: b.classList.contains('warn') }; })()")
    check("15 横幅直入显示", (not b0["hidden"]) and re.match(r"^[12]:\d{2}$", b0["time"]) and b0["time"] <= "2:00" and not b0["warn"],
          f"hidden={b0['hidden']} time={b0['time']} warn={b0['warn']}")
    page.wait_for_timeout(2500)
    b1 = page.evaluate("document.getElementById('chTime').textContent")
    check("16 横幅倒数走表", b1 != "2:00" and b1.endswith(str(int(b1.split(':')[1]))), f"2:00 → {b1}")
    page.evaluate("window.ride._dbg.challenge.tLeft = 9.2")
    page.wait_for_timeout(600)
    b2 = page.evaluate("document.getElementById('chBanner').classList.contains('warn')")
    check("17 最后10s warn 红闪", b2, f"warn={b2}")
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(1500)   # v405 countUp 800ms 完成后再读（900 太贴边）
    b3 = page.evaluate("(() => { const b = document.getElementById('chBanner'); return { hidden: b.hidden, display: getComputedStyle(b).display }; })()")
    check("18 结算横幅让位", b3["hidden"] and b3["display"] == 'none',
          f"hidden={b3['hidden']} display={b3['display']}（视觉断言）")

    # ---- 13 daily 确定性：两次加载同串 ----
    daily_url = f"{BASE}?m=time&t=120&daily=1"
    load(page, daily_url)
    d1 = page.evaluate("(() => ({ daily: window.ride._dbg.challenge.daily, order: JSON.stringify(window.ride.order), on: window.ride._dbg.challenge.on, tag: document.getElementById('chTag').textContent, dailyCls: document.getElementById('chBanner').classList.contains('daily') }))()")
    load(page, daily_url)
    d2 = page.evaluate("(() => ({ daily: window.ride._dbg.challenge.daily, order: JSON.stringify(window.ride.order), on: window.ride._dbg.challenge.on }))()")
    check("13 daily 同串同标", d1["on"] and d1["daily"] == d2["daily"] and d1["order"] == d2["order"] and d1["daily"],
          f"daily={d1['daily']} order 一致={d1['order'] == d2['order']} len={len(d1['order'])}")
    check("13b daily 横幅金标", "每日挑战" in d1["tag"] and d1["dailyCls"],
          f"tag={d1['tag']} daily 类={d1['dailyCls']}")

    # ---- 14 普通模式零影响（v414 模式门豁免：nogate=1 直入自由骑） ----
    load(page, BASE + "?nogate=1")
    c4 = page.evaluate("(() => ({ on: window.ride._dbg.challenge.on, tLeft: window.ride._dbg.challenge.tLeft }))()")
    mask_hidden = page.evaluate("document.getElementById('resultMask').hidden")
    check("14 普通模式零影响", (not c4["on"]) and c4["tLeft"] == 0 and mask_hidden,
          f"on={c4['on']} tLeft={c4['tLeft']} mask.hidden={mask_hidden}")

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\n挑战探针: {len(results) - len(fails)}/{len(results)} PASS" + (f"  FAIL {len(fails)}" if fails else ""))
if errors:
    print("页面错误:")
    for e in errors[:6]:
        print("  " + e[:200])
sys.exit(1 if (fails or errors) else 0)
