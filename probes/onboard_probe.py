# Onboarding 探针（设计文档 baoxiehao-master-design-20261129-onboarding.md §2 验收 / SPEC 10.238）
# 用法：python3 probes/onboard_probe.py   （约 1 分钟；playwright 默认 locale=en → 文案断言按 en 态）
import threading, sys, os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Q(SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), Q); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://localhost:{srv.server_port}/index.html"
res = []
def check(name, ok, info=''):
    res.append(ok); print(('PASS ' if ok else 'FAIL ') + name + ('  ' + str(info) if info != '' else ''), flush=True)

errs = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    def fresh_page(q, ls=None, vp={"width": 844, "height": 390}):   # 手机比例 viewport（v501 手机构图口径）；全新 context（localStorage 全空）+可选预注入存档
        ctx = b.new_context(viewport=vp)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(f"[{q}] {str(e)[:260]}"))
        if ls:
            for k, v in ls.items():
                pg.add_init_script(f"try{{localStorage.setItem({k!r},{v!r})}}catch(e){{}}")
        pg.goto(f"{URL}{('?'+q) if q else ''}", wait_until="domcontentloaded")
        pg.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.ci", timeout=60000)
        return pg, ctx
    def boot_dismiss(pg):   # boot 等待页消费（无豁免参数页面盖着；点击=consume+arm 同点双消费）
        pg.wait_for_function("document.getElementById('btGo') && document.getElementById('btGo').hidden === false", timeout=60000)
        pg.click('#btGo')

    # ===== 1. 全新存档无参直进：一击进玩法 + 泰坦巨构首段 + 落 key + 解锁广播 =====
    pg, ctx = fresh_page('')
    pg.wait_for_timeout(400)
    pre = pg.evaluate("()=>({gateHidden: document.getElementById('modeGate').hidden, hold: challenge.hold, mode: challenge.mode, freeBanner: !document.getElementById('freeBanner').hidden, key: localStorage.getItem('pov.onboarded'), bio: document.getElementById('biome').textContent})")
    check('新存档直进：门页不拦截（modeGate hidden）', pre['gateHidden'] is True, pre)
    check('新存档直进：待发门武装（hold+mode=free+横幅）', pre['hold'] is True and pre['mode'] == 'free' and pre['freeBanner'], pre)
    check('新存档直进：onboarded 未落（v687 60s 毕业门槛，直进不落）', pre['key'] is None, pre['key'])
    check('新存档直进：首段=泰坦巨构（封面奇观预期兑现，zh/en 双语名）', pre['bio'] in ('泰坦巨构', 'Titan Works'), pre['bio'])
    boot_dismiss(pg)   # boot 轻触=同点 arm（hold true→false=一击真开骑）
    pg.wait_for_timeout(1600)   # boot 淡出 1.15s
    post = pg.evaluate("()=>({hold: challenge.hold, say: document.getElementById('coinSay').textContent})")
    check('新存档一击开骑：boot 轻触同点 arm（hold true→false）', post['hold'] is False, post)
    check('60s 前：无解锁广播（骑时未满=挑战未毕业）', 'Newly unlocked' not in (post['say'] or '') and '新解锁' not in (post['say'] or ''), post['say'])
    pg.evaluate("()=>{ ride._dbg.state.time = 120.2; }")   # 时间先齐（v688 组合∧：免等 120s；下帧挂点检查）
    pg.wait_for_timeout(500)
    check('120s 齐 500 币未齐：onboarded 仍未落（组合条件∧）', pg.evaluate("()=>localStorage.getItem('pov.onboarded')") is None)
    pg.evaluate("()=>{ ride._dbg.give(600); }")   # 注币 600 跨 500 线（v688 _dbg.give 注币口=scoreDelta 顶层入口；coinTotal 是块内 let 不可直注）
    try:   # 广播 pri=2（gold）>吃币 1=队列插队，但 sayBusy 播完当前条才上屏（coinSayPump 取 pri 最高）；轮询等上屏
        pg.wait_for_function("(()=>{const s=document.getElementById('coinSay').textContent||'';return s.indexOf('Newly unlocked')>=0||s.indexOf('新解锁')>=0})()", timeout=8000)
    except Exception:
        pass
    grad = pg.evaluate("()=>({key: localStorage.getItem('pov.onboarded'), say: document.getElementById('coinSay').textContent})")
    check('120s∧500 全齐：onboarded 落 key+「新解锁·挑战」广播上屏', grad['key'] == '1' and ('Newly unlocked' in (grad['say'] or '') or '新解锁' in (grad['say'] or '')), grad)
    # ESC 回门=锁态显形
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(600)
    locks = pg.evaluate("""()=>{const g=id=>{const b=document.getElementById(id);return{lock:b.classList.contains('mgLock'),tip:(b.querySelector('small')||{}).textContent||''}};return{gate:!document.getElementById('modeGate').hidden, chal:g('mgChal'), piano:g('mgPiano'), roll:g('mgRoll')}}""")
    check('直进局回门：门页显示', locks['gate'])
    check('回门锁态：挑战开（60s 已毕业）', locks['chal']['lock'] is False, locks)
    check('回门锁态：弹琴锁（未完成过挑战=pov.best.* 空）', locks['piano']['lock'] is True, locks)
    check('回门锁态：轮盘锁（币 600<1500 且弹琴未开）+条件行', locks['roll']['lock'] is True and '1500' in locks['roll']['tip'], locks)
    ctx.close()

    # ===== 2. ?gate=1 强制门页（新存档）：三模式全锁 =====
    pg, ctx = fresh_page('gate=1')
    boot_dismiss(pg)   # ?gate=1 无豁免参数=boot 盖着，断言/点击前先消费
    pg.wait_for_timeout(600)
    locks = pg.evaluate("""()=>{const g=id=>{const b=document.getElementById(id);return{lock:b.classList.contains('mgLock')}};return{gate:!document.getElementById('modeGate').hidden, hold: challenge.hold, free:!document.getElementById('mgFree').classList.contains('mgLock'), chal:g('mgChal'), piano:g('mgPiano'), roll:g('mgRoll')}}""")
    check('?gate=1 新存档：门页显示（非直进）', locks['gate'] and locks['hold'] is False, locks)
    check('?gate=1 新存档：挑战/弹琴/轮盘三卡全锁', locks['chal']['lock'] and locks['piano']['lock'] and locks['roll']['lock'], locks)
    check('?gate=1 新存档：自由骑永不锁', locks['free'] is True, locks)
    # 锁卡点击=条件 toast 不进模式
    pg.click('#mgChal')
    pg.wait_for_timeout(400)
    lk = pg.evaluate("()=>({gate:!document.getElementById('modeGate').hidden, say:document.getElementById('coinSay').textContent, tg:!document.getElementById('timeGate').hidden})")
    check('锁卡点击：条件 toast + 不进模式（挑战浮窗不开）', lk['gate'] and ('coins' in (lk['say'] or '') or '金币' in (lk['say'] or '')) and lk['tg'] is False, lk)
    ctx.close()

    # ===== 3. 老玩家旁路+迁移：有存档无 onboarded=门页照旧+自动补 key 全开 =====
    pg, ctx = fresh_page('', {'pov.best.piano.gymno': '120', 'pov.coins': '1500'})
    pg.wait_for_timeout(800)
    mig = pg.evaluate("""()=>{const g=id=>{const b=document.getElementById(id);return{lock:b.classList.contains('mgLock')}};return{gate:!document.getElementById('modeGate').hidden, key:localStorage.getItem('pov.onboarded'), chal:g('mgChal'), piano:g('mgPiano'), roll:g('mgRoll')}}""")
    check('老玩家旁路：门页照旧（零回归）', mig['gate'], mig)
    check('老玩家迁移：pov.onboarded 自动补写', mig['key'] == '1', mig['key'])
    check('老玩家锁态：挑战/弹琴/轮盘全开（best 已有+金币 1500≥1000）', mig['chal']['lock'] is False and mig['piano']['lock'] is False and mig['roll']['lock'] is False, mig)
    ctx.close()

    # ===== 4. 组合派生解锁（零新 key）：弹琴=完成过挑战∧800、轮盘=弹琴开∧1500 =====
    pg, ctx = fresh_page('gate=1')
    pg.wait_for_timeout(600)
    check('弹琴组合：零 key=锁', pg.evaluate("()=>document.getElementById('mgPiano').classList.contains('mgLock')") is True)
    ctx.close()
    pg, ctx = fresh_page('gate=1', {'pov.best.time.120.w': '1.23'})
    pg.wait_for_timeout(600)
    check('弹琴组合：有 best 无币（0<800）=锁', pg.evaluate("()=>document.getElementById('mgPiano').classList.contains('mgLock')") is True)
    ctx.close()
    pg, ctx = fresh_page('gate=1', {'pov.best.time.120.w': '1.23', 'pov.coins': '799'})
    pg.wait_for_timeout(600)
    check('弹琴组合：best+799=锁（币线边界）', pg.evaluate("()=>document.getElementById('mgPiano').classList.contains('mgLock')") is True)
    ctx.close()
    pg, ctx = fresh_page('gate=1', {'pov.best.time.120.w': '1.23', 'pov.coins': '800'})
    pg.wait_for_timeout(600)
    check('弹琴组合：best+800=开', pg.evaluate("()=>document.getElementById('mgPiano').classList.contains('mgLock')") is False)
    ctx.close()
    pg, ctx = fresh_page('gate=1', {'pov.coins': '1500'})
    pg.wait_for_timeout(600)
    check('轮盘组合：币够但弹琴未开=锁（链序门）', pg.evaluate("()=>document.getElementById('mgRoll').classList.contains('mgLock')") is True)
    ctx.close()
    pg, ctx = fresh_page('gate=1', {'pov.best.time.120.w': '1.23', 'pov.coins': '1499'})
    pg.wait_for_timeout(600)
    check('轮盘组合：弹琴开+1499=锁（币线边界）', pg.evaluate("()=>document.getElementById('mgRoll').classList.contains('mgLock')") is True)
    ctx.close()
    pg, ctx = fresh_page('gate=1', {'pov.best.time.120.w': '1.23', 'pov.coins': '1500'})
    pg.wait_for_timeout(600)
    check('轮盘组合：弹琴开+1500=开', pg.evaluate("()=>document.getElementById('mgRoll').classList.contains('mgLock')") is False)
    ctx.close()

    # ===== 5. en 态门页：锁卡条件行英文 =====
    pg, ctx = fresh_page('gate=1&lang=en')
    pg.wait_for_timeout(600)
    en = pg.evaluate("()=>({tip:(document.getElementById('mgChal').querySelector('small')||{}).textContent, piano:(document.getElementById('mgPiano').querySelector('small')||{}).textContent, roll:(document.getElementById('mgRoll').querySelector('small')||{}).textContent})")
    check('en 态锁卡条件行英文', 'Ride 2 min' in (en['tip'] or '') and 'Finish a challenge' in (en['piano'] or '') and 'Unlock PIANO' in (en['roll'] or ''), en)
    ctx.close()

    # ===== 6. ?reset=1 清档入口：pov.* 全清+URL 去参+回新玩家路径 =====
    # 注入法=先载入后 evaluate 写 key（add_init_script 在 reset 重载后会把 keys 注回去=伪回写实锤）
    ctx = b.new_context(viewport={"width": 844, "height": 390})
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(f"[reset] {str(e)[:260]}"))
    pg.goto(URL, wait_until="domcontentloaded")
    pg.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.ci", timeout=60000)
    pg.evaluate("()=>{localStorage.setItem('pov.coins','999');localStorage.setItem('pov.best.time.120.w','1.23');localStorage.setItem('pov.onboarded','1');}")
    pg.goto(URL + '?reset=1', wait_until="domcontentloaded")
    pg.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.ci", timeout=60000)
    pg.wait_for_timeout(800)   # reset 清档+stub 写口+location.replace 去参重载
    rst = pg.evaluate("()=>({keys: Object.keys(localStorage).filter(k=>k.indexOf('pov.')===0), url: location.search, gateHidden: document.getElementById('modeGate').hidden})")
    prog = [k for k in rst['keys'] if k == 'pov.onboarded' or k.startswith('pov.best.') or k == 'pov.coins']   # pov.seen 教学标记=新玩家路径正常落盘不算（v689 veteranSeen 已收窄为进度 key 三家族）
    check('?reset=1 清档：进度 key 全清+URL 去参（教学 key 可重落）', prog == [] and 'reset' not in (rst['url'] or ''), rst)
    check('?reset=1 清档后：直进新玩家路径（门页不拦）', rst['gateHidden'] is True, rst['gateHidden'])
    ctx.close()

    # ===== 7. v691 结算播报+回门快讯存活：挑战 finish 落 best=弹琴/轮盘解锁瞬间（币先攒满场景卫门拦局内播报=结算点 diff 补播） =====
    # 走 ?gate=1 门页进局（卡片先带 mgLock=回门 pulse 分支可跑；?m= 直进局卡从未渲染锁态=探针场景失真）；探针默认 en 态=断言双语匹配
    pg, ctx = fresh_page('gate=1', {'pov.onboarded': '1'})   # 预置毕业 key=挑战卡开（?gate=1 新存档下 mgChal 锁=点开是 toast 不是 tg 浮窗）
    boot_dismiss(pg)
    pg.click('#mgChal')   # 挑战开 → tg 时限浮窗
    pg.wait_for_timeout(400)
    pg.click('#mgTime')   # 120s 档开局
    pg.wait_for_timeout(1200)
    pg.evaluate("()=>{ ride._dbg.give(2300); }")   # 注币 2300（>1500）：弹琴 800 线+轮盘 1500 线全够=复现「币先攒满、best 未落」高产玩家场景
    pg.wait_for_timeout(400)
    pg.evaluate("()=>{ challenge.finish('fall'); }")   # 真入口结算（落 best=弹琴/轮盘解锁瞬间播报挂点）
    seen = {}
    for key, pats in [('piano', ['PIANO', '弹琴']), ('roll', ['ROULETTE RUN', '轮盘局'])]:
        try:   # 两条 pri3 队列顺序播（弹琴先入队）；coinSay DOM 文本=当前显示条
            cond = "(()=>{const s=document.getElementById('coinSay').textContent||'';const u=s.indexOf('Newly unlocked')>=0||s.indexOf('新解锁')>=0;return u&&(" + "||".join(f"s.indexOf('{p}')>=0" for p in pats) + ")})()"
            pg.wait_for_function(cond, timeout=9000)
            seen[key] = True
        except Exception:
            seen[key] = False
    fin = pg.evaluate("()=>({best: Object.keys(localStorage).some(k=>k.indexOf('pov.best.')===0), pianoOpen: window.pianoOpen && window.pianoOpen()})")
    check('v691 结算播报：落 best+弹琴解锁瞬间播报上屏', fin['best'] and fin['pianoOpen'] and seen['piano'], {**fin, 'seen': seen})
    check('v691 结算播报：轮盘解锁瞬间播报上屏（pianoOpen∧1500 全齐）', seen['roll'], seen)
    pg.evaluate("()=>{ challenge.backToGate(); }")   # 真入口回门（「继续骑」同路径）：renderGateLocks 设金色快讯
    pg.wait_for_timeout(700)   # renderGateLocks 同步跑+15781 常规文案覆盖点已过
    sub = pg.evaluate("()=>({sub: document.getElementById('mgSub').textContent, lockq: !!document.getElementById('mgSub').dataset.lockq})")
    check('v691 回门快讯存活：mgSub「✦ 新解锁」不被常规文案覆盖（lockq 卫门）', ('新解锁' in (sub['sub'] or '') or 'unlocked' in (sub['sub'] or '')) and sub['lockq'], sub)
    ctx.close()
    # 组 7b：结算态 ESC=回门页（v697：旧语义 restart=「立马开始某模式」两跳实锤）——再跑一遍结算态按 Escape
    pg, ctx = fresh_page('gate=1', {'pov.onboarded': '1'})
    boot_dismiss(pg)
    pg.click('#mgChal')
    pg.wait_for_timeout(400)
    pg.click('#mgTime')
    pg.wait_for_timeout(1200)
    pg.evaluate("()=>{ challenge.finish('fall'); }")
    pg.wait_for_timeout(600)
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(700)
    esc = pg.evaluate("()=>({gate: !document.getElementById('modeGate').hidden, mask: document.getElementById('resultMask').classList.contains('on')})")
    check('v697 结算态 ESC：回门页（不再 restart 立马开局）', esc['gate'] and not esc['mask'], esc)
    ctx.close()

    # ===== 8. v692 持久化 seen diff：pulse 基准=pov.gateSeen（上次见锁这次开）而非 DOM class（reset 直进局回门卡从未上锁=pulse 不跑实锤） =====
    # 场景 A：存档全解锁+gateSeen 无档（=直进局回门首次见，本来就开无「变化」语义）→ 不 pulse+落档
    pg, ctx = fresh_page('gate=1', {'pov.onboarded': '1', 'pov.best.time.120.w': '1.23', 'pov.coins': '1500'})
    pg.wait_for_timeout(700)
    a = pg.evaluate("""()=>({just: !!document.querySelector('.mgJustOpen'), sub: document.getElementById('mgSub').textContent, seen: localStorage.getItem('pov.gateSeen'), lockq: !!document.getElementById('mgSub').dataset.lockq})""")
    check('v692 seen 无档全开：不 pulse（无变化语义）+gateSeen 落档全 1', a['just'] is False and a['lockq'] is False and a['seen'] and all(v == 1 for v in __import__('json').loads(a['seen']).values()), a)
    ctx.close()
    # 场景 B：gateSeen 预置全 0（上次见是锁）→ render=pulse×3+金色快讯+档更新
    pg, ctx = fresh_page('gate=1', {'pov.onboarded': '1', 'pov.best.time.120.w': '1.23', 'pov.coins': '1500', 'pov.gateSeen': '{"mgChal":0,"mgPiano":0,"mgRoll":0}'})
    pg.wait_for_timeout(700)
    bb = pg.evaluate("""()=>({justN: document.querySelectorAll('.mgJustOpen').length, lockq: document.getElementById('mgSub').dataset.lockq !== undefined, sub: document.getElementById('mgSub').textContent, seen: localStorage.getItem('pov.gateSeen')})""")
    check('v692 seen 全 0→开：pulse×3+mgSub 快讯+档更新全 1', bb['justN'] == 3 and bb['lockq'] and ('新解锁' in (bb['sub'] or '') or 'unlocked' in (bb['sub'] or '')) and all(v == 1 for v in __import__('json').loads(bb['seen']).values()), bb)
    ctx.close()
    # 场景 C：档已全 1 再 render → 不重放
    pg, ctx = fresh_page('gate=1', {'pov.onboarded': '1', 'pov.best.time.120.w': '1.23', 'pov.coins': '1500', 'pov.gateSeen': '{"mgChal":1,"mgPiano":1,"mgRoll":1}'})
    pg.wait_for_timeout(700)
    c = pg.evaluate("""()=>({justN: document.querySelectorAll('.mgJustOpen').length, lockq: document.getElementById('mgSub').dataset.lockq !== undefined})""")
    check('v692 seen 全 1 再 render：不重放 pulse', c['justN'] == 0 and c['lockq'] is False, c)
    ctx.close()

    # ===== 9. v693 ?setup=chal 复测场景注入口：一键设「挑战已毕业+币 1600+弹琴/轮盘锁」存档（真机够不到 localStorage=?reset=1 同款惯例） =====
    ctx = b.new_context(viewport={"width": 844, "height": 390})
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(f"[setup] {str(e)[:260]}"))
    pg.goto(URL, wait_until="domcontentloaded")
    pg.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.ci", timeout=60000)
    pg.evaluate("()=>{localStorage.setItem('pov.coins','999');localStorage.setItem('pov.best.time.120.w','1.23');localStorage.setItem('pov.onboarded','1');localStorage.setItem('pov.seen','1');localStorage.setItem('pov.gateSeen','{\"mgChal\":1}');}")
    pg.goto(URL + '?setup=chal', wait_until="domcontentloaded")
    pg.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.ci", timeout=60000)
    pg.wait_for_timeout(800)   # setup 清写+location.replace 去参重载
    st = pg.evaluate("()=>({ob: localStorage.getItem('pov.onboarded'), coins: Math.round(+localStorage.getItem('pov.coins')), best: Object.keys(localStorage).some(k=>k.indexOf('pov.best.')===0), seenWorld: localStorage.getItem('pov.seen'), gs: localStorage.getItem('pov.gateSeen'), url: location.search, gateHidden: document.getElementById('modeGate').hidden, bio: document.getElementById('biome').textContent})")
    check('?setup=chal：onboarded=1+coins=1600+best 清+URL 去参', st['ob'] == '1' and st['coins'] == 1600 and st['best'] is False and 'setup' not in (st['url'] or ''), st)
    check('?setup=chal：pov.seen 段访问记忆保留/脏值无害化（防御丢弃+骑行重落合法对象）+gateSeen 落档（弹琴轮盘 seen=0=回门 pulse 前提）', isinstance(__import__('json').loads(st['seenWorld']), dict) and st['gs'] and __import__('json').loads(st['gs']) == {'mgChal': 1, 'mgPiano': 0, 'mgRoll': 0}, st)
    check('?setup=chal：门页锁态=挑战开/弹琴轮盘锁（veteran 门页路径）', st['gateHidden'] is False, st)
    lk = pg.evaluate("""()=>{const g=id=>{const b=document.getElementById(id);return{lock:b.classList.contains('mgLock'),tip:(b.querySelector('small')||{}).textContent||''}};return{chal:g('mgChal'),piano:g('mgPiano'),roll:g('mgRoll')}}""")
    check('?setup=chal 门页：挑战开+弹琴锁（800 线 tip）+轮盘锁（1500 线 tip）', lk['chal']['lock'] is False and lk['piano']['lock'] is True and '800' in lk['piano']['tip'] and lk['roll']['lock'] is True and '1500' in lk['roll']['tip'], lk)
    ctx.close()

    b.close()

check('pageerror=0', len(errs) == 0, errs[:3])
print(f"\n{sum(res)} pass / {len(res) - sum(res)} fail")
sys.exit(0 if all(res) else 1)
