#!/usr/bin/env python3
# v701 滞空对比探针——用户「跳起来之后要扎的时候就很快落地,跟电脑上区分按键滞空好像不一样」
# 实锤口径：jumpY+=jumpVy*dt(13551)=dt 制,滞空物理 vy12/g22≈1.09s 桌面手机同参——本探针证「扎(真入口 balloonStrike)不改滞空」
# A 组纯跳 vs B 组跳+中途扎(strike 窗 jumpY≥1.8),各 3 跳取均值,断言差 <150ms
import time
from playwright.sync_api import sync_playwright

PORT = 8123

def airtime_ms(page, with_strike):
    t = page.evaluate("""(() => new Promise(res => {
      const st = () => window.ride._dbg.state;
      window.ride.traps().jump();
      const iv = setInterval(() => {
        if (st().jumpAir && st().jumpY >= 1.8 && !window.__struck && %d) { window.__struck = true; window.ride.traps().strike(); }
        if (!st().jumpAir) { clearInterval(iv); res(window.__t0 !== undefined ? performance.now() - window.__t0 : 0); }
        else if (window.__t0 === undefined) window.__t0 = performance.now();
      }, 16);
    }))""" % (1 if with_strike else 0))
    return t

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=metal'])
    pg = b.new_page(viewport={'width': 1280, 'height': 800})
    pg.goto(f"http://127.0.0.1:{PORT}/index.html?m=free&v={int(time.time()*1000)}",
            wait_until='domcontentloaded', timeout=60000)
    pg.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    pg.evaluate("window.ride._dbg.challenge.arm()")
    pg.wait_for_timeout(600)
    out = {}
    for tag, ws in [('A_pure', False), ('B_strike', True)]:
        runs = []
        for i in range(3):
            pg.evaluate("window.__t0 = undefined; window.__struck = false")
            ms = airtime_ms(pg, ws)
            runs.append(round(ms))
            pg.wait_for_timeout(400)
        out[tag] = runs
    diff = sum(out['B_strike']) / 3 - sum(out['A_pure']) / 3
    ok = abs(diff) < 150
    print(f"A_pure   3 跳滞空 ms: {out['A_pure']}")
    print(f"B_strike 3 跳滞空 ms: {out['B_strike']}  (jumpY≥1.8 时 strike)")
    print(f"{'PASS' if ok else 'FAIL'} 均值差 {diff:+.0f}ms (阈值 ±150)")
    b.close()
