#!/usr/bin/env python3
# probes/i607_weather_streak_speed.py — v607 天气雨丝随车速拉伸复验
# 背景:用户真机极速截图「天上那个白白的细点虚线的虚丝拉丝,看着很奇怪,这个你没改吗」
# 根因:雨丝长度是静态倍数(streak 3.6~4.6×基准≈0.16m≈0.6m),极速骑行粒子相对相机扫速
#      ≈112m/s,60fps 帧间位移 1.9m/30fps 3.7m 远超丝长=离散虚线点串(与 v605~606 速度条带无关,是天气层)
# 修:streak 乘 (1+8·speedNorm)——极速丝长 5.2~6.2m 覆盖 30fps 帧间扫距=连续雨幕,低速倍数≈2 逼近原观感
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

src = open('index.html', encoding='utf-8').read()
check('源码: VER≥607(顺延口径)', (lambda m: m and int(m.group(1)) >= 607)(__import__('re').search(r'window\.__PRW_FACTORY_VER = (\d+)', open('index.html', encoding='utf-8').read())))
check('源码: 主层随速拉伸 (1+8·speedNorm)', 'weatherNow.streak * (1 + speedNorm * 8)' in src)
check('源码: 副层随速拉伸 (1+8·speedNorm)', 'weather2Now.streak * (1 + speedNorm * 8)' in src)
check('源码: 旧系数 K=4 已移除', '(1 + speedNorm * 4)' not in src)

# 数学复算:丝长= size×1.0(seed 中点)×0.5×streak×(1+8·speedNorm),MAX_SPEED=404/3.6
def streak_len(size, streak, kmh):
    speedNorm = (kmh / 3.6) / (404 / 3.6)
    return size * 1.0 * 0.5 * streak * (1 + 8 * speedNorm)

def gap(kmh, fps):
    return (kmh / 3.6) / fps   # 帧间扫距(车速近似,雨自速竖直分量屏幕投影占比小)

for name, size, streak in [('雨', 0.32, 3.6), ('雷暴', 0.28, 4.2), ('光雨', 0.30, 4.6), ('沙尘暴', 0.65, 1.8)]:
    L = streak_len(size, streak, 404)
    check(f'复算: {name} 极速丝长 {L:.2f}m > 30fps 帧间扫距 3.74m(连续)', L > 3.74, f'{L:.2f}')
check('复算: 120km/h 雨丝 1.26m > 30fps 帧间 1.11m(低速也连续)', streak_len(0.32, 3.6, 120) > gap(120, 30), f'{streak_len(0.32, 3.6, 120):.2f}')
check('复算: 静止 speedNorm=0 拉伸=1(原观感零扰动)', streak_len(0.32, 3.6, 0) == 0.32 * 0.5 * 3.6)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='zh-CN', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")
    pg.evaluate("() => { const s = document.getElementById('chSplash'); if (s) s.hidden = true; }")
    pg.evaluate("() => { window.ride.setS(2300); window.ride.setWeather(9); }")
    pg.wait_for_timeout(2500)
    pg.evaluate("() => { window.ride.setSpeed(112.2); }")
    pg.wait_for_timeout(6500)
    r = pg.evaluate("""() => {
      const w = window.ride._dbg.scene.children.find(o => o.material && o.material.visible !== undefined && o.geometry && o.geometry.attributes.position && !o.geometry.index);
      return { kmh: +(window.ride.speed * 3.6).toFixed(0), blur: window.ride.blur, weatherName: window.ride.weatherName || null };
    }""")
    print('极速态:', r)
    check('页面: 极速到位(kmh>390+blur 帽满)', r['kmh'] > 390 and r['blur'] == 0.3, str(r))
    check('pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
