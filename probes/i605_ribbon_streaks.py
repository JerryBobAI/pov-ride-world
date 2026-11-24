#!/usr/bin/env python3
# probes/i605_ribbon_streaks.py — v605 速度拉丝穿越时空形态复验
# 背景:用户 v603 后仍不满意「拉丝是不是越改越差了…要没那么细的拉丝,但边缘又有点模糊,像穿越时空的那种模糊感」
# 修:speedLines 从 1px LineSegments(WebGL 硬边,柔边不可能)改 260 条宽幅 quad 条带——
#    横向渐变贴图(中亮脊+两侧羽化)+Additive+屏幕切向 billboard,宽 0.45→2.35m/opacity 0.06+0.30t 帽 0.34 随 blurT 抬升
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

src = open('index.html', encoding='utf-8').read()
check('源码: VER=605', 'window.__PRW_FACTORY_VER = 605' in src)
check('源码: 条带池 Mesh(非 LineSegments)', 'const speedLines = new THREE.Mesh(slGeo, slMat);' in src and 'THREE.LineSegments(slGeo, slMat)' not in src)
check('源码: 横向渐变柔边贴图(中亮脊 0.5 白+两缘 0 alpha)', "g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.26, 'rgba(255,255,255,.55)');" in src)
check('源码: opacity 新曲线 min(0.06+0.30t, 0.34)', 'Math.min(0.06 + blurT * 0.30, 0.34)' in src)
check('源码: v603 线高速退场公式已移除', '(1 - smooth(0.45, 0.70, blurT))' not in src)
check('源码: 条带宽随 blurT 抬升', 'const half = (0.45 + blurT * 1.9) * 0.5;' in src)
check('源码: 屏幕切向 billboard(cross(up,视线) 水平归一)', 'let sx = hz - cz, sz = -(hx - cx);' in src)

# 数学复算:opacity 曲线 + 宽度曲线关键点
def opacity(bt):
    return 0 if bt < 0.02 else min(0.06 + bt * 0.30, 0.34)

check('复算: 190km/h(bt=0.073) opacity≈0.082 细条克制', abs(opacity(0.073) - 0.0819) < 1e-6, str(opacity(0.073)))
check('复算: 300km/h(bt=0.444) opacity≈0.193', abs(opacity(0.444) - 0.1932) < 1e-6, str(opacity(0.444)))
check('复算: 极速 404(bt=264/360≈0.7333) opacity≈0.280', abs(opacity((404 - 140) / 360) - 0.28) < 1e-6, str(opacity((404 - 140) / 360)))
check('复算: 帽 0.34 封顶(bt≥0.933)', opacity(1.0) == 0.34, str(opacity(1.0)))
def half_w(bt):
    return (0.45 + bt * 1.9) * 0.5
check('复算: 半宽 0.225m(静止)→0.921m(极速 bt=0.733),全宽 1.84m 光带', abs(half_w(0) - 0.225) < 1e-9 and abs(half_w(0.733) - 0.92135) < 1e-4, f'{half_w(0.733):.4f}')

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
    pg.evaluate("() => { window.ride.setS(2300); window.ride.setWeather(4); }")
    pg.wait_for_timeout(600)

    FIND = """() => {
      const sl = window.ride._dbg.scene.children.find(o => o.geometry && o.geometry.attributes.uv && o.geometry.attributes.position.count === 260*4);
      return sl ? { isMesh: sl.isMesh, op: +sl.material.opacity.toFixed(3), verts: sl.geometry.attributes.position.count, hasIdx: !!sl.geometry.index } : null;
    }"""

    pg.evaluate("() => { window.ride.setSpeed(112.2); }")
    pg.wait_for_timeout(4500)
    r1 = pg.evaluate(FIND)
    kmh1 = pg.evaluate("() => +(window.ride.speed * 3.6).toFixed(0)")
    print(f'极速态: {kmh1}km/h', r1)
    check('页面: 极速条带 Mesh 在场(1040 顶点+索引)', r1 and r1['isMesh'] and r1['verts'] == 1040 and r1['hasIdx'], str(r1))
    check('页面: 极速 opacity≈0.28(公式实测吻合)', r1 and abs(r1['op'] - 0.28) < 0.01, str(r1 and r1['op']))

    pg.evaluate("() => { window.ride.setSpeed(53); }")
    pg.wait_for_timeout(4200)
    r2 = pg.evaluate(FIND)
    kmh2 = pg.evaluate("() => +(window.ride.speed * 3.6).toFixed(0)")
    print(f'中速态: {kmh2}km/h', r2)
    check('页面: 中速 opacity≈0.08(细条克制)', r2 and 0.06 < r2['op'] < 0.11, str(r2 and r2['op']))

    check('pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
