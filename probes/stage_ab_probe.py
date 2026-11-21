"""stage A/B 探针 v14——主 sun 影子复活终局轮（第 14 轮）
v13 漏洞: WebGPURenderer.shadowMap 可能无 needsUpdate 属性(WebGLRenderer API),设了=空转
本轮两个候选机制一次测完:
  T shot = toggle 测试: sun.castShadow 跨帧 false→true,模拟影子灯集合变化触发重建
  S/B shot = swap 测试: 删主 sun,运行时新建同参数白光灯顶上(Sun2 已反复证明能投影的路径)
A = 现状顶阳无影(项目修复后代码),B = 修活+43° 斜阳
"""
import os, time
from playwright.sync_api import sync_playwright

PORT = os.environ.get("PRW_PORT", "8123")
WEBGL = os.environ.get("PRW_WEBGL", "")   # =1 走 WebGL backend 分流
URL = "http://localhost:%s/index.html?s=1%s&v=%d" % (PORT, "&webgl=1" if WEBGL == "1" else "", int(time.time()))
OUT = "/tmp/stage-ab"
os.makedirs(OUT, exist_ok=True)
CAM_S = [400, 2500, 5200, 8600]

# 停驻+第三人称追尾机位
PARK = """
(s) => {
  const d = window.ride._dbg;
  d.state.paused = false;
  d.state.auto = false;
  for (const k of ['ArrowUp','ArrowDown','ArrowLeft','ArrowRight']) d.keys[k] = false;
  d.state.reverse = false;
  d.state.camS = s;
  d.state.speed = d.state.targetSpeed = 0;
  d.padSync(1/60);
  d.chaseSet(0.94);
  d.state.paused = true;
}
"""

# 第一步:斜阳+toggle 第一半(false)+打印 shadowMap API 形状
TOGGLE_OFF = """
() => {
  const d = window.ride._dbg;
  d.sunDir.set(-0.45, 0.62, -0.40).normalize();   // 85° 顶阳 → 43° 斜阳
  const sm = d.renderer.shadowMap || {};
  const smKeys = Object.getOwnPropertyNames(Object.getPrototypeOf(sm)).concat(Object.keys(sm)).join(',');
  let sun = null; d.scene.traverse(o => { if (o.isDirectionalLight && !sun) sun = o; });
  sun.castShadow = false;
  return 'castShadow=false; shadowMap keys=[' + smKeys + ']';
}
"""

# 第二步:翻回 true(与上一句隔 ≥1 渲染帧,确保集合变化被观察到)
TOGGLE_ON = """
() => {
  const d = window.ride._dbg;
  let sun = null; d.scene.traverse(o => { if (o.isDirectionalLight && !sun) sun = o; });
  sun.castShadow = true;
  return 'castShadow=true';
}
"""

# 第三步:swap——删主 sun,运行时新建同参数白光灯(挂在 window.__ns 供后续机位跟随)
SWAP = """
() => {
  const d = window.ride._dbg;
  const T = d.THREE;
  let old = null; d.scene.traverse(o => { if (o.isDirectionalLight && !old) old = o; });
  d.scene.remove(old);
  const ns = new T.DirectionalLight(0xffffff, 1.6);
  ns.castShadow = true;
  ns.shadow.mapSize.set(1024, 1024);
  ns.shadow.camera.left = -140; ns.shadow.camera.right = 140;
  ns.shadow.camera.top = 140; ns.shadow.camera.bottom = -140;
  ns.shadow.camera.near = 20; ns.shadow.camera.far = 420;
  ns.shadow.camera.updateProjectionMatrix();
  ns.shadow.bias = -0.0004; ns.shadow.normalBias = 0.02;
  d.scene.add(ns, ns.target);
  ns.position.copy(d.camera.position).addScaledVector(d.sunDir, 180);
  ns.target.position.copy(d.camera.position);
  window.__ns = ns;
  return 'swapped: old removed, new white 1.6 added';
}
"""

# swap 后每个机位:新灯跟随相机(swap 灯不在每帧更新路径上)
FOLLOW = """
() => {
  const d = window.ride._dbg;
  const ns = window.__ns;
  if (!ns) return 'no-ns';
  ns.position.copy(d.camera.position).addScaledVector(d.sunDir, 180);
  ns.target.position.copy(d.camera.position);
  return 'followed';
}
"""

def shot(page, name):
    path = f"{OUT}/{name}.png"
    page.screenshot(path=path)
    print("shot", name, os.path.getsize(path))

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 1600, "height": 900})
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(3500)
    print("teachAll:", page.evaluate("(() => { const d = window.ride._dbg; return typeof d.teachAll === 'function' ? (d.teachAll(), 'ok') : 'absent'; })()"))

    s0 = CAM_S[0]
    page.evaluate(PARK, s0)
    page.wait_for_timeout(1100)
    shot(page, f"A_s{s0}")

    msg = page.evaluate(TOGGLE_OFF)
    print("toggle_off:", msg)
    page.wait_for_timeout(150)   # ≥1 渲染帧,让 castShadow=false 的集合变化被观察到
    msg = page.evaluate(TOGGLE_ON)
    print("toggle_on:", msg)
    page.wait_for_timeout(1500)  # shadow 重烘焙
    shot(page, f"T_s{s0}")       # toggle 单变量结果

    msg = page.evaluate(SWAP)
    print("swap:", msg)
    page.wait_for_timeout(1500)
    shot(page, f"S_s{s0}")       # swap 后(=最终 B 形态)

    for s in CAM_S[1:]:
        page.evaluate(PARK, s)
        page.wait_for_timeout(300)
        page.evaluate(FOLLOW)
        page.wait_for_timeout(1100)
        page.evaluate(f"(() => {{ window.ride._dbg.state.camS = {s}; }})()")
        page.wait_for_timeout(700)
        shot(page, f"B_s{s}")

    browser.close()
print("done →", OUT)
