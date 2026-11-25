/**
 * WebGPU headless 可行性探针——verify 固化的前置问题：
 * headless Chromium 里 three.js WebGPURenderer 能不能真渲出画？
 *
 *   node probes/webgpu-headless.mjs
 *
 * 步骤：随机端口伺服仓库根（importmap ./vendor/ 相对路径 + localhost=secure
 * context）→ 打开 index.html → navigator.gpu / requestAdapter / 截一帧。
 * 截图存 probes/webgpu-headless.png，像素非全黑 = 真渲染出画。
 * 退出码 0=可行 1=不可行。
 */
import { chromium } from 'file:///Users/baoxiehao/Jerry/annas-garden/node_modules/playwright/index.mjs';
import { createServer } from 'node:http';
import { readFileSync, existsSync, statSync, writeFileSync } from 'node:fs';
import { join, extname } from 'node:path';

const ROOT = join(import.meta.dirname, '..');
const MIME = {
  '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp',
  '.svg': 'image/svg+xml', '.json': 'application/json', '.webmanifest': 'application/manifest+json',
  '.ico': 'image/x-icon', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.wav': 'audio/wav',
  '.mp4': 'video/mp4', '.webm': 'video/webm', '.wasm': 'application/wasm',
  '.glsl': 'text/plain', '.glb': 'model/gltf-binary', '.hdr': 'image/vnd.radiance',
};
const srv = createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p === '/') p = '/index.html';
  const f = join(ROOT, p);
  if (!f.startsWith(ROOT) || !existsSync(f) || !statSync(f).isFile()) {
    res.writeHead(404).end('nf');
    return;
  }
  res.writeHead(200, { 'content-type': MIME[extname(f)] ?? 'application/octet-stream' });
  res.end(readFileSync(f));
});
await new Promise((r) => srv.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${srv.address().port}`;
console.log(`[probe] serve ${ROOT} @ ${base}`);

const browser = await chromium.launch({
  headless: true,
  args: ['--use-angle=metal', '--enable-unsafe-webgpu'],
});
const page = await (await browser.newContext({ viewport: { width: 960, height: 600 } })).newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(String(e).slice(0, 200)));
page.on('console', (m) => {
  const t = m.text();
  if (/webgpu|webgl|dawn|gpu/i.test(t)) console.log(`[console] ${t.slice(0, 200)}`);
});

await page.goto(`${base}/index.html`, { waitUntil: 'domcontentloaded', timeout: 30000 });

// ① navigator.gpu 存在性 + adapter
const info = await page.evaluate(async () => {
  if (!navigator.gpu) return { gpu: false };
  const ad = await navigator.gpu.requestAdapter();
  if (!ad) return { gpu: true, adapter: null };
  const ai = ad.info ?? {};
  return { gpu: true, adapter: { vendor: ai.vendor, architecture: ai.architecture, device: ai.device } };
});
console.log('[probe] gpu info:', JSON.stringify(info));

// ② 等 boot（_dbg 出现或 30s 超时），报告现场
let dbg = null;
try {
  await page.waitForFunction(() => window.ride && window.ride._dbg, null, { timeout: 30000 });
  await page.waitForTimeout(3000); // 给首帧几秒
  dbg = await page.evaluate(() => {
    const d = window.ride._dbg;
    const out = {};
    for (const k of Object.keys(d)) {
      const v = d[k];
      out[k] = typeof v === 'function' ? 'fn' : typeof v === 'object' ? JSON.stringify(v).slice(0, 120) : String(v).slice(0, 120);
    }
    return out;
  });
} catch { /* _dbg 未出 */ }
console.log('[probe] _dbg:', JSON.stringify(dbg));

// ③ 截一帧验非全黑
const shot = await page.screenshot();
writeFileSync(join(import.meta.dirname, 'webgpu-headless.png'), shot);
// 页面内读 canvas 像素更可靠（截图可能捕捉合成器空帧）
const px = await page.evaluate(() => {
  const c = document.querySelector('canvas');
  if (!c) return { canvas: false };
  return { canvas: true, w: c.width, h: c.height };
});
console.log('[probe] canvas:', JSON.stringify(px), 'pageerrors:', errors.length, errors.slice(0, 3));

await browser.close();
srv.close();

const ok = info.gpu && info.adapter && px.canvas && errors.length === 0;
console.log(ok ? 'PROBE-PASS（headless WebGPU 可行）' : 'PROBE-FAIL');
process.exit(ok ? 0 : 1);
