"""pov-ride-world v420 探针——难度档位可见化+KM/H 收窄（跑法 python3 -I prw_v420_probe.py，需 8123 服务；骨架=v419 探针 12 案全量+新增 14a/14b/14c）
 1. 版本指纹：__PRW_FACTORY_VER=419
 2. d=1 轻松直入：challenge.diff=1 + 生成段路性格全∈舒缓池（史诗直道/标准弯/长坡高架/波浪缓弯）
 3. d=1 路宽：轻松局生成段 roadW 全 >3.6（基线 jit 下限×1.15）
 4. d=3 困难直入：challenge.diff=3 + 生成段急弯家族（S弯/发卡/窄谷）占比 ≥3/10（×3 加权期望 ~64%）
 5. d=3 路宽：困难局生成段 roadW ∈ [3.2, 6.9)
 6. 缺省直入（无 d）：challenge.diff=0=旧链接语义全等 + 文案无档位（零回归）
 7. 文案带档位：d=3 局 tipsLog/splash（arm 正式演出）含「困难」
 8. best 键分档：非 daily d=3 局伪造归零 → pov.best.time.120.w.困难 落盘=显示距离；旧键 w 不被写
 9. 分享链接带档位：非 daily d=3 局 KeyL → 剪贴板含 &d=3
 10. daily+档位确定性：?m=time&t=120&daily=1&d=3 两次加载 ride.order 逐项一致
 11. 模式门三档 chips：#mgTime .mgDiffs 3 个 span；点困难 chip → 直入 ?m=time&t=120&d=3 局
"""
import time
from playwright.sync_api import sync_playwright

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
    page.wait_for_timeout(2600)
    page.mouse.click(640, 400)
    page.wait_for_function("""(() => {
      const c = window.ride._dbg.challenge;
      return (c.on && c.tLimit > 0) ? c.tLeft < c.tLimit - 0.2 : window.ride._dbg.state.time > 0.5;
    })()""", timeout=15000)

def gen_scenes(page, n=10):
    """读 inf 生成段尾部 n 段的 roadTag/roadW（BIOMES 尾部=生成段，genSeed 非 null）"""
    return page.evaluate(f"""(() => {{
      const gen = window.ride._dbg.biomes.filter(b => b.genSeed != null);
      return gen.slice(-{n}).map(b => ({{ tag: b.roadTag, w: b.roadW }}));
    }})()""")

