#!/usr/bin/env python3
# probes/i596_floats_breath.py — v596 浮层收排/字体栈/呼吸感/语言档名 复验
# 背景:用户「Toast在英文下是不是太大了」「locked…字体也不对,都一起改」「分组要有呼吸感」「语言第一个叫 English 第二个叫简体中文」
import re
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

CSS_PROBE = """() => {
  const g = sel => { const el = document.querySelector(sel); return el ? getComputedStyle(el) : null; };
  const cs = g('#coinSay'), ts = g('#toast'), bd = getComputedStyle(document.body), btn = g('#toast');
  const langBtns = [...document.querySelectorAll('#langSeg button')].map(b => b.textContent + '|' + b.dataset.l);
  return {
    coinSay: cs ? { fs: cs.fontSize, ls: cs.letterSpacing, ws: cs.whiteSpace, ff: cs.fontFamily.slice(0, 40), mw: cs.maxWidth } : null,
    toast: ts ? { fs: ts.fontSize, ls: ts.letterSpacing, ws: ts.whiteSpace, ff: ts.fontFamily.slice(0, 40), mw: ts.maxWidth } : null,
    body: { ff: bd.fontFamily.slice(0, 40) },
    langBtns,
  };
}"""

GROUP_PROBE = """() => {
  const gs = [...document.querySelectorAll('#setPanel .spGuideBody .gGroup')].slice(0, 5);
  const rects = gs.map(el => { const r = el.getBoundingClientRect(); return Math.round(r.top); });
  const gaps = rects.slice(1).map((t, i) => t - rects[i]);
  const stamp = document.querySelector('#setPanel .spGuideBody .ppStamp');
  return { count: gs.length, gaps, stampPad: stamp ? getComputedStyle(stamp).paddingTop : null };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])

    # ── en 态 844×390 ──
    ctx = b.new_context(locale='en-US', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")

    d = pg.evaluate(CSS_PROBE)
    print('en coinSay:', d['coinSay'])
    print('en toast  :', d['toast'])
    print('langSeg   :', d['langBtns'])
    check('en 密度档: coinSay 12px(v599 密度例外)', d['coinSay'] and d['coinSay']['fs'] == '12px' and d['coinSay']['ls'] == '0.6px', str(d['coinSay']))
    check('en: coinSay 可折行+限宽', d['coinSay'] and d['coinSay']['ws'] == 'normal' and d['coinSay']['mw'] != 'none', str(d['coinSay']))
    check('en: toast 12px + .1em 字距(1.2px)', d['toast'] and d['toast']['fs'] == '12px' and d['toast']['ls'] == '1.2px', str(d['toast']))
    check('en: toast 可折行+限宽', d['toast'] and d['toast']['ws'] == 'normal', str(d['toast']))
    check('en: body 字体栈 -apple-system 首', d['body']['ff'].startswith('-apple-system'), d['body']['ff'])
    check('en: toast 继承字体栈(无独立 font-family 株连)', d['toast'] and 'apple-system' in d['toast']['ff'], str(d['toast']))
    check('en: langSeg=[English(en), 简体中文(zh)]', d['langBtns'] == ['English|en', '简体中文|zh'], str(d['langBtns']))
    check('en: pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])

    # 骑行态浮字实测:触发 coinSay 长句(水帘洞版不可控,用 V 键切换提示 toast+截图布局)
    pg.evaluate("() => { const g = document.getElementById('modeGate'); if (g) g.hidden = false; }")
    pg.click('#mgFree')
    pg.wait_for_timeout(900)
    pg.evaluate("() => { const s = document.getElementById('chSplash'); if (s) s.hidden = true; }")
    pg.mouse.click(420, 200)
    pg.wait_for_timeout(400)
    # 量 toast 实宽(触发任意 toast)
    pg.evaluate("""() => { const el = document.getElementById('toast'); el.classList.add('on');
      el.innerHTML = 'Locked in challenges'; el.style.opacity = '1'; }""")
    pg.wait_for_timeout(200)
    tr = pg.evaluate("() => { const r = document.getElementById('toast').getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height), vw: innerWidth }; }")
    print('toast 实测:', tr)
    check('en: toast 长句宽 ≤ 40% 视口(844)', tr['w'] <= 844 * 0.4, str(tr))
    pg.screenshot(path='shots/i596_toast_en.png')
    pg.evaluate("() => { document.getElementById('toast').classList.remove('on'); }")

    # ── en 徽章页分组间距 ──
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(500)
    pg.evaluate("() => { const g = document.getElementById('modeGate'); if (g) g.hidden = true; }")   # 回门态 gate 挡 gearBtn 点击,藏掉再开面板
    pg.wait_for_timeout(200)
    pg.click('#gearBtn')
    pg.wait_for_timeout(700)
    pg.evaluate("""() => { const t = document.querySelector('.spTab[data-pane="spPaneBdg"]'); if (t) t.click(); }""")
    pg.wait_for_timeout(400)
    gpd = pg.evaluate(GROUP_PROBE)
    print('徽章页分组:', gpd)
    check('en: 徽章页 gGroup ≥2 组可量', gpd['count'] >= 2, str(gpd['count']))
    pos = [x for x in gpd['gaps'] if x > 0]   # 负值/0=滚动容器跨屏切换,不算组间距
    check('en: 正值组间距 ≥ 90px(22px margin 量级)', pos and all(x >= 90 for x in pos), str(gpd['gaps']))
    pg.screenshot(path='shots/i596_badge_en.png')

    # 语言档名截图(设置页首页)
    pg.evaluate("""() => { const t = document.querySelector('.spTab[data-pane="spPaneCh"]'); if (t) t.click(); }""")
    pg.wait_for_timeout(300)
    pg.screenshot(path='shots/i596_langseg_en.png')
    ctx.close()

    # ── zh 态对照 ×2:1180×800(iPad 类高视口>500=用户设备档)看基础海报档;844×390 看密度档不被扰动 ──
    # 注:844×390 高 390<500 命中密度媒体档(12px/11px),zh 22px 海报档只在高视口生效——用户 iPad 横屏(高>500)走基础档,
    # 桌面探针此前一直看密度档=大字问题从未暴露的根因
    for vw, vh, tag in [(1180, 800, 'iPad 类'), (844, 390, '密度档')]:
        ctx = b.new_context(locale='zh-CN', viewport={'width': vw, 'height': vh})
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
        pg.wait_for_timeout(1800)
        pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")
        d = pg.evaluate(CSS_PROBE)
        print(f'zh[{tag}] coinSay:', d['coinSay'])
        print(f'zh[{tag}] toast  :', d['toast'])
        if tag == 'iPad 类':
            check('zh: coinSay 仍 22px 海报档(iPad 类视口)', d['coinSay'] and d['coinSay']['fs'] == '22px', str(d['coinSay']))
            check('zh: coinSay 仍 nowrap', d['coinSay'] and d['coinSay']['ws'] == 'nowrap', str(d['coinSay']))
            check('zh: toast 14.5px(v601 与 en 拉齐) + .3em(4.35px)', d['toast'] and d['toast']['fs'] == '14.5px' and d['toast']['ls'] == '4.35px', str(d['toast']))
            check('zh: toast 仍 nowrap', d['toast'] and d['toast']['ws'] == 'nowrap', str(d['toast']))
            check('zh: coinSay 字体栈继承 body(-apple-system 首)', 'apple-system' in d['coinSay']['ff'], str(d['coinSay']['ff']))
            pg.screenshot(path='shots/i596_zh_ipad.png')
        else:
            check('zh: 密度档 coinSay 12px 不被扰动', d['coinSay'] and d['coinSay']['fs'] == '12px', str(d['coinSay']))
            check('zh: 密度档 toast 11px 不被扰动', d['toast'] and d['toast']['fs'] == '11px', str(d['toast']))
            check('zh: 密度档 toast 仍 nowrap', d['toast'] and d['toast']['ws'] == 'nowrap', str(d['toast']))
        check(f'zh[{tag}]: langSeg 顺序同(English, 简体中文)', d['langBtns'] == ['English|en', '简体中文|zh'], str(d['langBtns']))
        check(f'zh[{tag}]: pageerror=0', not errs)
        if errs:
            print('ERRORS:', errs[:3])
        ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
