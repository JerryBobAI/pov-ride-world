"""pov-ride-world v476 探针——上车选边（跑法 python3 -I prw_v476_probe.py，自带 127.0.0.1:8163 回环临时服务 serve 本 worktree）
 用户需求：宠物上车靠画面左优先上左把，靠画面右优先上右把；优先把被占只能跑另一边（第二只恒进对侧空槽）。v482 视觉侧向实锤修正：相机朝 +z 看世界 x+ 在屏幕左，off 与 lat 同坐标系→画面左锚=off>0（v476 原版 off<0→左把=数据侧与画面侧反了，用户实机「路右边的宠物跑到左边把手」实锤；当时探针只断数据链未断视觉）。
 协议：v459/v465 骑行自然触发（setS 锚前 40m + padSync(1/60)×300；rAF 真帧跑 petTick）+换锚重试（自动挡 lat 微漂 flake）。
 1. 版本指纹 ≥476
 2. 画面左锚（off>0,|off|<1.8）上车→slot1=0+左把亮+右把暗
 3. 画面右锚（off<0,|off|<1.8）上车→slot1=1+右把亮+左把暗
 4. 第二只对侧分槽：左首+右次 / 右首+左次 两组合→n=2+对侧把亮+slot1 不变+对侧把种=第二锚种
 5. reset 对账 slot1 归 0
 6. pageerror 零
 自检图纪律：本探针纯状态断言不截图。
"""
import atexit
import os
import subprocess
import time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8163
srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", HERE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(srv.terminate)
time.sleep(0.8)
if srv.poll() is not None: raise SystemExit("http.server 启动失败（端口被占）——先查占用再重跑")

checks = []
def check(name, ok, detail=""):
    checks.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")