SOFT = {"史诗直道", "标准弯", "长坡高架", "波浪缓弯"}
HARD = {"S弯", "发卡急弯", "窄谷穿梭"}

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800},
                              permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    # tips 内容全量记录（时序无关：tipsFlash 3s 恢复链不与探针启动速度赛跑；init script 每文档重置=只记当前加载）
    page.add_init_script("""window.__tipLog = [];
new MutationObserver(() => {
  const t = document.getElementById('tips');
  if (t && t.textContent) window.__tipLog.push(t.textContent);
}).observe(document, { subtree: true, childList: true, characterData: true });""")

    # ---- 1~3：轻松档 ----
    load(page, f"{BASE}?m=time&t=120&d=1")
    ver = page.evaluate("window.__PRW_FACTORY_VER")
    check("1 版本指纹 ≥420", ver >= 420, f"ver={ver}")
    diff = page.evaluate("window.ride._dbg.challenge.diff")
    sc = gen_scenes(page, 10)
    check("2 轻松档+路性格池", diff == 1 and len(sc) == 10 and all(s["tag"] in SOFT for s in sc),
          f"diff={diff} tags={[s['tag'] for s in sc]}")
    ws = [s["w"] for s in sc]
    check("3 轻松档路宽放宽", all(w > 3.6 for w in ws), f"w={[round(x, 2) for x in ws]}")

    # ---- 4~5、7~9：困难档（非 daily：best 键=w.困难 / 分享=inf 段+d）----
    load(page, f"{BASE}?m=time&t=120&d=3")
    diff = page.evaluate("window.ride._dbg.challenge.diff")
    sc = gen_scenes(page, 10)
    hard_n = sum(1 for s in sc if s["tag"] in HARD)
    check("4 困难档+急弯加权", diff == 3 and hard_n >= 3,
          f"diff={diff} hard={hard_n}/10 tags={[s['tag'] for s in sc]}")
    ws = [s["w"] for s in sc]
    check("5 困难档路宽压窄", all(3.2 <= w < 6.9 for w in ws), f"w={[round(x, 2) for x in ws]}")
    tips_seen = page.evaluate("window.__tipLog")
    splash_html = page.evaluate("document.getElementById('chSplash').innerHTML")
    tag_hard = page.evaluate("document.getElementById('chTag').textContent")
    check("7 文案带档位（tips+arm 演出+横幅）", any("困难" in t for t in tips_seen) and "困难" in splash_html and "限时挑战 · 困难" in tag_hard,
          f"tips含档={any('困难' in t for t in tips_seen)} splash={splash_html[:50]} tag={tag_hard!r}")
    page.evaluate("localStorage.clear()")
    page.evaluate("window.ride._dbg.challenge.tLeft = 0.05")
    page.wait_for_timeout(1500)
    r = page.evaluate("""(() => ({
      dist: document.getElementById('rDist').textContent,
      kHard: localStorage.getItem('pov.best.time.120.w.困难'),
      kStd: localStorage.getItem('pov.best.time.120.w'),
      maskHidden: document.getElementById('resultMask').hidden
    }))()""")
    check("8 best 独立键落盘", (not r["maskHidden"]) and r["kHard"] == r["dist"] and r["kStd"] is None,
          f"困难键={r['kHard']} 旧键={r['kStd']} rDist={r['dist']}")
    page.evaluate("document.getElementById('rShare').click()")
    page.wait_for_timeout(500)
    try:
        clip = page.evaluate("navigator.clipboard.readText()")
    except Exception:
        clip = page.evaluate("document.getElementById('tips').innerHTML")
    check("9 分享带 &d=3", "&d=3" in clip and "m=time&t=120" in clip, (clip or "(空)")[:90])

    # ---- 10：daily+困难 确定性 ----
    durl = f"{BASE}?m=time&t=120&daily=1&d=3"
    load(page, durl)
    d1 = page.evaluate("(() => ({ diff: window.ride._dbg.challenge.diff, order: JSON.stringify(window.ride.order) }))()")
    load(page, durl)
    d2 = page.evaluate("(() => ({ diff: window.ride._dbg.challenge.diff, order: JSON.stringify(window.ride.order) }))()")
    check("10 daily+困难 同串", d1["diff"] == 3 and d2["diff"] == 3 and d1["order"] == d2["order"],
          f"diff={d1['diff']} order 一致={d1['order'] == d2['order']} len={len(d1['order'])}")
    tag_daily = page.evaluate("document.getElementById('chTag').textContent")
    check("10b daily 横幅金标不带档", "每日挑战" in tag_daily and "困难" not in tag_daily, f"tag={tag_daily!r}")

    # ---- 6：缺省=旧语义 + 文案零回归 ----
    load(page, f"{BASE}?m=time&t=120")
    diff = page.evaluate("window.ride._dbg.challenge.diff")
    tips_seen = page.evaluate("window.__tipLog")
    tag_std = page.evaluate("document.getElementById('chTag').textContent")
    check("6 缺省=标准档可见（v420 翻转：标准不再隐身）", diff == 0 and any("标准" in t for t in tips_seen) and "限时挑战 · 标准" in tag_std,
          f"diff={diff} tag={tag_std!r} tips 含标准={any('标准' in t for t in tips_seen)}")

    # ---- 11：模式门 chips ----
    page.goto(f"{BASE}?v=%d" % int(time.time() * 1000), wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("document.getElementById('modeGate') && !document.getElementById('modeGate').hidden", timeout=60000)
    chips = page.evaluate("(() => { const s = [...document.querySelectorAll('#mgTime .mgDiffs span')]; return { n: s.length, labels: s.map(x => x.textContent.trim()), on: s.map(x => x.classList.contains('on')) }; })()")
    check("11a 三档 chips+标准高亮", chips["n"] == 3 and chips["labels"] == ["轻 松", "标 准", "困 难"] and chips["on"] == [False, True, False], str(chips))
    with page.expect_navigation(timeout=30000):
        page.click("#mgTime .mgDiffs span[data-d='3']")
    page.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.challenge", timeout=60000)
    diff = page.evaluate("window.ride._dbg.challenge.diff")
    url_ok = "m=time&t=120&d=3" in page.url
    check("11b 点困难 chip 直启", diff == 3 and url_ok, f"diff={diff} url 含 d=3={url_ok}")

    # ---- 14：KM/H 单位收窄（v420）----
    page.goto(f"{BASE}?nogate=1&v=%d" % int(time.time() * 1000), wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    kmh = page.evaluate("(() => { const cs = getComputedStyle(document.querySelector('#speed small')); return { fs: cs.fontSize, ls: cs.letterSpacing, ml: cs.marginLeft, mt: cs.marginTop }; })()")
    check("14 KM/H 8px 收窄（v421 起竖排=mt 2px 非 ml 4px）", kmh["fs"] == "8px" and kmh["ls"] == "0.96px" and (kmh["ml"] == "4px" or kmh.get("mt") == "2px"), str(kmh))

    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n{'='*46}\nv420 探针 {len(results)-len(fails)}/{len(results)} 通过" + (f" · FAIL {len(fails)} 项" if fails else " · 全绿"))
if errors:
    print("页面错误:"); [print(" ", e[:120]) for e in errors[:5]]
raise SystemExit(1 if fails or errors else 0)
