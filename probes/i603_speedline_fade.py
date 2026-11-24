#!/usr/bin/env python3
# probes/i603_speedline_fade.py — v603 速度线高速退场复验
# 背景:用户 v600 后真机截图「还是那种细细的拉丝」——实锤=260 条 1px 速度线(LineSegments)在暗雾场景盖过片状拉丝
# 修:blurT≥0.45(≈302km/h) 起线性淡出、≥0.70(≈392km/h) 全隐,极速区间片状拉丝独扛
import re
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

src = open('index.html', encoding='utf-8').read()
check('源码: 高速退场公式存在', 'Math.min(0.07 + blurT * 0.16, 0.16) * (1 - smooth(0.45, 0.70, blurT))' in src)
check('源码: VER=603', 'window.__PRW_FACTORY_VER = 603' in src)

# 数学复算:平滑退场曲线关键点(smoothstep 语义)
def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def opacity(blurT):
    if blurT < 0.02: return 0.0
    return min(0.07 + blurT * 0.16, 0.16) * (1 - smooth(0.45, 0.70, blurT))

check('复算: 300km/h(bt=0.444) 线全保留', abs(opacity(0.444) - (0.07 + 0.444 * 0.16)) < 1e-9, str(opacity(0.444)))
check('复算: 392km/h(bt=0.70) 线全隐', opacity(0.70) < 1e-9, str(opacity(0.70)))
check('复算: 极速 404(bt=0.733) 线全隐', opacity((404/1 - 140) / 360) < 1e-9, str(opacity((404 - 140) / 360)))
check('复算: 350km/h(bt=0.583) 半退区间', 0 < opacity(0.583) < 0.10, str(opacity(0.583)))

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='zh-CN', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")
    pg.evaluate("() => { const g = document.getElementById('modeGate'); if (g) g.hidden = false; }")
    pg.click('#mgFree')
    pg.wait_for_timeout(900)
    pg.evaluate("() => { const s = document.getElementById('chSplash'); if (s) s.hidden = true; }")
    pg.mouse.click(420, 200)
    pg.wait_for_timeout(400)
    pg.evaluate("() => { window.ride.setSpeed(112.2); }")
    pg.wait_for_timeout(4500)
    r = pg.evaluate("() => ({ kmh: +(window.ride.speed * 3.6).toFixed(0), blur: window.ride.blur })")
    print('极速态:', r)
    check('页面: 极速 blur 帽满 0.30(拉丝独扛)', r['blur'] == 0.3 and r['kmh'] > 390, str(r))
    check('pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
