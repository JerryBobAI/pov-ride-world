#!/usr/bin/env python3
# probes/i18n_b4.py — v591 B4 审计:en 态图鉴/护照页签+轮盘真跑(待发门→开滚→停轴→落档 rgSum/大奖)
import re
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name)
    ok += 1 if cond else 0
    fail += 0 if cond else 1

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='en-US', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { document.getElementById('boot').remove(); }")
    pg.click('#mgRoll')   # 轮盘局:待发门 splash
    pg.wait_for_timeout(900)
    pg.evaluate("() => { const s = document.getElementById('chSplash'); if (s) s.hidden = true; }")   # 大字让开浮窗
    pg.wait_for_timeout(2600)   # rollStart 自动开滚
    for _ in range(3):   # 真停轴:逐波点击三列,全停=rollApply→rgSum/大奖横幅
        pg.evaluate("() => { document.querySelectorAll('#rollGate .rgCol').forEach(c => c.dispatchEvent(new MouseEvent('click', { bubbles: true }))); }")
        pg.wait_for_timeout(500)
    pg.wait_for_timeout(1200)
    zones = {}
    zones['rollGate'] = pg.evaluate("() => document.getElementById('rollGate').textContent")
    zones['rgBig'] = pg.evaluate("() => [...document.querySelectorAll('.rgBig')].map(e => e.textContent).join('|')")
    pg.click('#gearBtn')   # 开面板验图鉴/护照
    pg.wait_for_timeout(600)
    for pane in ['spPaneDex', 'spPanePass']:
        pg.evaluate("""id => { const t = document.querySelector('.spTab[data-pane="' + id + '"]'); if (t && !t.hidden) t.click(); }""", pane)
        pg.wait_for_timeout(250)
        zones[pane] = pg.evaluate("id => document.getElementById(id).textContent", pane)
    pg.evaluate("""() => { const t = document.querySelector('#spPassBody .ppTab[data-t="ev"]'); if (t) t.click(); }""")
    pg.wait_for_timeout(250)
    zones['passEv'] = pg.evaluate("() => document.getElementById('spPassBody').textContent")
    pg.evaluate("""() => { const t = document.querySelector('#spPassBody .ppTab[data-t="wx"]'); if (t) t.click(); }""")
    pg.wait_for_timeout(250)
    zones['passWx'] = pg.evaluate("() => document.getElementById('spPassBody').textContent")

    zh_all = []
    for k, v in zones.items():
        for w in re.findall(r'[一-鿿]+', v or ''):
            zh_all.append(k + ':' + w)
    check('en: 轮盘真跑落档(rgSum 构筑行+列 label+tip+幸运行)无中文 (' + (zones['rollGate'][:46] or '') + ')', not any(z.startswith('rollGate:') for z in zh_all))
    check('en: 大奖横幅 (' + (zones['rgBig'] or 'no jackpot this roll') + ')', not any(z.startswith('rgBig:') for z in zh_all))
    check('en: 图鉴页签无中文', not any(z.startswith('spPaneDex:') for z in zh_all))
    check('en: 护照场景/事件/天时页签无中文', not any(z.startswith('spPanePass:') or z.startswith('passEv:') for z in zh_all) and not any(z.startswith('passWx:') for z in zh_all))
    check('pageerror=0', not errs)
    if zh_all:
        print('残留:', zh_all[:12])
    if errs:
        print('ERRORS:', errs[:3])
    pg.screenshot(path='shots/i18n_b4_dex_en.png')
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
