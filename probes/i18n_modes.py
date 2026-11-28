#!/usr/bin/env python3
# probes/i18n_modes.py — v594 逐模式开局 splash 双语复验:en 五模式 chSplash 无中文 + zh 对照仍中文
# 背景:用户真机「每个游戏模式开始的提示还是中文啊」——dist/free/spiral 三模式 splash 写点漏迁(v594 修)
import re
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name)
    ok += 1 if cond else 0
    fail += 0 if cond else 1

MODES = ['mgDaily', 'mgDist', 'mgTime', 'mgFree']   # v663 螺旋世界并入自由骑卡内开关（选螺旋=整页重载，不在本循环）

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    errs_all = []

    # ── en 态:逐模式进待发门,采 chSplash ──
    ctx = b.new_context(locale='en-US', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")   # 加载屏拦截点击,判空 remove(可能已自动消费)
    splashes = {}
    for m in MODES:
        pg.evaluate("id => { const g = document.getElementById('modeGate'); if (g && g.hidden) g.hidden = false; }")
        pg.wait_for_timeout(250)
        if m in ('mgDaily', 'mgDist', 'mgTime'): pg.click('#mgChal'); pg.wait_for_timeout(300)   # v662 三挑战收进挑战浮窗
        pg.click('#' + m)
        pg.wait_for_timeout(900)
        splashes[m] = pg.evaluate("() => { const s = document.getElementById('chSplash'); return s && !s.hidden ? s.textContent : ''; }")
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(600)
    # spiral 回门副标(SPIRAL on 态才渲染)
    spiral_sub = pg.evaluate("() => { const e = document.getElementById('mgWorld'); return e ? e.textContent : ''; }")   # v663 自由骑卡内世界开关文案
    zh = [(m, v) for m, v in splashes.items() if v and re.search(r'[一-鿿]', v)]
    check('en: 四模式开局 splash 全英文 (' + ' | '.join((splashes[m] or 'EMPTY')[:28] for m in MODES) + ')', not zh)
    check('en: 自由骑世界开关无中文 (' + spiral_sub[:40] + ')', not re.search(r'[一-鿿]', spiral_sub))
    check('en: pageerror=0', not errs)
    errs_all += errs
    for m, v in zh:
        print('  残留', m, ':', v[:60])
    if errs:
        print('ERRORS:', errs[:3])
    pg.screenshot(path='shots/i594_mode_dist_en.png')
    ctx.close()

    # ── zh 态对照:dist splash 仍是中文(修 en 不能伤 zh) ──
    ctx = b.new_context(locale='zh-CN', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")
    pg.click('#mgChal'); pg.wait_for_timeout(300)   # v662 挑战浮窗
    pg.click('#mgDist')
    pg.wait_for_timeout(900)
    zsp = pg.evaluate("() => { const s = document.getElementById('chSplash'); return s && !s.hidden ? s.textContent : ''; }")
    check('zh: dist splash 仍中文对照 (' + zsp[:30] + ')', bool(re.search(r'跑 最 远', zsp)))
    check('zh: pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
