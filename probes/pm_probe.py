# 弹琴模式探针（docs/2026-11-27-弹琴模式-设计.md §4 验收）
# 用法：python3 probes/pm_probe.py [--quick]   （--quick 跳过整曲自动走线，约 1 分钟；完整约 4 分钟）
import threading, json, sys, os, re
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Q(SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), Q); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://localhost:{srv.server_port}/index.html"
SONGS = json.load(open(os.path.join(ROOT, 'tools/pm_songs.json')))
TIER_BIOS = {   # v670 档位场景大池镜像（与 index.html PM_TIER_BIOS 同步维护；曲子按 tier 查档池）
    '慢': {'水墨江南', '深海之渊', '荧光菇林', '雪原灯柱', '极光冰原', '陨渊镜湖', '星环虚空', '无垠草海', '峡湾极光', '环雨圣域', '天空书库', '洞廊遗迹', '万骨葬原', '黑洞视界'},
    '中': {'浮岛之海', '倒悬之城', '晶簇荒原', '巨树穹谷', '潘多拉林', '量子晶洞', '云上高桥', '翡翠光湾', '悬空瀑布', '绯樱夜原', '云海洄游', '残骸星港', '猩红庭园', '方块村落', '钟楼小镇', '折叠空间', '草茎巨林', '灯塔崖路', '银杏林道'},
    '快': {'黄昏都市', '黄昏海滨', '潮汐栈桥', '齿轮巨构', '泰坦巨构', '螺旋天穹', '熔岩裂谷', '风暴云海', '烬海平原', '巨拱残阳', '暴风海崖', '时环荒漠', '发卡山脊', '深峡甬道', '跨渊长桥'},
}
TIERS = {sg['id']: sg['tier'] for sg in SONGS}   # 曲子→档位
assert sum(len(v) for v in TIER_BIOS.values()) == 48, '档池应覆盖全 48 场景'
QUICK = '--quick' in sys.argv
res = []
def check(name, ok, info=''):
    res.append(ok); print(('PASS ' if ok else 'FAIL ') + name + ('  ' + str(info) if info != '' else ''), flush=True)