def ride_and_read(page, anchor, reset=True, lat0=0):
    """setS 锚前 40m → 真实等待（rAF 真帧跑 petTick）→ padSync 补踏板 → 读宠物状态（v459 分步协议：单 evaluate 连发 rAF 不插队=petTick 不跑实锤）
    lat0≠0=v481 合流代际适配（v475 教训②同款但加手动档）：合流后 rAF+RPC 负载让单段净推进 ~450m（pet 轨原环境 <290m 实锤 4a camS=534024），331m 相邻对第一段会冲过次锚横窗误吃第二只——第一段 lat 拉偏 |lat0−次锚off|>2.2 且**切手动档**（v475 原版拉偏 0.5 生效前提=state.paused 冻结 rAF 自动挡不跑；本探针吸收需 petTick=自动挡活着会回正 lat，实锤 dodge=−2.42 仍吃 cat），手动档 lat 无回正；第二段 lat0=0+恢复自动档正常吃次锚"""
    page.evaluate(f"""(() => {{
      const d = window.ride._dbg;
      {'d.ci.petReset();' if reset else ''}
      window.ride.setS({anchor['s']} - 40);
      if ({lat0} !== 0) {{ d.state.auto = false; }} else {{ d.state.auto = true; }}
      d.state.lat = {lat0}; d.state.latVel = 0;
    }})()""")
    page.wait_for_timeout(120)
    for _ in range(300):
        page.evaluate("window.ride._dbg.padSync(1/60)")
    page.wait_for_timeout(250)
    for _ in range(30):
        page.evaluate("window.ride._dbg.padSync(1/60)")
    return page.evaluate("(() => { const d = window.ride._dbg; return { st: d.pet.st, n: d.pet.n, slot1: d.pet.slot1, dash: d.pet.dash, dashK: d.pet.dashK, kind: d.pet.kind, kind2: d.pet.kind2 }; })()")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    page = browser.new_context(viewport={"width": 1280, "height": 800}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{PORT}/index.html?nogate=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(1200)

    ver = page.evaluate("window.__PRW_FACTORY_VER")
    check("1 版本指纹 ≥476", ver >= 476, f"ver={ver}")

    # 锚分组：画面左锚 off>0 / 画面右锚 off<0（v482 视觉修正翻符号；|off|<1.8=自动挡 lat≈0 微漂判定余量；s>1000=开局净化带外；i 到 3000=扩池找 buff 窗内对侧对）
    groups = page.evaluate("""(() => {
      const out = { left: [], right: [] };
      for (let i = 0; i < 3000; i++) { const o = window.ride._dbg.pet.of(i); if (o && o.s > 1000 && Math.abs(o.off) < 1.8) (o.off > 0 ? out.left : out.right).push({ i: o.i, s: o.s, off: +o.off.toFixed(2), kind: o.kind }); }
      return out;
    })()""")
    print(f"锚分组: 左 {len(groups['left'])} 个 / 右 {len(groups['right'])} 个")

    def ride_first(side_key, want_slot, label):
        ok, det = False, ""
        for a in groups[side_key][:3]:   # idle flake 重试：换锚（lat 微漂不吃窗）
            rd = ride_and_read(page, a)
            det = f"锚={a} rd={rd}"
            if rd["st"] == "follow" and rd["n"] == 1 and rd["slot1"] == want_slot and rd["dash"][want_slot] is True and rd["dash"][1 - want_slot] is False and rd["dashK"][want_slot] == a["kind"]:
                ok = True
                break
        check(label, ok, det)

    ride_first("left", 0, "2 左锚上车→左把（slot1=0）")
    ride_first("right", 1, "3 右锚上车→右把（slot1=1）")

    # 4. 第二只对侧分槽两组合：首锚（reset 上车）→ follow 中骑 buff 窗内（≤1000m=30s×34m/s）对侧锚第二（无 reset=真实续骑）
    def pair_for(first_key, second_key):
        """扫全部首×次配对，找首锚前方 200~1000m 的对侧锚（buff 窗内两锚相邻段）"""
        for fa in groups[first_key]:
            for sa in groups[second_key]:
                if 200 < sa["s"] - fa["s"] < 1000:
                    return fa, sa
        return None, None
    for first_key, second_key, label in [("left", "right", "4a 左首+右次→次上右把对侧"),
                                          ("right", "left", "4b 右首+左次→次上左把对侧")]:
        ok, det = False, ""
        fa, sa = pair_for(first_key, second_key)
        if fa and sa:
            dodge = round(fa["off"] + (0.8 if sa["off"] < fa["off"] else -0.8), 2)   # 拉向首锚同侧更深处：吃首锚（|dodge−fa.off|≈0.8<2.2）避次锚（|dodge−sa.off|≈4>2.2）
            rd1 = ride_and_read(page, fa, reset=True, lat0=dodge)
            rd2 = ride_and_read(page, sa, reset=False)   # follow 续骑=第二只加入链（reset 会清第一只=假场景）
            s1 = rd2["slot1"]
            det = f"首锚={fa} rd1={rd1} 次锚={sa} rd2={rd2}"
            ok = (rd1["st"] == "follow" and rd1["n"] == 1 and rd2["st"] == "follow" and rd2["n"] == 2
                  and rd2["slot1"] == (0 if first_key == "left" else 1)
                  and rd2["dash"][s1] is True and rd2["dash"][1 - s1] is True
                  and rd2["dashK"][s1] == fa["kind"] and rd2["dashK"][1 - s1] == sa["kind"]
                  and rd2["kind"] == fa["kind"] and rd2["kind2"] == sa["kind"])
        else:
            det = f"锚不足: first={fa} second={sa}"
        check(label, ok, det)

    # 5. reset 对账
    rs = page.evaluate("(() => { const d = window.ride._dbg; d.ci.petReset(); return { slot1: d.pet.slot1 }; })()")
    check("5 reset 对账 slot1 归 0", rs["slot1"] == 0, str(rs))

    check("6 pageerror 零", not errors, str(errors[:3]))
    browser.close()

fails = [c for c in checks if not c[1]]
print(f"\n{'ALL GREEN' if not fails else 'FAIL'}  ({len(checks) - len(fails)}/{len(checks)})")
raise SystemExit(1 if fails else 0)
