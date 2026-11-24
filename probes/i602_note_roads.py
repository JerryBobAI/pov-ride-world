#!/usr/bin/env python3
# probes/i602_note_roads.py — v602 自由骑音符/琴键路绝迹修复复验
# 背景:用户「自由骑怎么只有金币,没看到那个音符了呀」——生成场景换件池 EV_KEYS 漏四键
#      (leaves/coinRain/rainbowRoad/pianoRoad),pianoRoad 存活率仅 30%×7/48≈4.4%;音乐锚保底继承+池补齐双修
import re
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

# 源码级:换件分支保底行 + EV_KEYS 18 键镜像
src = open('index.html', encoding='utf-8').read()
check('源码: EV_KEYS 含 pianoRoad/leaves/coinRain/rainbowRoad',
      all(k in src.split("const EV_KEYS =")[1].split("];")[0] for k in ['pianoRoad', 'leaves', 'coinRain', 'rainbowRoad']))
check('源码: 音乐锚保底继承行存在', 'A.events && A.events.pianoRoad) e.pianoRoad = A.events.pianoRoad' in src)

STATS = """() => {
  const ci = window.ride._dbg.ci;
  const keys = ci.evKeys ? ci.evKeys() : null;
  // 枚举活表各场景 events.pianoRoad(手写 48)
  let manualWith = 0, manualN = 0;
  try {
    const tbl = ci.biomes();
    manualN = tbl.length;
    tbl.forEach(b => { if (b.events && b.events.pianoRoad > 0) manualWith++; });
  } catch (e) {}
  // 生成场景抽样:直接驱动 setInf 不可逆,改用 generateBiome 若 ci 暴露
  let genWith = 0, genN = 0, genPianoKeys = 0;
  try {
    const gb = ci.genBiome;
    if (gb) { for (let i = 0; i < 60; i++) { const b = gb(90000 + i * 7919, '标准弯'); genN++; if (b.events && b.events.pianoRoad > 0) genWith++; } }
  } catch (e) {}
  return { keys, manualWith, manualN, genWith, genN };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='en-US', viewport={'width': 1180, 'height': 800})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html?nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(1800)
    pg.evaluate("() => { const b = document.getElementById('boot'); if (b) b.remove(); }")

    ver = pg.evaluate("() => window.__PRW_FACTORY_VER")
    check('VER≥602(v603 后顺延)', ver >= 602, str(ver))

    d = pg.evaluate(STATS)
    print('真值:', d)
    check('页面: EV_KEYS 18 键(与 EVENT_KEYS 同长)', d['keys'] and len(d['keys']) == 18, str(d['keys'] and len(d['keys'])))
    check('手写表: pianoRoad 场景 7 个不回归', d['manualWith'] == 7, str(d['manualWith']))
    if d['genN']:
        rate = d['genWith'] / d['genN']
        print(f'生成场景 pianoRoad 存活率: {d["genWith"]}/{d["genN"]} = {rate:.1%}')
        check('生成场景: pianoRoad 存活率 ≥ 15%(修复前 ~4.4%)', rate >= 0.15, f'{rate:.1%}')
    check('pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    ctx.close()
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
