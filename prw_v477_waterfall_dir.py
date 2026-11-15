"""pov-ride-world v477 探针——水帘洞水流方向验证（跑法 python3 -I prw_v477_waterfall_dir.py，自带 127.0.0.1:8167 回环临时服务）
 用户报「水流方向不对，应该是从上往下」；v477 修复 tex.offset.y -=→+=。
 真实水帘横波纹 alpha 0.06~0.36 对比度不足（首版行互相关 shift=0 实锤=量化失效），改机制对照实验：
 测试贴图（白底+canvas 顶行黑线，flipY 后=纹理 v 高处）同款 RepeatWrapping+PlaneGeometry，offset.y+=0.2 后
 黑线屏幕 y 应增大（下移）——证明 offset.y+= ⇒ 内容下移=「水从上往下」语义，映射到真实水帘同参数消费点。
 断言：1 版本≥477；2 机制实验黑线下移≥8px；3 真实水帘摆位截图（肉眼参考）；4 pageerror 零。
 自检图纪律：截图落盘贴路径不 open。
"""
import atexit, os, subprocess, time
from playwright.sync_api import sync_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shots"); os.makedirs(OUT, exist_ok=True)
PORT = 8167
srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", HERE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(srv.terminate)
time.sleep(0.8)
if srv.poll() is not None: raise SystemExit("http.server 启动失败（端口被占）——先查占用再重跑")

checks = []
def check(name, ok, detail=""):
    checks.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")

def darkest_row(png, x0, x1, y0, y1):
    """找区域内行亮度最小的行（黑线所在）"""
    im = Image.open(png).convert("L").load()
    rows = [(sum(im[x, y] for x in range(x0, x1)), y) for y in range(y0, y1)]
    return min(rows)[1]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--enable-unsafe-webgpu"])
    page = browser.new_context(viewport={"width": 1280, "height": 800}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{PORT}/index.html?nogate=1&v={int(time.time()*1000)}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(1200)
    ver = page.evaluate("window.__PRW_FACTORY_VER")
    check("1 版本指纹 ≥477", ver >= 477, f"ver={ver}")

    # ---- 机制对照实验：同款贴图参数（RepeatWrapping/PlaneGeometry/CanvasTexture flipY 默认）----
    page.evaluate("""(() => {
      const d = window.ride._dbg, T = d.THREE;
      d.state.paused = true;
      const cv = document.createElement('canvas'); cv.width = 8; cv.height = 64;
      const cx = cv.getContext('2d');
      cx.fillStyle = '#fff'; cx.fillRect(0, 0, 8, 64);
      cx.fillStyle = '#000'; cx.fillRect(0, 0, 8, 4);   // 顶部黑线（flipY 后=纹理 v 高处）
      const tex = new T.CanvasTexture(cv); tex.wrapS = tex.wrapT = T.RepeatWrapping; tex.repeat.set(1, 1);
      const mesh = new T.Mesh(new T.PlaneGeometry(2, 2), new T.MeshBasicMaterial({ map: tex }));
      mesh.userData.tex = tex;
      window.__mechMesh = mesh;
      d.scene.add(d.camera);   // 相机入场景图=子 mesh 世界矩阵随 rAF 更新
      d.camera.add(mesh);
      mesh.position.set(0, 0, -5);   // 相机局部 -z=视线方向（世界坐标 z=-5 在车后=首版实锤没渲染）
      d.renderer.render(d.scene, d.camera);
    })()""")
    page.wait_for_timeout(120)
    pA = os.path.join(OUT, "v477-mech-off0.png")
    page.screenshot(path=pA)
    page.evaluate("""(() => {
      const d = window.ride._dbg;
      window.__mechMesh.userData.tex.offset.y += 0.2;
      d.renderer.render(d.scene, d.camera);
    })()""")
    page.wait_for_timeout(120)
    pB = os.path.join(OUT, "v477-mech-off02.png")
    page.screenshot(path=pB)
    rA = darkest_row(pA, 600, 680, 200, 600)
    rB = darkest_row(pB, 600, 680, 200, 600)
    check("2 机制实验：offset.y+=0.2 黑线下移≥8px（=内容下滑=水从上往下）", rB - rA >= 8, f"黑线行 A={rA} B={rB} Δ={rB-rA}")
    page.evaluate("window.__mechMesh.parent.remove(window.__mechMesh)")   # mesh 挂在 camera 下（camera.add），须从 parent 摘=后续真实水帘截图不被白块污染

    # ---- 真实水帘摆位截图（肉眼参考资产；波纹对比度不足不做像素断言）----
    anchor = page.evaluate("""(() => {
      const d = window.ride._dbg;
      for (let i = 2; i < 80; i++) { const c = d.ci.curtain.of(i); if (c && c.s > 1000) return { i: c.i, s: c.s, kind: c.kind }; }
      return null;
    })()""")
    assert anchor, "80 个锚里没找到 curtain"
    snap = page.evaluate("""(() => {
      const d = window.ride._dbg;
      d.ci.petReset();
      window.ride.setS(""" + str(anchor["s"] - 8) + """);
      d.state.lat = 0; d.state.latVel = 0;
      d.ci.curtain.tick(0.016);
      d.state.paused = true;
      document.querySelector('#pausefx').style.display = 'none';
      return d.ci.curtain.rd();
    })()""")
    ok3 = snap.get("vis") and snap.get("open") is None
    check("3 真实水帘摆位（vis=true 未破幕）", ok3, str(snap))
    if ok3:
        page.wait_for_timeout(300)
        pc = os.path.join(OUT, "v477-curtain-live.png")
        page.screenshot(path=pc)
        print(f"   -> {os.path.relpath(pc, HERE)}")

    check("4 pageerror 零", not errors, str(errors[:3]))
    browser.close()

fails = [c for c in checks if not c[1]]
print(f"\n{'ALL GREEN' if not fails else 'FAIL'}  ({len(checks) - len(fails)}/{len(checks)})")
raise SystemExit(1 if fails else 0)
