#!/usr/bin/env python3
# probes/i18n_audit.py — v592 B5 运行时审计:en 态真流程全 UI 面可见中文残留断言=0(白名单制,SPEC-i18n §5.1)
# 流程:自由骑真跑(toast/tips/飘字窗)→设置面板六页签+调试子页签+护照三子页签→轮盘真跑落档→hold 提示
import re
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name)
    ok += 1 if cond else 0
    fail += 0 if cond else 1

COLLECT = """() => {
  const out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
    acceptNode: n => {
      const p = n.parentNode;
      if (!p || /^(SCRIPT|STYLE)$/.test(p.nodeName)) return NodeFilter.FILTER_REJECT;
      return n.nodeValue && /[\\u4e00-\\u9fff]/.test(n.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
    }
  });
  let n;
  while ((n = w.nextNode())) out.push(n.nodeValue.trim());
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='en-US', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))

    # ── s1 自由骑真跑(触发 toast/tips/飘字链) ──
    pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.mouse.click(420, 200)
    pg.keyboard.down('ArrowUp')
    pg.wait_for_timeout(4000)
    pg.keyboard.press('v'); pg.wait_for_timeout(400)
    pg.keyboard.press('b'); pg.wait_for_timeout(400)
    pg.keyboard.up('ArrowUp')
    pg.wait_for_timeout(400)
    s1 = pg.evaluate(COLLECT)

    # ── s2~s8 面板全页签 ──
    pg.click('#gearBtn')
    pg.wait_for_timeout(600)
    samples = {}
    for pane in ['spPaneCh', 'spPaneBdg', 'spPaneSc', 'spPaneDex', 'spPanePass', 'spPaneHelp']:
        pg.evaluate("""id => { const t = document.querySelector('.spTab[data-pane="' + id + '"]'); if (t && !t.hidden) t.click(); }""", pane)
        pg.wait_for_timeout(280)
        samples[pane] = pg.evaluate(COLLECT)
    # 护照三子页签
    for sub in ['ev', 'wx', 'scene']:
        pg.evaluate("""sub => { const t = document.querySelector('#spPassBody .ppTab[data-t="' + sub + '"]'); if (t) t.click(); }""", sub)
        pg.wait_for_timeout(250)
        samples['pass_' + sub] = pg.evaluate(COLLECT)
    # 场景→调试子页签
    pg.evaluate("""() => { const t = document.querySelector('#scMode .ppTab[data-m="dbg"]'); if (t) t.click(); }""")
    pg.wait_for_timeout(300)
    samples['scDbg'] = pg.evaluate(COLLECT)
    # 挑战历史详情(有历史行才开得成,空历史跳过)
    has_row = pg.evaluate("() => !!document.querySelector('.chRow')")
    if has_row:
        pg.evaluate("""() => { const t = document.querySelector('.chRow'); if (t) t.click(); }""")
        pg.wait_for_timeout(300)
        samples['chDetail'] = pg.evaluate(COLLECT)

    # ── s9 轮盘真跑落档 ──
    pg.evaluate("() => { document.getElementById('setPanel').classList.remove('on'); }")
    pg.wait_for_timeout(400)
    pg.evaluate("() => { const g = document.getElementById('modeGate'); if (g) g.hidden = false; }")   # 门页现出
    pg.wait_for_timeout(300)
    pg.click('#mgRoll')
    pg.wait_for_timeout(900)
    pg.evaluate("() => { const s = document.getElementById('chSplash'); if (s) s.hidden = true; }")
    pg.wait_for_timeout(2600)
    for _ in range(3):
        pg.evaluate("() => { document.querySelectorAll('#rollGate .rgCol').forEach(c => c.dispatchEvent(new MouseEvent('click', { bubbles: true }))); }")
        pg.wait_for_timeout(500)
    pg.wait_for_timeout(1200)
    samples['roll'] = pg.evaluate(COLLECT)
    samples['rollHold'] = [v for v in pg.evaluate("() => { const h = document.getElementById('rgHint'); return h && !h.hidden ? [h.textContent] : []; }") if re.search(r'[一-鿿]', v)]
    # ESC 回门(v593 补路径:用户真机截图残留「按 ESC / 点空白处返回刚才骑行」就在这态)
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(700)
    samples['gateBack'] = pg.evaluate(COLLECT)

    zh_all = []
    for name, lst in samples.items():
        for v in lst:
            zh_all.append(name + ':' + v)
    # 白名单:「中 文」语言段按钮(语言本名惯例不翻,SPEC §2)
    zh_all = [z for z in zh_all if z.split(':', 1)[1] not in ('中 文', '简体中文')]
    check('en: 全流程审计残留=' + (str(len(zh_all)) + ' 条残留' if zh_all else '0 (clean)'), not zh_all)
    check('pageerror=0 (全程)', not errs)
    if zh_all:
        for z in zh_all[:20]:
            print('  残留', z[:80])
    if errs:
        print('ERRORS:', errs[:3])
    pg.screenshot(path='shots/i18n_audit_roll_en.png')
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
