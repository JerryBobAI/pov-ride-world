#!/usr/bin/env python3
# probes/i18n_b1.py — v588 i18n B1 基建验证:en/zh 双态断言+切换链+截图(844×390 手机比例)
import re
import sys
from playwright.sync_api import sync_playwright

BASE = 'http://localhost:8123/index.html'
SHOTS = 'shots'
ok = fail = 0

def check(name, cond):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name)
    ok += 1 if cond else 0
    fail += 0 if cond else 1

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    errs = []

    # --- en 态(locale 检测路径) ---
    ctx = b.new_context(locale='en-US', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE, wait_until='domcontentloaded')
    pg.wait_for_timeout(2500)   # DOMContentLoaded 替换+等待页渲染
    check('en: PRW_LANG=en', pg.evaluate('window.PRW_LANG') == 'en')
    check('en: html.lang=en', pg.evaluate('document.documentElement.lang') == 'en')
    check('en: title 纯英文', pg.evaluate('document.title') == 'OTHERWORLD RIDE')
    hint = pg.evaluate("var e=document.querySelector('#boot .btHint'); e ? e.textContent : ''")
    check('en: 等待页 hint 无中文 (' + hint + ')', hint and not re.search(r'[一-鿿]', hint))
    boot_txt = pg.evaluate("document.getElementById('boot') ? document.getElementById('boot').textContent : ''")
    check('en: 等待页全区无中文', not re.search(r'[一-鿿]', boot_txt))
    statics = pg.evaluate("[document.getElementById('modeGate'), document.getElementById('resultMask'), document.getElementById('rotateMask'), document.getElementById('recPrev'), document.getElementById('timeGate'), document.querySelector('#setPanel h3'), document.getElementById('spTabs'), document.querySelector('#setPanel .spDetail')].map(function(e){return e ? e.textContent : ''}).join('|')")
    zh_left = re.findall(r'[一-鿿]+', statics)
    check('en: 静态区中文残留=' + (str(zh_left[:8]) if zh_left else '0'), not zh_left)
    check('en: CHOOSE MODE 就位', 'CHOOSE MODE' in statics)
    check('en: TAP TO ENTER 就位', pg.evaluate("var e=document.getElementById('btGo'); e ? e.textContent : ''").strip() == 'TAP TO ENTER')
    pg.screenshot(path=SHOTS + '/i18n_b1_en_boot.png')   # 纯等待页(遮罩态)
    pg.evaluate("document.getElementById('boot').remove(); document.getElementById('modeGate').hidden = false")   # 摘遮罩拍模式门
    pg.wait_for_timeout(300)
    pg.screenshot(path=SHOTS + '/i18n_b1_en_modegate.png')
    ctx.close()

    # --- zh 态(locale 检测→语言段→切换链) ---
    ctx2 = b.new_context(locale='zh-CN', viewport={'width': 844, 'height': 390})
    pg2 = ctx2.new_page()
    pg2.on('pageerror', lambda e: errs.append(str(e)))
    pg2.goto(BASE + '?boot=0', wait_until='domcontentloaded')   # 直入=无等待页遮罩,面板截图不被盖
    pg2.wait_for_timeout(1500)
    check('zh: PRW_LANG=zh', pg2.evaluate('window.PRW_LANG') == 'zh')
    check('zh: title 双语保留', '异界骑行' in pg2.evaluate('document.title'))
    check('zh: 语言段已装', pg2.evaluate("!!document.getElementById('langSeg')"))
    check('zh: zh 档高亮', pg2.evaluate("var b=document.querySelector('#langSeg [data-l=\"zh\"]'); b ? b.classList.contains('on') : false"))
    zh_static = pg2.evaluate("[document.getElementById('modeGate'), document.querySelector('#setPanel h3')].map(function(e){return e.textContent}).join('|')")
    check('zh: 静态文案保持中文', '选 择 模 式' in zh_static and '设 置' in zh_static)
    pg2.evaluate("document.querySelector('#langSeg [data-l=\"en\"]').click()")   # 切档→写 pov.lang→reload
    pg2.wait_for_timeout(1800)
    check('zh→en: pov.lang 持久化', pg2.evaluate("localStorage.getItem('pov.lang')") == 'en')
    check('zh→en: reload 后 PRW_LANG=en', pg2.evaluate('window.PRW_LANG') == 'en')
    after = pg2.evaluate("[document.getElementById('modeGate'), document.getElementById('setPanel')].map(function(e){return e.innerText}).join('|')")
    check('zh→en: reload 后模式门英文', 'CHOOSE MODE' in after)
    check('zh→en: en 档高亮', pg2.evaluate("var b=document.querySelector('#langSeg [data-l=\"en\"]'); b ? b.classList.contains('on') : false"))
    pg2.evaluate("document.getElementById('modeGate').hidden = true; document.getElementById('setPanel').classList.add('on')")
    pg2.wait_for_timeout(450)
    pg2.screenshot(path=SHOTS + '/i18n_b1_en_setpanel.png')
    ctx2.close()

    # --- zh 态面板对照截图(全新 ctx=无 pov.lang) ---
    ctx3 = b.new_context(locale='zh-CN', viewport={'width': 844, 'height': 390})
    pg3 = ctx3.new_page()
    pg3.goto(BASE + '?boot=0', wait_until='domcontentloaded')
    pg3.wait_for_timeout(1200)
    pg3.evaluate("document.getElementById('modeGate').hidden = true; document.getElementById('setPanel').classList.add('on')")
    pg3.wait_for_timeout(450)
    pg3.screenshot(path=SHOTS + '/i18n_b1_zh_setpanel.png')
    ctx3.close()

    check('pageerror=0 (全程)', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
