"""pov-ride-world v478 探针——设置面板玩法说明图鉴（跑法 python3 -I prw_v478_guide_probe.py，自带 127.0.0.1:8169 回环临时服务）
 用户需求：「所有的道具和宠物规则精简归总放到设置页面里面说明清楚」→ spCard 折叠节四组 22 条。
 断言：1 版本≥478；2 面板打开+图鉴头存在+默认收起；3 点头展开（open 类+hidden 翻转+gRow=22/gGroup=4）；4 再点收起归位；5 pageerror 零；6 展开态截图（肉眼验收）。
 自检图纪律：截图落盘贴路径不 open。
"""
import atexit, os, subprocess, time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shots"); os.makedirs(OUT, exist_ok=True)
PORT = 8169
srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", HERE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(srv.terminate)
time.sleep(0.8)
if srv.poll() is not None: raise SystemExit("http.server 启动失败（端口被占）——先查占用再重跑")

checks = []
def check(name, ok, detail=""):
    checks.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    page = browser.new_context(viewport={"width": 900, "height": 800}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{PORT}/index.html?nogate=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(1200)
    ver = page.evaluate("window.__PRW_FACTORY_VER")
    check("1 版本指纹 ≥478", ver >= 478, f"ver={ver}")

    st0 = page.evaluate("""(() => {
      document.getElementById('gearBtn').click();
      const panel = document.getElementById('setPanel');
      const head = document.getElementById('spGuideHead'), body = document.getElementById('spGuideBody'), gd = document.getElementById('spGuide');
      return { on: panel.classList.contains('on'), headTxt: head.textContent.trim(), open0: gd.classList.contains('open'), hidden0: body.hidden,
               rows: body.querySelectorAll('.gRow').length, groups: body.querySelectorAll('.gGroup').length };
    })()""")
    check("2 面板开+图鉴头+默认收起+22 条 4 组", st0["on"] and "玩 法 说 明" in st0["headTxt"] and not st0["open0"] and st0["hidden0"] and st0["rows"] == 22 and st0["groups"] == 4, str(st0))

    st1 = page.evaluate("""(() => {
      document.getElementById('spGuideHead').click();
      const body = document.getElementById('spGuideBody'), gd = document.getElementById('spGuide');
      return { open: gd.classList.contains('open'), hidden: body.hidden };
    })()""")
    check("3 点头展开（open+hidden 翻转）", st1["open"] and not st1["hidden"], str(st1))
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, "v478-guide-open.png"))
    print(f"   -> shots/v478-guide-open.png")

    st2 = page.evaluate("""(() => {
      document.getElementById('spGuideHead').click();
      const body = document.getElementById('spGuideBody'), gd = document.getElementById('spGuide');
      return { open: gd.classList.contains('open'), hidden: body.hidden };
    })()""")
    check("4 再点收起归位", not st2["open"] and st2["hidden"], str(st2))

    check("5 pageerror 零", not errors, str(errors[:3]))
    browser.close()

fails = [c for c in checks if not c[1]]
print(f"\n{'ALL GREEN' if not fails else 'FAIL'}  ({len(checks) - len(fails)}/{len(checks)})")
raise SystemExit(1 if fails else 0)
