#!/usr/bin/env python3
# probes/i605_ribbon_streaks.py — 速度拉丝形态复验(v609 口径:羽毛状重建)
# 演进: v605 quad 条带(粗/假翻车) → v606 绒毛(整体裁决不如之前) → v608 回退 v604
#       → v609 羽毛状(用户「竖着拉丝不能那么细,得是那种模糊的羽毛状…朦胧自然,穿越时空的速度感」):
#         v606 骨架回归(宽 0.22→0.92m/锥形/随机亮度/opacity 帽 0.22)+贴图升级四段羽状——
#         细亮核(±10%, 0.9)+羽区缓散(0.28)+羽缘近透(0.05):视觉主体细而边缘朦胧=羽毛感
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

src = open('index.html', encoding='utf-8').read()
check('源码: VER=609', 'window.__PRW_FACTORY_VER = 609' in src)
check('源码: 条带池 Mesh(非 LineSegments)', 'const speedLines = new THREE.Mesh(slGeo, slMat);' in src and 'THREE.LineSegments(slGeo, slMat)' not in src)
check('源码: 羽毛四段贴图(核 0.9/羽 0.28/缘 0.05/透 0)', "gx.addColorStop(0.5, 'rgba(0,0,0,.9)')" in src and "gx.addColorStop(0.32, 'rgba(0,0,0,.28)')" in src and "gx.addColorStop(0.14, 'rgba(0,0,0,.05)')" in src)
check('源码: 纵向两端柔淡出(头 0.9/中 0.5/尾 0)', "gy.addColorStop(0, 'rgba(255,255,255,.9)'); gy.addColorStop(0.45, 'rgba(255,255,255,.5)');" in src)
check('源码: opacity 曲线 min(0.05+0.20t, 0.22)', 'Math.min(0.05 + blurT * 0.20, 0.22)' in src)
check('源码: 条带宽 0.22→0.92m', 'const half = (0.22 + blurT * 0.96) * 0.5;' in src)
check('源码: 锥形尾端收 40%+随机亮度', 'const txw = sx * 0.4, tzw = sz * 0.4;' in src and '0.4 + slRand() * 0.6' in src)
check('源码: 屏幕切向 billboard', 'let sx = hz - cz, sz = -(hx - cx);' in src)

# 数学复算:opacity/宽度/亮核视觉宽度
def opacity(bt):
    return 0 if bt < 0.02 else min(0.05 + bt * 0.20, 0.22)
check('复算: 极速 404(bt=264/360) opacity≈0.197', abs(opacity((404 - 140) / 360) - 0.1967) < 1e-3, str(opacity((404 - 140) / 360)))
check('复算: 帽 0.22 封顶', opacity(1.0) == 0.22, str(opacity(1.0)))
def half_w(bt):
    return (0.22 + bt * 0.96) * 0.5
check('复算: 半宽 0.11m→0.462m(极速)', abs(half_w(0) - 0.11) < 1e-9 and abs(half_w((404 - 140) / 360) - 0.462) < 1e-3)
check('复算: 亮核视觉宽=全宽×0.36(±0.32 停靠点)≈0.33m@极速——细而朦胧', abs(half_w((404 - 140) / 360) * 2 * 0.36 - 0.333) < 0.01)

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
    pg.evaluate("() => { window.ride.setS(2150); window.ride.setWeather(9); }")
    pg.wait_for_timeout(2500)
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
    check('页面: 极速条带在场(1040 顶点+color+vertexColors)', r1 and r1['isMesh'] and r1['verts'] == 1040 and r1['hasColor'] and r1['vc'], str(r1))
    check('页面: 极速 opacity≈0.197', r1 and abs(r1['op'] - 0.197) < 0.01, str(r1 and r1['op']))
    check('pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
