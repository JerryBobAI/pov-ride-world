#!/usr/bin/env python3
# probes/i603_speedline_fade.py — v603 速度线高速退场复验(v606 口径更新:形态经 v605 quad 条带→v606 绒毛光丝两轮,公式断言跟随当前版)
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
check('源码: v606 绒毛光丝公式存在(退场公式已随形态演进移除)', 'Math.min(0.05 + blurT * 0.20, 0.22)' in src)
check('源码: VER≥603(顺延口径)', (lambda m: m and int(m.group(1)) >= 603)(__import__('re').search(r'window\.__PRW_FACTORY_VER = (\d+)', open('index.html', encoding='utf-8').read())))

# 数学复算:v605 条带 opacity 曲线关键点(线性+帽)
def opacity(blurT):
    if blurT < 0.02: return 0.0
    return min(0.05 + blurT * 0.20, 0.22)

check('复算: 300km/h(bt=0.444) 条带 0.139', abs(opacity(0.444) - 0.1388) < 1e-3, str(opacity(0.444)))
check('复算: 极速 404(bt=264/360) 条带 0.197(不再退场=条带是高速主角)', abs(opacity((404 - 140) / 360) - 0.1967) < 1e-3, str(opacity((404 - 140) / 360)))
check('复算: 帽 0.22 封顶', opacity(1.0) == 0.22, str(opacity(1.0)))
check('复算: 190km/h(bt=51/360) 细条克制 0.078', abs(opacity((191 - 140) / 360) - 0.0783) < 1e-3, str(opacity((191 - 140) / 360)))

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
