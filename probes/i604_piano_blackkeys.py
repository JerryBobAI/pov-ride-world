#!/usr/bin/env python3
# probes/i604_piano_blackkeys.py — v604 琴键路黑键列缝短块复验
# 背景:用户「琴键路画的不像琴键,还是有点乱」——v449 后黑键仍是整格横带=黑白斑马纹
# 修:黑键改列缝短块(真钢琴俯视形态)——块骑白键列缝 1,2,4,5,6 上、跨 g|g+1 格界线居中,
#    宽 KW*0.62、纵长 PX*0.56(真钢琴黑键纵长只占键格一半多)
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

src = open('index.html', encoding='utf-8').read()
check('源码: VER=604', 'window.__PRW_FACTORY_VER = 604' in src)
check('源码: 黑键列缝短块公式存在', 'x.fillRect(seam * KW - KW * 0.31, (g + 1) * PX - PX * 0.28, KW * 0.62, PX * 0.56)' in src)
check('源码: 黑键半音序判定 {1,3,6,8,10}', 'oct === 1 || oct === 3 || oct === 6 || oct === 8 || oct === 10' in src)

# 数学复算:缝号映射 + 形态参数(真钢琴 12 半音序黑键骑缝位置)
check('源码: 缝号查表 {1:1,3:2,6:4,8:5,10:6} (初版三元式缝5/7/9超缝数——A#画丢G#出界)', 'const seam = {1: 1, 3: 2, 6: 4, 8: 5, 10: 6}[oct];' in src)

expect = {1: 1, 3: 2, 6: 4, 8: 5, 10: 6}   # C#骑缝1(C-D)/D#骑缝2(D-E)/F#骑缝4(F-G)/G#骑缝5(G-A)/A#骑缝6(A-B)
check('复算: 五黑键缝号全在 1~6 内(共 6 条缝)', all(1 <= v <= 6 for v in expect.values()), str(expect))
KW = 128 / 7; PX = 44
blk_w, blk_h = KW * 0.62, PX * 0.56
check('复算: 黑键宽 0.62KW≈11px 块缘不出相邻缝(0.31+0.62<1)', abs(blk_w - 11.34) < 0.1 and 0.31 + 0.62 < 1)
check('复算: 黑键纵长 0.56PX≈25px<整格(非斑马带)', blk_h < PX and blk_h > PX * 0.5, f'{blk_h:.1f}px')

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='zh-CN', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html?nogate=1&piano=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")
    pg.evaluate("() => { const s = document.getElementById('chSplash'); if (s) s.hidden = true; }")
    pg.wait_for_timeout(400)
    pg.evaluate("() => { window.ride.setSpeed(33.3); }")
    pg.wait_for_timeout(2600)
    r = pg.evaluate("() => ({ s: +window.ride.s.toFixed(0), biome: window.ride.biome })")
    print('落位:', r)
    check('页面: ?piano=1 落位第 1 键路上板段(s≈229745±60)', abs(r['s'] - 229745) < 60, str(r['s']))
    check('页面: 场景=钟楼小镇(第 1 键路锚)', r['biome'] == '钟楼小镇', str(r['biome']))
    check('pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
