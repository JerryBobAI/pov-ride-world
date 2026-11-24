#!/usr/bin/env python3
# probes/i18n_b2.py — v588 B2 审计:en 态自由骑真跑+HUD 层中文残留采集(排除 B3/B4 未迁面板)
import re
import sys
from playwright.sync_api import sync_playwright

BASE = 'http://localhost:8123/index.html?nogate=1'
ok = fail = 0

def check(name, cond):
    global ok, fail
    print(('PASS' if cond else 'FAIL') + '  ' + name)
    ok += 1 if cond else 0
    fail += 0 if cond else 1

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    ctx = b.new_context(locale='en-US', viewport={'width': 844, 'height': 390})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE, wait_until='domcontentloaded')
    pg.wait_for_timeout(2000)
    # 开局:首触开跑(v387)+方向键驱动
    pg.mouse.click(420, 200)
    pg.keyboard.down('ArrowUp')
    pg.wait_for_timeout(4000)
    # 触发反馈链:V 手感/G 驾驶/B 平稳(每次间隔>toast 最短可采期)
    pg.keyboard.press('v'); pg.wait_for_timeout(400)
    got_feel = pg.evaluate("document.getElementById('toast').textContent")
    pg.keyboard.press('v'); pg.wait_for_timeout(400)
    pg.keyboard.press('b'); pg.wait_for_timeout(400)
    got_gentle = pg.evaluate("document.getElementById('toast').textContent")
    pg.keyboard.up('ArrowUp')
    pg.wait_for_timeout(600)

    zones = pg.evaluate("""(() => {
      const ids = ['tips', 'toast', 'coinSay', 'freeBanner', 'chBanner', 'chSplash', 'warnfx', 'biomeWrap', 'biomeSub', 'tipsDetail', 'bombFlash', 'portalFlash', 'recHud'];
      const out = {};
      ids.forEach(function(id) { const e = document.getElementById(id); if (e) out[id] = e.textContent; });
      out['title'] = document.title;
      out['feelBtn'] = document.getElementById('feelBtn') ? document.getElementById('feelBtn').textContent : '';
      return out;
    })()""")
    zh_all = []
    for k, v in zones.items():
        for w in re.findall(r'[一-鿿]+', v):
            zh_all.append(k + ':' + w)
    # 白名单:语言段「中 文」按钮=语言本名惯例不翻
    check('en: title 无中文 (' + zones.get('title', '') + ')', not re.search(r'[一-鿿]', zones.get('title', '')))
    check('en: feelBtn 无中文 (' + zones.get('feelBtn', '') + ')', not re.search(r'[一-鿿]', zones.get('feelBtn', '')))
    check('en: V 键 toast 英文 (' + got_feel[:50] + ')', got_feel and not re.search(r'[一-鿿]', got_feel))
    check('en: B 键 toast 英文 (' + got_gentle[:50] + ')', got_gentle and not re.search(r'[一-鿿]', got_gentle))
    check('en: HUD 全区中文残留=' + (str(zh_all[:10]) if zh_all else '0'), not zh_all)
    check('pageerror=0', not errs)
    if errs:
        print('ERRORS:', errs[:3])
    b.close()

print('')
print('%d PASS / %d FAIL' % (ok, fail))
sys.exit(1 if fail else 0)
