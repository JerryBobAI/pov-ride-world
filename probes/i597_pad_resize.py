#!/usr/bin/env python3
# probes/i597_pad_resize.py — v597 桌面驾驶轮盘 resize 重锚换边复验
# 背景:用户网页端截图「这两个怎么冲在一起了」——resize() 重锚常量是 v561 换边前旧位,
#       桌面键盘按住 W/A(轮盘常驻 on)+窗口 resize→speedPad 被搬回左下 44px 与 steerPad 左下 84px 叠死
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

PAD_PROBE = """() => {
  const r = id => { const el = document.getElementById(id); const b = el.getBoundingClientRect();
    return { on: el.classList.contains('on'), l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom) }; };
  return { speed: r('speedPad'), steer: r('steerPad'), vw: innerWidth, vh: innerHeight };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='en-US', viewport={'width': 1200, 'height': 800})   # 桌面比例
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")
    # 进自由骑
    pg.evaluate("() => { const g = document.getElementById('modeGate'); if (g) g.hidden = false; }")
    pg.click('#mgFree')
    pg.wait_for_timeout(900)
    pg.evaluate("() => { const s = document.getElementById('chSplash'); if (s) s.hidden = true; }")
    pg.mouse.click(600, 400)
    pg.wait_for_timeout(300)

    # 桌面键盘态:按住 W(调速)+A(转向)→两轮盘 on(浮动锚=按下点,桌面键盘走固定锚分支)
    pg.keyboard.down('w')
    pg.keyboard.down('a')
    pg.wait_for_timeout(600)
    d = pg.evaluate(PAD_PROBE)
    print('按键中:', d)
    check('键盘 W/A: 两轮盘均 on', d['speed']['on'] and d['steer']['on'], str(d))

    # 触发 resize(用户拖窗口/进全屏等价)——重锚分支 pid===-1 恒真(桌面无触屏按住)
    pg.set_viewport_size({'width': 1100, 'height': 760})
    pg.wait_for_timeout(500)
    d2 = pg.evaluate(PAD_PROBE)
    print('resize 后:', d2)
    check('resize: speedPad 回右下(l > vw-120)', d2['speed']['l'] > d2['vw'] - 120, str(d2['speed']))
    check('resize: steerPad 在左下(l < 120)', d2['steer']['l'] < 120, str(d2['steer']))
    sep = d2['speed']['l'] - d2['steer']['r']
    check(f'resize: 两轮盘不相交(间距 {sep}px ≥ 0)', sep >= 0, str(d2))
    # 再 resize 一次(幂等)
    pg.set_viewport_size({'width': 1280, 'height': 820})
    pg.wait_for_timeout(500)
    d3 = pg.evaluate(PAD_PROBE)
    sep3 = d3['speed']['l'] - d3['steer']['r']
    check(f'二次 resize: 仍不相交(间距 {sep3}px ≥ 0)', sep3 >= 0, str(d3))
    pg.screenshot(path='shots/i597_pads_desktop.png')

    check('pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    pg.keyboard.up('w')
    pg.keyboard.up('a')
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
