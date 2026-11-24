#!/usr/bin/env python3
# probes/i18n_b3.py — v590 B3 审计:en 态设置面板六页签动态渲染中文残留(排除 B4 未迁:图鉴/护照两页签+轮盘)
import re
import sys
from playwright.sync_api import sync_playwright

BASE = 'http://localhost:8123/index.html?nogate=1'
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
    pg.goto(BASE, wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.mouse.click(420, 200)   # 首触开跑(自由骑)
    pg.wait_for_timeout(600)
    pg.click('#gearBtn')       # 开设置面板(开=暂停+全页签渲染)
    pg.wait_for_timeout(700)

    # 页签逐个点开采集(挑战页默认开)
    async_noop = None
    zones = {}
    tabs = [('spPaneCh', None), ('spPaneBdg', 'spPaneBdg'), ('spPaneSc', 'spTabSc'), ('spPaneHelp', 'spPaneHelp')]
    for pane, tab in tabs:
        if tab:
            pg.evaluate("""id => { const t = document.querySelector('.spTab[data-pane="' + id + '"]'); if (t && !t.hidden) t.click(); }""", tab)
            pg.wait_for_timeout(250)
        got = pg.evaluate("""pane => {
          const el = document.getElementById(pane);
          if (!el) return null;
          const scope = pane === 'spPaneCh' ? el : el;
          return scope.textContent;
        }""", pane)
        zones[pane] = got or ''

    zh_all = []
    for k, v in zones.items():
        for w in re.findall(r'[一-鿿]+', v):
            zh_all.append(k + ':' + w)
    check('en: 挑战页签(spBank+历史空态)无中文 (' + (zones['spPaneCh'][:60] or 'empty') + ')', not re.findall(r'[一-鿿]', zones['spPaneCh']))
    check('en: 徽章页签无中文 (' + (zones['spPaneBdg'][:60] or 'empty') + ')', not re.findall(r'[一-鿿]', zones['spPaneBdg']))
    check('en: 场景页签(48 场景名+随机行)无中文 (' + (zones['spPaneSc'][:60] or 'empty') + ')', not re.findall(r'[一-鿿]', zones['spPaneSc']))
    check('en: 说明页签(PLAY_GUIDE 四组)无中文 (' + (zones['spPaneHelp'][:60] or 'empty') + ')', not re.findall(r'[一-鿿]', zones['spPaneHelp']))
    # 面板头语言段「中 文」白名单(语言本名惯例)
    check('pageerror=0', not errs)
    if zh_all:
        print('残留:', zh_all[:12])
    if errs:
        print('ERRORS:', errs[:3])
    pg.screenshot(path='shots/i18n_b3_panel_en.png')
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
