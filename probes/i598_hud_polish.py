#!/usr/bin/env python3
# probes/i598_hud_polish.py — v598 四修+ v601 toast 14.5 口径复验:金币跳变根除/biome en 字重/toast 中间值/计时同高
# 背景:用户「总金币突然跳到十几万再跳回」(scoreDelta 裸写总额上 HUD)+「Ink Jiangnan 字体还是不对」
#       (300 Light 细糊)+「toast 比刚才小,比现在大中间一点」(en 13.5/zh 14)+「数字应该跟左边一样高」(chTime 26→14)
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
  const g = (sel, prop) => { const el = document.querySelector(sel); return el ? getComputedStyle(el)[prop] : null; };
  return {
    toastFs: g('#toast', 'fontSize'), biomeW: g('#biome', 'fontWeight'), biomeLs: g('#biome', 'letterSpacing'),
    chTimeFs: g('#chTime', 'fontSize'), freeTimeFs: g('#freeTime', 'fontSize'), chTagFs: g('#chTag', 'fontSize'),
  };
}"""

SCORE_INJ = """() => {
  const before = document.getElementById('coinN').textContent;
  const totalBefore = localStorage.getItem('pov.coins');
  window.ride._dbg.ci.scoreDelta(20);   // module 调试口 ride._dbg.ci(13967)=isolated world 可达;scoreDelta 住 module 顶层不挂 window
  const after = document.getElementById('coinN').textContent;
  const totalAfter = localStorage.getItem('pov.coins');
  window.ride._dbg.ci.scoreDelta(-20);   // 回滚(探针不留痕)
  return { before, after, totalBefore, totalAfter };
}"""

RULES_PROBE = """() => {
  const out = [];
  for (const sheet of document.styleSheets) {
    let rules; try { rules = sheet.cssRules; } catch (e) { continue; }
    const walk = (rs, media) => {
      for (const r of rs) {
        if (r.media) { walk(r.cssRules, r.media.mediaText); continue; }
        if (r.selectorText && r.style && r.style.fontSize) {
          try {
            if (document.querySelector('#chTag') && r.selectorText.split(',').some(s => { try { return document.querySelector('#chTag').matches(s.trim()); } catch (e) { return false; } }))
              out.push((media ? '[' + media + '] ' : '') + r.selectorText + ' → ' + r.style.fontSize);
          } catch (e) {}
        }
      }
    };
    walk(rules, null);
  }
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])

    # ── en 844×390 + iPad 类 1180×800 ──
    for vw, vh, tag in [(844, 390, '密度'), (1180, 800, 'iPad类')]:
        ctx = b.new_context(locale='en-US', viewport={'width': vw, 'height': vh})
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
        pg.wait_for_timeout(1700)
        pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")
        d = pg.evaluate(CSS_PROBE)
        print(f'en[{tag}]', d)
        if tag == '密度':
            check('en 密度: toast 12px(密度档例外恢复小屏口径)', d['toastFs'] == '12px', d['toastFs'])
            check('en 密度: chTime/chTag 同 11px', d['chTimeFs'] == '11px' and d['chTagFs'] == '11px', str(d))
            check('en 密度: biome 字重 400', d['biomeW'] == '400', d['biomeW'])
        else:
            check('en iPad类: toast 14.5px(v601 与 zh 拉齐,iPad 大屏占比校正)', d['toastFs'] == '14.5px', d['toastFs'])
            check('en iPad类: chTime 14px 与 chTag 同高(521 注释垃圾修后 #chTag 14px 复活)', d['chTimeFs'] == '14px' and d['chTagFs'] == '14px', str(d))
            check('en iPad类: freeTime 14px', d['freeTimeFs'] == '14px', d['freeTimeFs'])
            check('en iPad类: biome 字重 400+字距 .3em(6px)', d['biomeW'] == '400' and d['biomeLs'] == '6px', str(d))   # 20px×.3em=6px;浏览器返回 px
        check(f'en[{tag}]: pageerror=0', not errs)
        if errs:
            print('ERRORS:', errs[:3])
        ctx.close()

    # ── en 金币跳变根除:scoreDelta 后 HUD=coinRun 同步值 ──
    ctx = b.new_context(locale='en-US', viewport={'width': 1180, 'height': 800})
    pg = ctx.new_page()
    pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1700)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")
    r = pg.evaluate(SCORE_INJ)
    print('scoreDelta 链:', r)
    delta_ok = r.get('after') == str(int(r['before']) + 20)
    check(f'跳变根除: scoreDelta(20) 后 HUD 即本局+20({r["before"]}→{r["after"]},coinRun 同步不闪总额)', delta_ok, str(r))
    check('存档同步: pov.coins +20', str(int(r['totalAfter']) - int(r['totalBefore'])) == '20', str(r))
    rules = pg.evaluate(RULES_PROBE)
    print('#chTag 字号规则链:', rules)
    ctx.close()

    # ── zh iPad 类对照:toast 14px(基础档收一档)+biome 300 保持(zh 海报档零扰动) ──
    ctx = b.new_context(locale='zh-CN', viewport={'width': 1180, 'height': 800})
    pg = ctx.new_page()
    pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1700)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")
    d = pg.evaluate(CSS_PROBE)
    print('zh[iPad类]', d)
    check('zh: toast 14.5px(v601 与 en 拉齐)', d['toastFs'] == '14.5px', d['toastFs'])
    check('zh: biome 字重 300 保持(zh 海报档)', d['biomeW'] == '300', d['biomeW'])
    check('zh: chTime 14px 同高裁决双语言生效', d['chTimeFs'] == '14px', d['chTimeFs'])
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
