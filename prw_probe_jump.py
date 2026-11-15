"""prw_probe_jump.py — CI24 快速跳全家桶落位探针（v446）

?道具=N 统一表驱动：14 参数逐个加载页面（URL 参数只在加载期消费，单页无法多参数复测），
断言落位 = 锚前 60m + lat 对准道具道。锚期望在页面内用与跳转块完全相同的 ci 口、
同 400 上限、同「第 N 个可玩锚（s>120 滤 0 号格出生地锚——banana/pet/flock/curtain
的 i=0 恰在 s=0 掷中，setS(-60) 无效=落位失败，CI24 首跑实锤）」枚举复算——确定性恒同。
读数时序：wait_for_function 返回时游戏已真跑数帧（实测漂 ~5.5m、lat 向中线漂 ≤0.5）；
evaluate 内先置 paused 冻结再读数，dS 断言窗 [50, 78]、lat 窗 ±0.65。
"""
import os, sys, time
from playwright.sync_api import sync_playwright

PORT = os.environ.get("PRW_PORT", "3120")   # v453 对齐 prw_probe.py 默认（曾写 3121=两探针默认不一致，裸跑 CI24 连接拒绝，Codex adversarial 实锤；worktree 并行会话各挂 PRW_PORT=自己端口）
results = []

def check(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL") + f"  {name}  {detail}")

# URL 参数键 → ci 口路径（页面内 split('.') 查表解析，不用 eval）
OF_PATHS = {
    "portal":  "portal.of",
    "piano":   "piano.of",
    "curtain": "curtain.raw",
    "pet":     "pet.of",
    "flock":   "flock.of",
    "ring":    "rings.of",
    "jump":    "ramp.of",
    "boost":   "boost.of",
    "sign":    "sign.of",
    "pool":    "puddle.of",
    "banana":  "banana.of",
    "bump":    "bumpOf",
    "gap":     "gapOf",
    "bomb":    "bombOf",
}
# 这三键的跳转 lambda 显式丢弃 off（sign 路外牌落路中 / curtain 幕平面 / piano 板前），
# 期望 lat 恒 0——即便 ci 原始对象带同名字段
S_ONLY = {"piano", "curtain", "sign"}

JS = """(path) => {
  const d = window.ride._dbg, ci = d.ci;
  d.state.paused = true;                                   // 冻结骑行：读数不再漂
  let of = ci;
  for (const seg of path.split('.')) of = of ? of[seg] : undefined;
  if (typeof of !== 'function') return { skip: 2, path };
  let hit = null;
  for (let i = 0; i < 400 && !hit; i++) {                  // 与跳转块同款枚举（第 1 个可玩锚 s>120；piano 的 of 返回原始对象只有 s0——游戏端 lambda 已归一 {s: p.s0}，探针端直接走 ci 口须自做 fallback）
    const p = of(i);
    const ps = p ? (p.s !== undefined ? p.s : p.s0) : undefined;
    if (p && ps > 120) hit = p;
  }
  if (!hit) return { skip: 1 };
  const s = hit.s !== undefined ? hit.s : hit.s0;          // piano 返回 {s0,...}
  return { skip: 0, exp: +s.toFixed(1), camS: +d.state.camS.toFixed(1), lat: +d.state.lat.toFixed(2),
           expLat: hit.off !== undefined ? +hit.off.toFixed(2) : 0,
           dS: +(s - d.state.camS).toFixed(1) };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    ver0 = None

    for key, path in OF_PATHS.items():
        url = f"http://localhost:{PORT}/index.html?{key}=1&s=1&v={int(time.time())}"
        errs = []
        handler = lambda e: errs.append(str(e)[:200])
        page.on("pageerror", handler)
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
        except Exception as e:
            check(f"CI24 ?{key}=1 落位", False, f"页面挂载失败（TDZ/语法炸）：{str(e)[:120]}")
            page.remove_listener("pageerror", handler)
            continue
        ver = page.evaluate("() => window.__PRW_FACTORY_VER")
        if ver0 is None:
            ver0 = ver
        elif ver != ver0:
            check(f"CI24 ?{key}=1 落位", False, f"ver 漂移 {ver0}->{ver}")
            page.remove_listener("pageerror", handler)
            continue
        r = page.evaluate(JS, path)
        page.remove_listener("pageerror", handler)
        if r.get("skip") == 2:
            check(f"CI24 ?{key}=1 落位", False, f"ci 口缺失：{r.get('path')}")
        elif r.get("skip") == 1:
            check(f"CI24 ?{key}=1 落位", False, "锚枚举空（400 内无非 null）")
        else:
            dS, lat = r["dS"], r["lat"]
            expLat = 0.0 if key in S_ONLY else r["expLat"]
            ok = 50 <= dS <= 78 and abs(lat - expLat) < 0.65 and not errs
            check(f"CI24 ?{key}=1 落位", ok,
                  f"锚 s={r['exp']} dS={dS}（期望≈60 前方）lat={lat} expLat={expLat}"
                  + (f" pageerr={errs[:1]}" if errs else ""))

    browser.close()

print(f"ver: {ver0 if ver0 is not None else 'UNREAD（全部挂载失败，检查端口/服务）'}")
fails = [r for r in results if not r[1]]
print(f"\n==== {len(results) - len(fails)}/{len(results)} PASS ====")
sys.exit(1 if fails else 0)
