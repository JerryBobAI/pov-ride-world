"""v647 气球粉碎碎片 headless 视觉验收（ITERATION_SPEC 10.197）
碎片=MeshStandardMaterial 非 additive+InstancedMesh——v645 实锤缺陷类是「additive 贴图类」,
非 additive 普通材质按 clone-Mesh 可渲染先例应有渲染;本探针同时是缺陷类边界实锤。
法：setS(p.s-11)+burst 同帧 evaluate（零漂移）→120ms/420ms 双帧截图（碎片散开中+半散）。
"""
import os, time
from playwright.sync_api import sync_playwright

PORT = os.environ.get("PRW_PORT", "8123")
OUT = "/tmp/prw_shred"

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--use-angle=metal",
                                      "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(f"http://127.0.0.1:{PORT}/index.html?nogate=1&v={int(time.time()*1000)}",
              wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
    page.wait_for_timeout(800)

    # 1) 找近处气球（扫格）
    pos = page.evaluate("""(() => {
      const bl = window.ride._dbg.ci.balloon;
      for (let i = 20; i < 400; i++) { const q = bl.of(i); if (q && q.s > 400) return { i, s: q.s, x: q.x, y: q.y, z: q.z, off: q.off }; }
      return null;
    })()""")
    assert pos, "窗内无气球"
    print(f"气球锚点 s={pos['s']:.0f} y={pos['y']:.2f}")

    # 2) 同帧定位+burst（零漂移=爆点恒在车前 11m）
    page.evaluate(f"window.ride.setS({pos['s'] - 11}); (() => {{ const bl = window.ride._dbg.ci.balloon; const q = bl.of({pos['i']}); if (q) bl.burst(q.x, q.y, q.z, {{r:1,g:0.54,b:0.54}}); }})()")
    page.wait_for_timeout(120)
    page.screenshot(path=f"{OUT}/shred_t120.png")
    page.wait_for_timeout(300)
    page.screenshot(path=f"{OUT}/shred_t420.png")
    print("双帧截图落盘")

    # 3) 顺手真扎一发的时序（可选补充帧）：再 burst 一次看满配 8 枚
    page.evaluate(f"window.ride.setS({pos['s'] - 11}); (() => {{ const bl = window.ride._dbg.ci.balloon; const q = bl.of({pos['i']}); if (q) bl.burst(q.x, q.y, q.z, {{r:1,g:0.3,b:0.3}}); }})()")
    page.wait_for_timeout(150)
    page.screenshot(path=f"{OUT}/shred_t150_2nd.png")

    browser.close()

print("== 完成：", OUT, "===")
