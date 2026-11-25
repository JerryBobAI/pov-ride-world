"""i612 分享到 X 全链探针:成绩版/门页锁键/世界版/设置面板按钮/og meta/骑行冒烟
用法: python3 -I probes/i612_share_x.py  (需 localhost:8123 服务在)
"""
import time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123/index.html"
ok_all = []

with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu",
                                "--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
    ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="http://localhost:8123")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    try:
        page.goto(f"{BASE}?s=600&v={int(time.time())}", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
        ver = page.evaluate("window.__PRW_FACTORY_VER")
        print("VER:", ver)
        ok_all.append(ver >= 612)   # 版本断言放宽=探针跨版本回归可用(v613 起带图增强)
        page.wait_for_timeout(2500)
        page.evaluate("window.open = (u) => { window.__xurl = u; return null; }")

        # 1) 直驱结算屏:填成绩→点 rX→成绩版推文
        page.evaluate("""(() => {
          document.getElementById('rDist').textContent = '2.34';
          document.getElementById('rSpd').textContent = '187';
          document.getElementById('resultMask').hidden = false;
          window.__xurl = '';
        })()""")
        page.evaluate("document.getElementById('rX').dispatchEvent(new MouseEvent('click', {bubbles: true}))")
        page.wait_for_timeout(400)
        dec = page.evaluate("""(() => { if (!window.__xurl) return null;
            const u = new URL('https://x.com' + window.__xurl.slice(window.__xurl.indexOf('/intent')));
            return { text: u.searchParams.get('text'), url: u.searchParams.get('url') }; })()""")
        print(f"1 rX(res) text: {dec.get('text')!r}")
        ok_all.append(bool(dec and '2.34 km' in dec.get('text', '') and '187' in dec.get('text', '')))

        # 2) 关结算屏→ESC 回门→门页态 X 键被 v480 锁
        page.evaluate("document.getElementById('resultMask').hidden = true")
        page.keyboard.press("Escape")
        page.wait_for_timeout(1200)
        gate_vis = page.evaluate("!document.getElementById('modeGate').hidden")
        page.evaluate("window.__xurl = ''")
        page.keyboard.press("x")
        page.wait_for_timeout(300)
        locked = page.evaluate("window.__xurl === ''")
        print(f"2 gate visible={gate_vis}, X locked(v480)={locked}")
        ok_all.append(gate_vis and locked)

        # 3) 自由骑落位→X 键世界版文本
        page.goto(f"{BASE}?s=600&v={int(time.time())}", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
        page.wait_for_timeout(2500)
        page.evaluate("window.open = (u) => { window.__xurl = u; return null; }")
        page.evaluate("window.__xurl = ''")
        page.keyboard.press("x")
        page.wait_for_timeout(400)
        dec3 = page.evaluate("""(() => { if (!window.__xurl) return null;
            const u = new URL('https://x.com' + window.__xurl.slice(window.__xurl.indexOf('/intent')));
            return u.searchParams.get('text'); })()""")
        print(f"3 X-key(free) text: {dec3!r}")
        ok_all.append(bool(dec3 and 'catch up' in dec3 and 'OTHERWORLD' in dec3))

        # 4) 设置面板「场景」Tab 操作区(dbgTools)「Share to X」按钮
        r = page.evaluate("""(() => {
          const el = [...document.querySelectorAll('#dbgTools .dbgItem')]
            .find(d => d.textContent.includes('Share to X') || d.textContent.includes('分享到 X'));
          if (!el) return 'NOT FOUND';
          window.__xurl = '';
          el.dispatchEvent(new MouseEvent('click', {bubbles: true}));
          return 'clicked';
        })()""")
        page.wait_for_timeout(400)
        xurl4 = page.evaluate("window.__xurl || ''")
        print(f"4 settings-panel btn: {r} url={'OK' if 'intent/tweet' in xurl4 else xurl4[:60]}")
        ok_all.append(r == 'clicked' and 'intent/tweet' in xurl4)

        # 5) og 卡片 meta
        og = page.evaluate("""(() => ({ t: !!document.querySelector('meta[property="og:title"]'),
            d: !!document.querySelector('meta[property="og:description"]'),
            c: document.querySelector('meta[name="twitter:card"]')?.content }))()""")
        print(f"5 og meta: {og}")
        ok_all.append(og.get('t') and og.get('d') and og.get('c') == 'summary')

        # 6) L 键回归(shareUrl 抽出后 shareLink 无损)
        page.evaluate("navigator.clipboard.writeText('')")
        page.keyboard.press("l")
        page.wait_for_timeout(600)
        clip = page.evaluate("navigator.clipboard.readText()")
        print(f"6 L-regression clip: {clip!r}")
        ok_all.append(clip.startswith("http://localhost:8123/index.html?s="))

        # 7) 骑行冒烟:推进/暂停/恢复
        s1 = page.evaluate("window.ride._dbg.state.camS")
        page.wait_for_timeout(2000)
        s2 = page.evaluate("window.ride._dbg.state.camS")
        page.keyboard.press("Enter")
        paused = page.evaluate("window.ride._dbg.state.paused")
        page.keyboard.press("Enter")
        page.wait_for_timeout(300)
        resumed = page.evaluate("!window.ride._dbg.state.paused")
        page.wait_for_timeout(4000)   # blur 暂停后恢复加速中,等回极速再读表显
        kmh = page.evaluate("Math.round(window.ride._dbg.state.speed * 3.6)")
        print(f"7 smoke: delta {s2 - s1:.0f}m paused={paused} resumed={resumed} speed={kmh}km/h")
        ok_all.append(s2 > s1 and paused and resumed and kmh >= 120)

        verdict = all(ok_all) and not errs
        print("I612", "PASS" if verdict else f"FAIL {ok_all}", "| PAGEERR:", errs[:3] if errs else "none")
    finally:
        page.close()
        b.close()
