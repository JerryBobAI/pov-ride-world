#!/usr/bin/env python3
# probes/i605_ribbon_streaks.py — v605 穿越时空条带复验(v606 口径更新:绒毛光丝形态)
# 演进: v605 quad 条带(用户「太粗+很假」翻车:亮场景 additive 死白纸条块)
#       → v606 绒毛光丝:宽度减半 0.22→0.92m+钟形高斯贴图(峰 0.85 无死白/纵横双柔淡出)
#         +锥形尾端收 40%+条带随机亮度 0.4~1.0+opacity 帽 0.22(用户「像雪花柔柔的、绒毛柔柔的,然后拉丝」)
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

src = open('index.html', encoding='utf-8').read()
check('源码: VER≥606(顺延口径)', (lambda m: m and int(m.group(1)) >= 606)(__import__('re').search(r'window\.__PRW_FACTORY_VER = (\d+)', src)))
check('源码: 条带池 Mesh(非 LineSegments)', 'const speedLines = new THREE.Mesh(slGeo, slMat);' in src and 'THREE.LineSegments(slGeo, slMat)' not in src)
check('源码: 钟形绒毛贴图(峰 0.85 无死白,双柔 stop)', "gx.addColorStop(0.5, 'rgba(0,0,0,.85)')" in src and "gy.addColorStop(1, 'rgba(255,255,255,0)')" in src)
check('源码: 纵向两端柔淡出(头 0.9/中 0.5/尾 0)', "gy.addColorStop(0, 'rgba(255,255,255,.9)'); gy.addColorStop(0.45, 'rgba(255,255,255,.5)');" in src)
check('源码: opacity 绒毛曲线 min(0.05+0.20t, 0.22)', 'Math.min(0.05 + blurT * 0.20, 0.22)' in src)
check('源码: v605 宽版公式已移除', 'Math.min(0.06 + blurT * 0.30, 0.34)' not in src and 'const half = (0.45 + blurT * 1.9) * 0.5;' not in src)
check('源码: 宽度减半 0.22→0.92m', 'const half = (0.22 + blurT * 0.96) * 0.5;' in src)
check('源码: 锥形尾端收 40%(矩形=纸条假感主源)', 'const txw = sx * 0.4, tzw = sz * 0.4;' in src)
check('源码: 条带随机亮度(vertexColors+lum 0.4~1.0)', 'vertexColors: true' in src and '0.4 + slRand() * 0.6' in src)
check('源码: 屏幕切向 billboard(cross(up,视线) 水平归一)', 'let sx = hz - cz, sz = -(hx - cx);' in src)

# 数学复算:opacity/宽度曲线关键点(blurT 精确分数口径)
def opacity(bt):
    return 0 if bt < 0.02 else min(0.05 + bt * 0.20, 0.22)

check('复算: 190km/h(bt=51/360) opacity≈0.078 细条克制', abs(opacity((191 - 140) / 360) - 0.0783) < 1e-3, str(opacity((191 - 140) / 360)))
check('复算: 300km/h(bt=0.444) opacity≈0.139', abs(opacity(0.444) - 0.1388) < 1e-3, str(opacity(0.444)))
check('复算: 极速 404(bt=264/360≈0.7333) opacity≈0.197', abs(opacity((404 - 140) / 360) - 0.1967) < 1e-3, str(opacity((404 - 140) / 360)))
check('复算: 帽 0.22 封顶', opacity(1.0) == 0.22, str(opacity(1.0)))
def half_w(bt):
    return (0.22 + bt * 0.96) * 0.5
check('复算: 半宽 0.11m(静止)→0.462m(极速),全宽 0.92m(=v605 1.84m 一半)', abs(half_w(0) - 0.11) < 1e-9 and abs(half_w((404 - 140) / 360) - 0.462) < 1e-3, f'{half_w((404 - 140) / 360):.4f}')
check('复算: 极速实际最亮≈0.197×0.85(贴图峰)×亮度1.0≈0.167(绒毛不死白)', abs(0.1967 * 0.85 - 0.167) < 5e-3)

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
      return sl ? { isMesh: sl.isMesh, op: +sl.material.opacity.toFixed(3), verts: sl.geometry.attributes.position.count,
                    hasColor: !!(sl.geometry.attributes.color && sl.geometry.attributes.color.itemSize === 3), vc: sl.material.vertexColors } : null;
    }"""

    pg.evaluate("() => { window.ride.setSpeed(112.2); }")
    pg.wait_for_timeout(4500)
    r1 = pg.evaluate(FIND)
    kmh1 = pg.evaluate("() => +(window.ride.speed * 3.6).toFixed(0)")
    print(f'极速态: {kmh1}km/h', r1)
    check('页面: 极速条带 Mesh 在场(1040 顶点+color attr+vertexColors)', r1 and r1['isMesh'] and r1['verts'] == 1040 and r1['hasColor'] and r1['vc'], str(r1))
    check('页面: 极速 opacity≈0.197(公式实测吻合)', r1 and abs(r1['op'] - 0.197) < 0.01, str(r1 and r1['op']))

    pg.evaluate("() => { window.ride.setSpeed(53); }")
    pg.wait_for_timeout(4200)
    r2 = pg.evaluate(FIND)
    kmh2 = pg.evaluate("() => +(window.ride.speed * 3.6).toFixed(0)")
    print(f'中速态: {kmh2}km/h', r2)
    check('页面: 中速 opacity≈0.078(细条克制)', r2 and 0.05 < r2['op'] < 0.11, str(r2 and r2['op']))

    check('pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