errs = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    def page(q):
        pg = b.new_page(viewport={"width": 1280, "height": 720}); pg.on("pageerror", lambda e: errs.append(f"[{q}] {str(e)[:260]}"))
        pg.goto(f"{URL}?{q}", wait_until="domcontentloaded")
        pg.wait_for_function("window.ride && window.ride._dbg && window.ride._dbg.ci", timeout=60000); pg.wait_for_timeout(1200)
        return pg
    # 1. 三首直入：布点/车道/场景锁/道具与事件全让位
    for i, sg in enumerate(SONGS):
        pg = page(f"m=piano&pm={i + 1}&pmv=200")
        st = pg.evaluate("()=>ride._dbg.ci.pm.st()")
        sid = sg['id']
        # v666 休止窗补伴奏币：PM.mel 流=旋律全量+选中的窗内伴奏币；上限=全部窗内候选数（只按窗过滤，不模拟 gap 推进——v677 实锤：换道空窗丢弃会让 last 不推进→后续更易过 GAP→n 可超「无丢弃」镜像值 5 个）
        GAP = 0.36; maxAcc = 0
        for j in range(len(sg['mel'])):
            t = sg['mel'][j][0]
            t1 = sg['mel'][j + 1][0] if j + 1 < len(sg['mel']) else sg['len']
            if t1 - t > 1500:
                for at, _m, _d in sg['acc']:
                    if t < at < t1: maxAcc += 1
        accB = st['n'] - len(sg['mel'])
        check(f'pm{i + 1} 直入开局 {sg["id"]}', st['on'] and st['si'] == i and len(sg['mel']) <= st['n'] <= len(sg['mel']) + maxAcc and st['acc'] == len(sg['acc']) - accB, f"n={st['n']}(mel={len(sg['mel'])}+acc候选≤{maxAcc}) acc={st['acc']}")
        check(f'pm{i + 1} 首段原速固定 200km/h + 缓弯 0.5', abs(st['v'] - 200) < 0.2 and st['xk'] == 0.5, st['v'])
        sg = st['segs']; ch = [abs(sg[k]['v'] / sg[k - 1]['v'] - 1) for k in range(1, len(sg))]
        check(f'pm{i + 1} 局中变速 2~3 次、150~250km/h、每次变 ≥12%、方向与快慢一致', 2 <= len(sg) - 1 <= 3 and all(149.9 <= g['v'] <= 250.1 for g in sg) and all(c >= 0.12 for c in ch) and all((sg[k]['v'] > sg[k - 1]['v']) == (sg[k]['dir'] > 0) for k in range(1, len(sg))), [(g['v'], g['dir']) for g in sg])
        lay = pg.evaluate("""()=>{const d=ride._dbg, ci=d.ci; const L=ci.pm.st().lanes;
          let step=true; for(let k=1;k<L.length;k++) if(Math.abs(L[k]-L[k-1])>1) step=false;
          const seq=[]; for(let s=500;s<9000;s+=1000) seq.push(ci.piano.bio(s));
          let coins=0, ev=0; for(let k=0;k<1000;k++){ if(ci.coinOf && ci.coinOf(k)) coins++; }
          for(let s=1500;s<30000;s+=3000) if(ci.piano.roll(s)) ev++;
          return {step, seq, coins, ev}}""")
        check(f'pm{i + 1} 车道相邻步进≤1', lay['step'])
        check(f'pm{i + 1} 场景段序全在档位池内（{TIERS[sid]}）', all(b in TIER_BIOS[TIERS[sid]] for b in lay['seq']), lay['seq'])
        check(f'pm{i + 1} 相邻段不同景（池内随机切换）', all(lay['seq'][k] != lay['seq'][k - 1] for k in range(1, len(lay['seq']))), lay['seq'])
        check(f'pm{i + 1} 全程零金币零事件', lay['coins'] == 0 and lay['ev'] == 0, lay)
        pg.evaluate("()=>ride.setS(3500)"); pg.wait_for_timeout(400)
        tv = pg.evaluate("()=>({tv: window.__tvGroup.visible, name: ride._dbg.ci.piano.bio(ride._dbg.state.camS)})")
        check(f'pm{i + 1} 骑过段3 真资产组随场景配套', tv['tv'] == (tv['name'] == '巨树穹谷'), tv)
        pg.close()
    # 1.5 v664 真资产组配套门：顺序态恒亮（零回归）/洗牌态配套不乱入
    pg = page("nogate=1")
    pg.evaluate("()=>ride.setS(3500)"); pg.wait_for_timeout(400)
    sq = pg.evaluate("()=>({tv: window.__tvGroup.visible, name: ride._dbg.ci.piano.bio(ride._dbg.state.camS)})")
    check('顺序自由骑段3=巨树穹谷且松树组亮（零回归）', sq['name'] == '巨树穹谷' and sq['tv'], sq)
    pg.evaluate("()=>ride.setShuffle(true)"); pg.wait_for_timeout(200)
    pg.evaluate("()=>ride.setS(3500)"); pg.wait_for_timeout(400)
    sm = pg.evaluate("()=>({tv: window.__tvGroup.visible, name: ride._dbg.ci.piano.bio(ride._dbg.state.camS)})")
    check('洗牌段3 松树组随场景配套（亮⟺巨树穹谷）', sm['tv'] == (sm['name'] == '巨树穹谷'), sm)
    pg.close()
    # 1.6 v671 选速门：三张档位卡（不列曲名）+档内随机抽曲+splash 揭晓曲名
    pg = page("nogate=1")
    pg.evaluate("()=>window.challenge.pmOpenGate()"); pg.wait_for_timeout(200)
    cards = pg.evaluate("()=>[...document.querySelectorAll('#pmSongs .pmSong')].map(el=>({tier: el.dataset.tier, small: el.querySelector('small').textContent, span: el.querySelector('span').textContent}))")
    check('选速门三张档位卡 慢/中/快', [c['tier'] for c in cards] == ['慢', '中', '快'] and [c['small'] for c in cards] in (['静 谧', '流 动', '律 动'], ['CALM', 'FLOWING', 'GROOVE']), cards)   # en 态 headless 默认 navigator.language=en → t() 出英文（v671 实锤：断言别写死单语）
    draws = pg.evaluate("""()=>{const out={}; for(const t of ['慢','中','快']){const ids=new Set(); for(let k=0;k<80;k++) ids.add(window.challenge.pmPickTier(t)); out[t]=[...ids];} return out}""")
    check('档内抽曲 80×3 全落对应档', all(all(SONGS[i]['tier'] == t for i in ids) for t, ids in draws.items()), {t: len(v) for t, v in draws.items()})
    pg.evaluate("()=>[...document.querySelectorAll('#pmSongs .pmSong')].find(el=>el.dataset.tier==='中').click()"); pg.wait_for_timeout(1500)
    sp = pg.evaluate("()=>({txt: document.getElementById('chSplash').textContent.replace(/\\s+/g, ''), hold: document.getElementById('chSplash').classList.contains('hold')})")
    mid_names = [sg['name'].replace(' ', '') for sg in SONGS if sg['tier'] == '中']
    mid_names += [re.sub(r'\s+', '', t) for si, t in enumerate(pg.evaluate("ns => ns.map(n => window.t(n))", [s['name'] for s in SONGS])) if SONGS[si]['tier'] == '中']   # v676 en 映射后 en 态显示译文（Für Elise 等），双语对照
    check('点档开局 splash 揭晓曲名（档内随机）', ('本次曲目' in sp['txt'] or 'Nowplaying' in sp['txt']) and any(n in sp['txt'] for n in mid_names) and sp['hold'], sp['txt'][:60])
    en_names = pg.evaluate("ns => ns.map(n => window.t(n))", [s['name'] for s in SONGS])
    bad = [f"{o}->" + t for o, t in zip([s['name'] for s in SONGS], en_names) if re.search(r'[^\x00-\xff]', t)]
    check('30 首曲名 en 态 t() 后全非 CJK（v676 映射覆盖）', not bad, bad)
    pg.close()
    # 1.7 v665 连击/断连反馈：auto 骑到连击≥8→关 auto 拉对侧漏币=大字「连击断了」+combo 清零+best 保留
    pg = page("m=piano&pm=7&pmv=200&pmseg=0")   # v685 版权下架 32→16 后 entertainer 0-based 6→1-based 7(原 pm=10)
    pg.keyboard.press("KeyW"); pg.wait_for_timeout(300)
    st = pg.evaluate("()=>ride._dbg.ci.pm.st()")
    check('连击读数口 combo/best', 'combo' in st and 'best' in st, {k: st.get(k) for k in ('combo', 'best')})
    pg.evaluate("()=>ride._dbg.ci.pm.auto(true)")
    pg.wait_for_function("ride._dbg.ci.pm.st().combo >= 10", timeout=60000)
    ms = pg.evaluate("()=>({say: document.getElementById('coinSay').textContent, cls: document.getElementById('coinSay').className, pill: !document.getElementById('pmCombo').hidden, breath: document.getElementById('pmBreath').className, top: getComputedStyle(document.getElementById('coinSay')).top})")
    check('里程碑 ×10：coinSay 金板 57% 上层+63% pill 恒显共存+金呼吸（v682 分层/v680 呼吸层）', ('连击' in ms['say'] or 'combo' in ms['say']) and 'gold' in ms['cls'].split() and ms['pill'] and ms['breath'] == 'gold' and abs(float(ms['top'].replace('px', '')) / 720 * 100 - 57) < 0.6, ms)
    pg.evaluate("""()=>{ride._dbg.ci.pm.auto(false); const C=ride._dbg.ci.pm.coins(), s=ride._dbg.state.camS;
      let k=0; while(k<C.length && C[k].s<=s+5) k++;
      ride._dbg.state.lat = k<C.length && C[k].x >= 0 ? -3 : 3; ride._dbg.state.latVel = 0;}""")   # 拉到下一枚币对侧=必漏（判定半宽 1.4 vs 极道距 ~6m）
    pg.wait_for_function("ride._dbg.ci.pm.st().combo === 0", timeout=30000); pg.wait_for_timeout(200)
    fx = pg.evaluate("()=>({say: document.getElementById('coinSay').textContent, cls: document.getElementById('coinSay').className, pill: !document.getElementById('pmCombo').hidden, breath: document.getElementById('pmBreath').className})")
    best = pg.evaluate("()=>ride._dbg.ci.pm.st().best")
    check('漏币断连：coinSay 红板「连击断了 ×N」+toast 红呼吸+combo 清零+pill 藏+best 保留', ('断' in fx['say'] or 'lost' in fx['say']) and 'bad' in fx['cls'].split() and 'gold' not in fx['cls'].split() and not fx['pill'] and fx['breath'] == 'bad' and best >= 10, {**fx, 'best': best})
    pg.close()
    # 2. 不对准走线+偏慢 15%：只踩中中间两道的键，速度偏差≈15%
    pg = page("m=piano&pm=7&pmv=200&pmseg=0")   # v685 版权下架 32→16 后 entertainer 0-based 6→1-based 7(原 pm=10)   # 定速断言：关变速
    pg.keyboard.press("KeyW"); pg.wait_for_timeout(200)
    pg.evaluate("()=>{const st=ride._dbg.state; st.targetSpeed=st.speed=170/3.6; st.lat=0;}")
    pg.wait_for_function("ride._dbg.state.camS > 2500", timeout=120000)
    r = pg.evaluate("()=>{const sc=ride._dbg.ci.pm.score(), st=ride._dbg.ci.pm.st(); return {sc, st}}")
    check('偏慢 15%：速度偏差 D≈0.15', abs(r['sc']['D'] - 0.15) < 0.02, round(r['sc']['D'], 3))
    check('偏慢 15%：速度系数 K≈0.5', abs(r['sc']['K'] - 0.5) < 0.1, round(r['sc']['K'], 3))
    check('lat=0 只中部分键（0<C<1）', 0 < r['sc']['C'] < 1, round(r['sc']['C'], 3))
    # 暂停回门→恢复=续弹同一首
    pg.keyboard.press("Escape"); pg.wait_for_timeout(1000)
    mi0 = pg.evaluate("()=>ride._dbg.ci.pm.st().mi")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(1500)
    rs = pg.evaluate("()=>({on:ride._dbg.ci.pm.st().on, mi:ride._dbg.ci.pm.st().mi, free:!document.getElementById('freeBanner').hidden, banner:!document.getElementById('chBanner').hidden})")
    check('ESC 回门再 ESC=续弹同一首', rs['on'] and rs['mi'] >= mi0 and not rs['free'] and rs['banner'], rs)
    # 离开到自由骑=全部还原
    pg.keyboard.press("Escape"); pg.wait_for_timeout(800)
    pg.click('#mgFree'); pg.wait_for_timeout(600); pg.keyboard.press("KeyW"); pg.wait_for_timeout(2500)
    fr = pg.evaluate("()=>{const st=ride._dbg.ci.pm.st(); let coins=0; for(let k=0;k<400;k++) if(ride._dbg.ci.coinOf(k)) coins++; return {on:st.on, xk:st.xk, drawn:st.drawn, coins}}")
    check('切到自由骑：弹琴模式关+弯道还原+金币恢复', not fr['on'] and fr['xk'] == 1 and fr['coins'] > 0, fr)
    pg.close()
    # 3. 整曲自动走线@原速：满分三星+结算屏+最好成绩落盘
    if not QUICK:
        pg = page("m=piano&pm=1&pmv=250&pmauto=1")
        pg.keyboard.press("KeyW"); pg.wait_for_timeout(200)
        sg = pg.evaluate("()=>ride._dbg.ci.pm.st().segs")
        pg.wait_for_function(f"ride._dbg.state.camS > {sg[1]['s0'] - 120}", timeout=200000)
        tw = pg.evaluate("()=>({cls:document.getElementById('pmTempo').className, txt:document.getElementById('pmTempo').textContent})")
        check('换速点前出现变速大字（快/慢与方向一致）', 'on' in tw['cls'] and (('up' in tw['cls']) == (sg[1]['dir'] > 0)), tw)
        pg.wait_for_function("ride._dbg.ci.pm.st().done", timeout=400000); pg.wait_for_timeout(1500)
        last = pg.evaluate("()=>ride._dbg.ci.pm.last()")
        ui = pg.evaluate("()=>({mask:!document.getElementById('resultMask').hidden, pm:!document.getElementById('pmRes').hidden, score:document.getElementById('pmResScore').textContent, best:localStorage.getItem('pov.best.piano.gymno')})")
        check('整曲自动走线跟各段原速=1000 分三星', last['score'] == 1000 and last['stars'] == 3, last)
        check('结算按段给出原速与均速', len(last['segV']) >= 3 and len(last['segA']) == len(last['segV']), last['segV'])
        check('结算屏弹琴视图+最好成绩落盘', ui['mask'] and ui['pm'] and ui['score'] == '1000' and ui['best'] and json.loads(ui['best'])['score'] == 1000, ui)
        pg.keyboard.press("KeyR"); pg.wait_for_timeout(1500)
        ag = pg.evaluate("()=>({on:ride._dbg.ci.pm.st().on, done:ride._dbg.ci.pm.st().done, mi:ride._dbg.ci.pm.st().mi, hold:!document.getElementById('chSplash').hidden})")
        check('结算屏 R=再弹同一首（待发门）', ag['on'] and not ag['done'] and ag['mi'] == 0 and ag['hold'], ag)
        pg.close()
        # 4. 可完美：纯方向键走线（与玩家同一套横移物理，无瞬移）@最慢原速 150km/h=横移最慢的最坏情况，最难一首全中
        pg = page("m=piano&pm=7&pmv=150")
        pg.keyboard.press("KeyW"); pg.wait_for_timeout(200)
        pg.evaluate("()=>{const st=ride._dbg.state; st.targetSpeed=st.speed=150/3.6; window.__pmc=ride._dbg.ci.pm.coins();}")
        pg.evaluate("""()=>{const d=ride._dbg, st=d.state, K=d.keys; const f=()=>{ if(d.ci.pm.st().done){K.ArrowLeft=K.ArrowRight=false; return;}
          const C=window.__pmc; let k=0; while(k<C.length && C[k].s<=st.camS) k++;
          if(k<C.length){ const pred=C[k].x-st.lat-st.latVel*0.16; K.ArrowLeft=pred>0.18; K.ArrowRight=pred<-0.18; }
          requestAnimationFrame(f)}; requestAnimationFrame(f)}""")
        pg.wait_for_function("ride._dbg.ci.pm.st().done", timeout=600000); pg.wait_for_timeout(800)
        kb = pg.evaluate("()=>ride._dbg.ci.pm.last()")
        check('方向键走线@150km/h（横移最慢）The Entertainer 全中', kb['C'] == 1, round(kb['C'], 3))
        pg.close()
    check('pageerror=0', not errs, errs[:3])
    b.close()
print(f"\n{sum(res)} PASS / {len(res) - sum(res)} FAIL")
sys.exit(0 if all(res) else 1)
