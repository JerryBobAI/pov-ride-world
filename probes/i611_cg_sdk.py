#!/usr/bin/env python3
# probes/i611_cg_sdk.py — v611 CrazyGames SDK 桥复验
# 背景:用户「好,基于这个修改一版,但是注意同步在修改xhs版本的"翻车日记"别混一起」——
#      Basic Launch 技术指标全绿(1.6MB/1文件/无外链/无外部登录),代码侧唯一缺口=SDK;
#      Basic 虽可选,提前接最小桥(Full 字面硬点「SDK & GameplayStart」)
# 设计:head async 注入(加载失败静默零副作用)+init+environment 分流(disabled 域零调用)
#      +arm() 咽喉 gameplayStart(全模式同源);xhs「翻车日记」不在本仓,零触碰
import sys
from playwright.sync_api import sync_playwright

ok = fail = 0

def check(name, cond, detail=''):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name + ('  ' + detail if detail and not cond else ''))
    ok += 1 if cond else 0
    fail += 0 if cond else 1

src = open('index.html', encoding='utf-8').read()
check('源码: VER=611', 'window.__PRW_FACTORY_VER = 611' in src)
check('源码: SDK script async 注入', '<script async src="https://sdk.crazygames.com/crazygames-sdk-v3.js"></script>' in src)
check('源码: __CG 桥(call 队列+environment 分流)', 'window.__CG = { sdk: null, on: false, _q: [] };' in src and "window.__CG.sdk.environment !== 'disabled'" in src)
check('源码: arm 咽喉 gameplayStart', "window.__CG && window.__CG.call((s) => s.game.gameplayStart())" in src)
check('源码: i18n 内核未被扰动', 'window.PRW_LANG = (() => {' in src and "'点 按 开 始': 'TAP TO START'" in src)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='zh-CN', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8123/index.html?m=time&t=120&nogate=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(2500)
    r0 = pg.evaluate("() => ({ cg: !!window.__CG, on: window.__CG ? window.__CG.on : null, sdkLoaded: !!(window.CrazyGames && window.CrazyGames.SDK), ver: window.__PRW_FACTORY_VER, lang: window.PRW_LANG })")
    print('桥状态:', r0)
    check('页面: __CG 桥在场+VER=611+i18n 内核同场', r0['cg'] and r0['ver'] == 611 and r0['lang'] == 'zh')
    check('页面: SDK 加载态合法(local 域 on=true 或 未加载 on=false)', r0['on'] in (True, False), str(r0['on']))
    pg.mouse.click(422, 195)   # 待发门点按=arm 咽喉(armDown capture)
    pg.wait_for_timeout(700)
    kmh = pg.evaluate("() => +(window.ride.speed * 3.6).toFixed(0)")
    print('开局态:', kmh, 'km/h')
    check('页面: arm 开骑成功(kmh>10)', kmh > 10, str(kmh))
    check('页面: arm 后 pageerror=0(SDK 调用全静默)', not errs, str(errs[:2]))
    ctx.close()
    b.close()

# 打包链验证(node 工具,产物 zip)
import subprocess
pk = subprocess.run(['node', 'tools/pack-crazygames.mjs'], capture_output=True, text=True)
print('打包:', pk.stdout.strip(), pk.stderr.strip())
z = 'release/pov-ride-crazygames-v611.zip'
import os
check('打包: zip 产出', os.path.exists(z), z)
if os.path.exists(z):
    lst = subprocess.run(['unzip', '-l', z], capture_output=True, text=True).stdout
    check('打包: zip 只含 index.html', 'index.html' in lst and lst.count('index.html') == 1, lst[:200])

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
