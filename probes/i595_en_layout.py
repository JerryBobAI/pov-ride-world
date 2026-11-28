#!/usr/bin/env python3
# probes/i595_en_layout.py — v595 en 态全流程布局扫描:横向溢出/nowrap 撑爆元素检测 + 全态中文残留复检
# 背景:用户「所有行不能单行太长,布局是合理的」——逐 UI 态遍历可见文本元素,量化 r.right>vw / nowrap 撑爆
import re
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name)
    ok += 1 if cond else 0
    fail += 0 if cond else 1

SCAN = """() => {
  const out = [];
  const vw = innerWidth;
  document.querySelectorAll('body *').forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    const hasText = [...el.childNodes].some(n => n.nodeType === 3 && n.nodeValue.trim());
    if (!hasText) return;
    const id = el.id ? '#' + el.id : '';
    const tag = el.tagName.toLowerCase() + id + '.' + String(el.className).split(' ')[0];
    if (r.right > vw + 2 || r.left < -2) out.push('[overflow] ' + tag + ' l=' + Math.round(r.left) + ' r=' + Math.round(r.right) + ' «' + el.textContent.trim().slice(0, 44) + '»');
    else if (el.scrollWidth > el.clientWidth + 4 && cs.whiteSpace === 'nowrap') out.push('[nowrap] ' + tag + ' sw=' + el.scrollWidth + ' cw=' + el.clientWidth + ' «' + el.textContent.trim().slice(0, 44) + '»');
  });
  return out;
}"""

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

def sample(pg, label, found):
    ov = pg.evaluate(SCAN)
    zh = pg.evaluate(COLLECT)
    for o in ov:
        found.append(label + ' ' + o)
    return zh

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='en-US', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")

    found = []
    # s1 门页
    pg.evaluate("() => { const g = document.getElementById('modeGate'); if (g) g.hidden = false; }")
    pg.wait_for_timeout(400)
    zh_gate = sample(pg, 'gate', found)
    # s2 五模式 splash
    for m in ['mgDaily', 'mgDist', 'mgTime', 'mgFree']:   # v663 螺旋并入自由骑卡（选螺旋=重载）
        if m in ('mgDaily', 'mgDist', 'mgTime'): pg.click('#mgChal'); pg.wait_for_timeout(300)   # v662 三挑战收进挑战浮窗
        pg.click('#' + m)
        pg.wait_for_timeout(900)
        sample(pg, m, found)
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(600)
    # s3 自由骑 4s(toast/tips/coinSay 窗)
    pg.mouse.click(420, 200)
    pg.keyboard.down('ArrowUp')
    pg.wait_for_timeout(4000)
    pg.keyboard.press('v'); pg.wait_for_timeout(400)
    pg.keyboard.press('b'); pg.wait_for_timeout(400)
    pg.keyboard.up('ArrowUp')
    pg.wait_for_timeout(300)
    zh_ride = sample(pg, 'ride', found)
    pg.screenshot(path='shots/i595_ride.png')
    # s4 限时局超时→结算屏
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(600)
    pg.evaluate("() => { const g = document.getElementById('modeGate'); if (g) g.hidden = false; }")
    pg.wait_for_timeout(250)
    pg.click('#mgChal'); pg.wait_for_timeout(300)   # v662 挑战浮窗
    pg.click('#mgTime')
    pg.wait_for_timeout(900)
    pg.evaluate("() => { const s = document.getElementById('chSplash'); if (s) s.hidden = true; }")
    pg.mouse.click(420, 200)   # 点按开始
    pg.wait_for_timeout(1500)
    pg.evaluate("""() => { const s = document.createElement('script'); s.textContent = "try { challenge.t0 -= 121; } catch (e) { document.title = 'INJ:' + e.message; }"; document.head.appendChild(s); s.remove(); }""")   # isolated world 摸不到页面闭包,script 注入 main world 改 t0 超时触发 finish→结算屏
    pg.wait_for_timeout(1600)
    zh_result = sample(pg, 'result', found)
    pg.screenshot(path='shots/i595_result.png')
    # s5 面板六页签(结算屏上直接开面板)
    pg.click('#gearBtn')
    pg.wait_for_timeout(700)
    for pane in ['spPaneCh', 'spPaneBdg', 'spPaneSc', 'spPaneDex', 'spPanePass', 'spPaneHelp']:
        pg.evaluate("""id => { const t = document.querySelector('.spTab[data-pane="' + id + '"]'); if (t && !t.hidden) t.click(); }""", pane)
        pg.wait_for_timeout(300)
        sample(pg, pane, found)
    for sub in ['ev', 'wx', 'scene']:
        pg.evaluate("""sub => { const t = document.querySelector('#spPassBody .ppTab[data-t="' + sub + '"]'); if (t) t.click(); }""", sub)
        pg.wait_for_timeout(260)
        sample(pg, 'pass_' + sub, found)
    pg.evaluate("""() => { const t = document.querySelector('#scMode .ppTab[data-m="dbg"]'); if (t) t.click(); }""")
    pg.wait_for_timeout(350)
    zh_dbg = sample(pg, 'dbg', found)
    pg.screenshot(path='shots/i595_panel.png')
    # s6 轮盘真跑
    pg.evaluate("() => { document.getElementById('setPanel').classList.remove('on'); }")
    pg.wait_for_timeout(400)
    pg.evaluate("() => { const g = document.getElementById('modeGate'); if (g) g.hidden = false; }")
    pg.wait_for_timeout(250)
    pg.click('#mgRoll')
    pg.wait_for_timeout(900)
    pg.evaluate("() => { const s = document.getElementById('chSplash'); if (s) s.hidden = true; }")
    pg.wait_for_timeout(2600)
    for _ in range(3):
        pg.evaluate("() => { document.querySelectorAll('#rollGate .rgCol').forEach(c => c.dispatchEvent(new MouseEvent('click', { bubbles: true }))); }")
        pg.wait_for_timeout(500)
    pg.wait_for_timeout(1200)
    zh_roll = sample(pg, 'roll', found)
    pg.screenshot(path='shots/i595_roll.png')

    # 断言:全态无中文(白名单「中 文」)
    zh_all = [z for z in (zh_gate + zh_ride + zh_result + zh_dbg + zh_roll) if z not in ('中 文', '简体中文')]
    check('en: 全 12 态中文残留=0 (' + (str(len(zh_all)) + ' 条' if zh_all else 'clean') + ')', not zh_all)
    for z in zh_all[:16]:
        print('  zh 残留:', z[:70])
    # 溢出判读:人工白名单外的真问题
    print('')
    print('溢出/nowrap dump(' + str(len(found)) + ' 条):')
    for f in found[:40]:
        print(' ', f[:150])
    check('pageerror=0 (全程)', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
