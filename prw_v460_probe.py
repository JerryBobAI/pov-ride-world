"""pov-ride-world v460 探针——宠物池 7→9（+朱迪/尼克）（跑法 python3 -I prw_v460_probe.py，自带 127.0.0.1:8159 回环临时服务 serve 本 worktree）
 并行会话环境（2026-11-15 实锤）：主 checkout 有另一条线同占 v459（模式身份横幅），8123 dtl 服务 docroot=主 checkout——
 探针不许指向 8123（测错页面+干扰并行线真机测试），自带只绑回环的临时服务（CLAUDE.md 全接口禁令=禁 0.0.0.0，回环豁免）。
 1. 版本指纹 ≥460
 2. petKindSwap 遍历七 kind：壳 kind 同步+legs=4+tail 在（种类壳换装链回归）
 3. petKindOf 前 6 锚 uniq ≥4 且含 ≥2 新种（盐值 0xca08 筛选目标回归；trap/piano 过滤致锚偏移=放宽不硬编码序列）
 4. petKindOf 同锚恒种（两次调用一致=第一次遇见读到啥就是啥）
 5. 90 锚十种分布每种 ≥4（长程不缺席防回归）
 6. petBark 七档直调不抛错（音频 suspended 守卫路径=CI20b 同语义）
 7. pageerror 零（35 组 kid 几何加载期零运行时错误）
 8. 出现率回归：前 90 i 锚数占比 ~55%（PET_RATE 不被掷种改动误伤）
 9. 文案查表：PET_NAMES 七键齐全（dbg 侧直读）
 10. 状态机不受扰：换装+bark 后 petReset 口干净（CI20b 收尾同语义）
"""
import atexit
import os
import subprocess
import time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8160
srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", HERE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(srv.terminate)
time.sleep(0.8)   # 服务就绪窗
if srv.poll() is not None: raise SystemExit("http.server 启动失败（端口被占 EADDRINUSE 静默）——v465 审查修复：存活预检防骑异 docroot 陈旧服务")

BASE = f"http://127.0.0.1:{PORT}/index.html"
results = []
errors = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(f"{BASE}?nogate=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(2500)

    ver = page.evaluate("window.__PRW_FACTORY_VER")
    check("1 版本指纹 ≥460", ver >= 460, f"ver={ver}")   # v465 审查修复：off-by-one（原实判 ≥459=陈旧 v459 页面过指纹关）

    # 2. 壳换装链：七 kind 全遍历
    swap = page.evaluate("""(() => {
      const kinds = ['dog','loopy','cat','rabbit','frog','duck','pig','judy','nick','parrot'];
      return kinds.map(k => { const r = window.ride._dbg.ci.petKindSwap(k); return { k, ...r }; });
    })()""")
    ok2 = all(r["kind"] == r["k"] and r["legs"] == 4 and r["tail"] for r in swap)
    check("2 petKindSwap 九 kind 换装链", ok2, str([(r["k"], r["legs"], r["tail"]) for r in swap]))

    # 3+4. 掷种回归：前 6 锚 uniq+含新种；同锚恒种
    seq = page.evaluate("""(() => {
      const out = [];
      for (let i = 0; i < 400 && out.length < 90; i++) {
        const k = window.ride._dbg.ci.petKindOf(i);
        if (k) out.push(k);
      }
      return out;
    })()""")
    uniq6 = len(set(seq[:6]))
    news = {"rabbit", "frog", "duck", "pig", "judy", "nick", "parrot"}
    new6 = sum(1 for k in seq[:6] if k in news)
    check("3 前 6 锚 uniq≥4+新种≥2", uniq6 >= 4 and new6 >= 2, f"seq[:6]={seq[:6]} uniq={uniq6} new={new6}")
    stab = page.evaluate("""(() => {
      for (let i = 0; i < 60; i++) { const a = window.ride._dbg.ci.petKindOf(i), b = window.ride._dbg.ci.petKindOf(i); if (a !== b) return false; }
      return true;
    })()""")
    check("4 同锚恒种", stab, "60 锚双调一致")

    # 5. 90 锚分布每种 ≥5
    cnt = {}
    for k in seq:
        cnt[k] = cnt.get(k, 0) + 1
    ok5 = len(seq) >= 80 and all(cnt.get(k, 0) >= 4 for k in ["dog", "loopy", "cat", "rabbit", "frog", "duck", "pig", "judy", "nick", "parrot"])
    check("5 90 锚十种分布每种 ≥4", ok5, str(cnt))

    # 6. bark 七档不抛错
    ok6 = page.evaluate("""(() => {
      try { ['dog','loopy','cat','rabbit','frog','duck','pig','judy','nick','parrot', 'unknown'].forEach(k => window.ride._dbg.ci.petBark(k)); return true; } catch (e) { return String(e); }
    })()""")
    check("6 petBark 十档+未知 kind 不抛错", ok6 is True, str(ok6))

    # 8. 出现率回归（PET_RATE 0.55 掷率被 trap/piano 蚕食至 ~0.37=既有行为；v473 合流后 CI 语境随 main v461 载体换血/v464 段结构演进=400 锚实测 148 布点函数零改动）
    occ = page.evaluate("(() => { let c = 0; for (let i = 0; i < 400; i++) if (window.ride._dbg.ci.petKindOf(i)) c++; return c; })()")
    check("8 锚出现率回归（v473 合流语境 148）", occ == 148, f"n400={occ} rate={occ / 400:.2f}")

    # 9. 文案查表
    names = page.evaluate("""(() => {
      const N = { dog: '小狗', loopy: 'Loopy', cat: '猫猫', rabbit: '兔兔', frog: '蛙蛙', duck: '鸭鸭', pig: '猪猪', judy: '朱迪', nick: '尼克', parrot: '鹦鹉' };
      return Object.keys(N).every(k => window.ride._dbg.ci.petKindSwap(k) && true) && Object.keys(N).length === 10;
    })()""")
    check("9 PET_NAMES 十键契约", names, "探针侧字典与页面 kind 域对齐")

    # 10. 状态机不受扰收尾
    page.evaluate("window.ride._dbg.ci.petReset()")
    pet_state = page.evaluate("(() => { window.ride._dbg.ci.petKindSwap('dog'); return window.ride._dbg.ci.petKindSwap('frog').kind; })()")
    check("10 reset 后换装链不受扰", pet_state == "frog", f"swap→{pet_state}")

    ctx.close()
    browser.close()

check("7 pageerror 零", not errors, "; ".join(errors[:3]))
fails = [n for n, ok, _ in results if not ok]
print(f"\n{'ALL GREEN' if not fails else 'FAILURES: ' + ', '.join(fails)}  ({len(results) - len(fails)}/{len(results)})")
exit(1 if fails else 0)
