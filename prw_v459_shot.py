"""pov-ride-world v459 视觉自检——十种宠物车把玩偶（v474 +鹦鹉）逐一近景截图（跑法 python3 -I prw_v459_shot.py）
 v465 审查修复：kind 名单代际漂移——原硬编码 v459 时代七种，v460 池 7→9（+judy/+nick）后锚表枚举
 out[p.kind] 解引用 undefined（UtilityScript length TypeError 实锤）；KINDS/白名单/docstring 三处补齐九种。
 流程/kind：petReset → 找 kind=X 锚 → setS(锚前 22m) → padSync 驱帧骑行触发上车 → dash 入场弹弧完成 → 截图
 自检图纪律：只落盘贴路径，不 open。
"""
import atexit
import os
import subprocess
import time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shots")
os.makedirs(OUT, exist_ok=True)
PORT = 8158
srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", HERE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(srv.terminate)
time.sleep(0.8)
if srv.poll() is not None: raise SystemExit("http.server 启动失败（端口被占 EADDRINUSE 静默）——v465 审查修复：存活预检防骑异 docroot 陈旧服务")

KINDS = ["dog", "loopy", "cat", "rabbit", "frog", "duck", "pig", "judy", "nick", "parrot"]
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(f"http://127.0.0.1:{PORT}/index.html?nogate=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(1500)

    # 一次枚举 7 kind 各前 4 个可触发锚（|off|<2.1：横向判定 |lat−off|<2.2，车 lat≈0+自动挡微漂余量 0.1；宽路锚 off 达 3.15=设计上需走线，截图只取近中线锚）
    anchors = page.evaluate("""(() => {
      const out = {};
      for (const k of ['dog','loopy','cat','rabbit','frog','duck','pig','judy','nick','parrot']) out[k] = [];
      for (let i = 0; i < 1200; i++) { const p = window.ride._dbg.pet.of(i); if (p && Math.abs(p.off) < 2.1 && out[p.kind].length < 4) out[p.kind].push(p.s); }
      return out;
    })()""")
    print("锚表:", {k: v[:2] for k, v in anchors.items()})

    for kind in KINDS:
        cands = [s for s in anchors[kind] if s > 1000]
        st = None
        for s in cands:   # idle flake 重试：换下一锚（宽路 lat 漂移方向偶发不吃窗）
            page.evaluate(f"""(() => {{
              const d = window.ride._dbg;
              d.ci.petReset();
              window.ride.setS({s - 40});
            }})()""")
            page.wait_for_timeout(120)
            # 手动驱帧骑行：锚判定窗触发上车（headless rAF 冻结=padSync 唯一通道；300 帧=加速起步+过锚余量）
            for _ in range(300):
                page.evaluate("window.ride._dbg.padSync(1/60)")
            st = page.evaluate("(() => ({ st: window.ride._dbg.pet.st, n: window.ride._dbg.pet.n, k: window.ride._dbg.pet.kind }))()")
            if st["st"] == "follow":
                break
        st = page.evaluate("(() => ({ st: window.ride._dbg.pet.st, n: window.ride._dbg.pet.n, k: window.ride._dbg.pet.kind }))()")
        page.wait_for_timeout(250)   # dashPop 弹弧余量（0.45s 窗，padSync 已推进大半）
        for _ in range(30):
            page.evaluate("window.ride._dbg.padSync(1/60)")
        page.screenshot(path=os.path.join(OUT, f"v459-pet-{kind}.png"))
        print(f"{kind}: s={s} state={st} -> shots/v459-pet-{kind}.png")
    ctx.close()
    browser.close()
print("done")
