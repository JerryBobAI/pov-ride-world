// OTHERWORLD RIDE 桌面壳（Electron 最小壳,Steam 候选)
// 游戏本体零改动:壳内注册 game:// 协议,把仓库根(index.html 所在)当静态根伺服。
// 为什么不用 file://:游戏主脚本是 inline module + importmap,ES modules 在 file:// 下被 CORS 拦死。
// 不接任何 updater:Steam 渠道由 Steam 管更新;自分发态也不弹更新逻辑(最小壳原则)。
import { app, BrowserWindow, protocol } from 'electron';
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

// ROOT:开发态=仓库根(index.html 所在);打包态=Resources/game(electron-builder extraResources 落位)
const ROOT = app.isPackaged
  ? path.join(process.resourcesPath, 'game')
  : path.resolve(import.meta.dirname, '..');
const SMOKE = process.argv.includes('--smoke');
const PADTEST = process.argv.includes('--padtest');

// ---- game://local 私有协议(必须在 app.ready 前注册特权) ----
// standard:true = 相对路径/importmap 解析成立;secure = 当 https 对待(clipboard 等安全 API 可用)
protocol.registerSchemesAsPrivileged([
  { scheme: 'game', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true, codeCache: true } },
]);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.css': 'text/css',
  '.json': 'application/json',
  '.webmanifest': 'application/manifest+json',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.ico': 'image/x-icon',
  '.ogg': 'audio/ogg',
  '.wav': 'audio/wav',
  '.mp3': 'audio/mpeg',
  '.m4a': 'audio/mp4',
  '.mp4': 'video/mp4',
  '.webm': 'video/webm',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.bin': 'application/octet-stream',
  '.wasm': 'application/wasm',
};

async function handleGameRequest(req) {
  const u = new URL(req.url);
  // local=发布观感;localhost 命中游戏 DBG_OK 白名单=调试全局可用(--padtest 用)
  if (u.hostname !== 'local' && u.hostname !== 'localhost') return new Response('forbidden', { status: 403 });
  let p = decodeURIComponent(u.pathname);
  if (p.endsWith('/')) p += 'index.html';
  const abs = path.normalize(path.join(ROOT, p));
  if (abs !== ROOT && !abs.startsWith(ROOT + path.sep)) return new Response('forbidden', { status: 403 });

  let body;
  try {
    body = await readFile(abs);   // 单文件架构 + 资源总量小,整读足够;Range 见下
  } catch {
    return new Response('not found', { status: 404 });
  }
  const type = MIME[path.extname(abs).toLowerCase()] ?? 'application/octet-stream';
  const headers = { 'content-type': type, 'access-control-allow-origin': 'game://local' };

  // 音频元素会发 Range 请求,给 206 兜底(fetch+decodeAudioData 不需要,但别让它成为暗坑)
  const range = req.headers.get('range');
  const m = range?.match(/bytes=(\d+)-(\d*)/);
  if (m) {
    const start = Number(m[1]);
    const end = m[2] ? Number(m[2]) : body.length - 1;
    const chunk = body.subarray(start, end + 1);
    return new Response(chunk, {
      status: 206,
      headers: { ...headers, 'content-range': `bytes ${start}-${end}/${body.length}`, 'content-length': String(chunk.length) },
    });
  }
  return new Response(body, { headers });
}

// ---- 手柄桥:页面内 rAF 轮询 Gamepad API,差分成合成键盘事件(游戏在 window 挂 keydown、零 isTrusted 检查=与真键同管道) ----
// 布局(用户裁决 2026-11-26):左摇杆 X=左右转向 | 右摇杆 Y=上加速/下减速 | A/左键=Space 跳 | B/右键=KeyF 扔石/刺 | Y=KeyG 切换
// 左摇杆 Y 也作油门别名(与右摇杆 Y 取幅值大者)=Xbox 单摇杆习惯直通;standard mapping 手柄(Xbox/PS/ESP32)全部即插即用
const PAD_BRIDGE_JS = `
(() => {
  if (window.__PRW_PAD_BRIDGE) return;
  const B = window.__PRW_PAD_BRIDGE = { sent: {}, downs: 0, ups: 0 };
  const PIN = 0.35, POUT = 0.25;   // 迟滞死区:进 0.35 出 0.25,防抖不粘滞
  const tri = (v, prev) => prev === 1 ? (v > POUT ? 1 : (v < -PIN ? -1 : 0))
                        : prev === -1 ? (v < -POUT ? -1 : (v > PIN ? 1 : 0))
                        : (v > PIN ? 1 : v < -PIN ? -1 : 0);
  const st = {};
  const send = (code, down) => {
    if (st[code] === down) return;
    st[code] = down;
    down ? B.downs++ : B.ups++;
    window.dispatchEvent(new KeyboardEvent(down ? 'keydown' : 'keyup', {
      code, key: code === 'Space' ? ' ' : code, bubbles: true, cancelable: true,
    }));
  };
  let lx = 0, ly = 0, ry = 0;
  const tick = () => {
    let p = null;
    for (const g of (navigator.getGamepads ? navigator.getGamepads() : []))
      if (g && g.connected) { p = g; break; }
    if (p) {
      const a = p.axes || [], b = p.buttons || [];
      const bp = i => !!(b[i] && (b[i].pressed || b[i].value > 0.5));
      lx = tri(a[0] || 0, lx);                       // 左摇杆 X=转向
      ly = tri(a[1] || 0, ly);                       // 左摇杆 Y=油门别名
      ry = tri(a[3] || 0, ry);                       // 右摇杆 Y=油门
      const th = Math.abs(ly) >= Math.abs(ry) ? ly : ry;
      send('ArrowLeft',  lx === -1);
      send('ArrowRight', lx === 1);
      send('ArrowUp',    th === -1);
      send('ArrowDown',  th === 1);
      send('Space', bp(0));
      send('KeyF',  bp(1));
      send('KeyG',  bp(2));
    } else {
      for (const c of Object.keys(st)) send(c, false);   // 拔线=全松,防卡键
    }
    B.sent = { ...st };
    requestAnimationFrame(tick);
  };
  addEventListener('gamepadconnected', e => console.log('[pad桥] 已连接:', e.gamepad.id, 'mapping=' + e.gamepad.mapping));
  addEventListener('gamepaddisconnected', e => console.log('[pad桥] 已断开:', e.gamepad.id));
  requestAnimationFrame(tick);
})();
`;

function injectPadBridge(win) {
  win.webContents.executeJavaScript(PAD_BRIDGE_JS, true).catch(() => {});
}

function makeWindow({ show, host = 'local' }) {
  const win = new BrowserWindow({
    width: 1280,
    height: 720,
    show,                       // smoke 模式永不弹窗,后台截 page
    title: 'OTHERWORLD RIDE · 异界骑行',
    backgroundColor: '#0b0e1a',
    webPreferences: {
      // 最小壳:无 preload、无 node 集成,游戏就是纯网页
      autoplayPolicy: 'no-user-gesture-required',
      backgroundThrottling: false,   // 失焦不降帧,桌面游戏语义
    },
  });
  win.loadURL(`game://${host}/index.html`);
  win.webContents.on('did-finish-load', () => injectPadBridge(win));   // 语言切换会 reload,每次载入都重注入(脚本幂等)
  return win;
}

// ---- smoke 模式:隐藏窗口 + 落定后体检 + capturePage 存 shots/ + 退出码 ----
// 验证项:module/importmap 生效(__PRW_FACTORY_VER)、WebGPU 可用性、Gamepad API、canvas 存在、致命 console 错误
async function smoke() {
  const win = makeWindow({ show: false });
  const errors = [];
  win.webContents.on('console-message', (_e, level, message) => {
    if (level >= 2) errors.push(message.slice(0, 200));   // 2=warn 3=error
  });
  await win.loadURL('game://local/index.html');

  // 等游戏落定:轮询 __PRW_FACTORY_VER + canvas,最多 45s
  let checks = null;
  for (let waited = 0; waited <= 45000; waited += 1500) {
    await new Promise(r => setTimeout(r, waited === 0 ? 3000 : 1500));
    checks = await win.webContents.executeJavaScript(`(() => ({
      ver: window.__PRW_FACTORY_VER ?? null,
      canvas: !!document.querySelector('canvas'),
      webgpu: typeof navigator.gpu !== 'undefined',
      gamepad: typeof navigator.getGamepads === 'function',
      ready: document.readyState,
    }))()`, true).catch(() => null);
    if (checks?.ver != null && checks?.canvas) break;
  }
  await new Promise(r => setTimeout(r, 10000));   // 渲染落定余量

  const png = await win.webContents.capturePage();
  const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
  // 开发态落仓库 shots/;打包态落 userData(包内只读),验证命令自行拷回
  const shotDir = app.isPackaged ? app.getPath('userData') : path.resolve(ROOT, 'shots');
  const shot = path.join(shotDir, `electron-smoke-${stamp}.png`);
  await writeFile(shot, png.toPNG());

  // SDK 环境噪音 + Electron 开发态安全提示(打包态消失)不算
  const fatal = errors.filter(e => !/crazygames|net::ERR|Electron Security Warning/i.test(e));
  const ok = checks?.ver != null && checks?.canvas && fatal.length === 0;
  console.log(`[smoke] checks=${JSON.stringify(checks)}`);
  console.log(`[smoke] console 错误 ${fatal.length} 条(含 SDK 噪音 ${errors.length} 条)`);
  fatal.slice(0, 8).forEach(e => console.log(`[smoke]   · ${e}`));
  console.log(`[smoke] 截图 ${shot}`);
  console.log(`[smoke] ${ok ? 'PASS' : 'FAIL'}`);
  app.exit(ok ? 0 : 1);
}

// ---- padtest:假手柄验证手柄桥全链路(按住→翻转→拔线),无需真硬件 ----
async function padtest() {
  const win = makeWindow({ show: false, host: 'localhost' });   // localhost=DBG_OK
  await win.loadURL('game://localhost/index.html');
  await new Promise(r => setTimeout(r, 3000));
  await win.webContents.executeJavaScript(`
    (() => {
      const fake = { connected: true, mapping: 'standard', id: 'probe-pad', index: 0,
        axes: [-0.8, 0, 0, -0.7],
        buttons: [{ pressed: true, value: 1 }, { pressed: true, value: 1 }, { pressed: false, value: 0 }] };
      window.__FAKE_PAD = fake;
      navigator.getGamepads = () => [fake];
      window.__KEY_SPY = [];
      addEventListener('keydown', e => window.__KEY_SPY.push(['d', e.code]), true);
      addEventListener('keyup', e => window.__KEY_SPY.push(['u', e.code]), true);
      return true;
    })()
  `, true);
  await new Promise(r => setTimeout(r, 1500));
  const p1 = await win.webContents.executeJavaScript(`({
    sent: window.__PRW_PAD_BRIDGE.sent,
    spy: window.__KEY_SPY.slice(),
  })`, true);
  await win.webContents.executeJavaScript(`
    (() => { const f = window.__FAKE_PAD;
      f.axes = [0.8, 0, 0, 0];                             // 翻转:右转+油门回中
      f.buttons.forEach(b => { b.pressed = false; b.value = 0; });
      return true; })()
  `, true);
  await new Promise(r => setTimeout(r, 1200));
  const p2 = await win.webContents.executeJavaScript(`({
    sent: window.__PRW_PAD_BRIDGE.sent, ups: window.__PRW_PAD_BRIDGE.ups,
  })`, true);
  await win.webContents.executeJavaScript(`(window.__FAKE_PAD.connected = false) && true`, true);
  await new Promise(r => setTimeout(r, 800));
  const p3 = await win.webContents.executeJavaScript(`window.__PRW_PAD_BRIDGE.sent`, true);

  const png = await win.webContents.capturePage();
  const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
  // 与 smoke 同规则:开发态落仓库 shots/,打包态落 userData(包内只读)
  const shotDir = app.isPackaged ? app.getPath('userData') : path.resolve(ROOT, 'shots');
  const shot = path.join(shotDir, `padtest-${stamp}.png`);
  await writeFile(shot, png.toPNG());

  const ok = !!p1.sent
    && p1.sent.ArrowLeft === true && p1.sent.ArrowUp === true && p1.sent.Space === true && p1.sent.KeyF === true
    && p1.spy.some(s => s[0] === 'd' && s[1] === 'ArrowLeft')
    && p2.sent.ArrowRight === true && p2.sent.ArrowLeft === false && p2.sent.ArrowUp === false && p2.sent.Space === false && p2.sent.KeyF === false
    && p3.ArrowRight === false && p3.Space === false;
  console.log(`[padtest] p1 左转+加速+跳+扔 = ${JSON.stringify(p1.sent)} spy含按下=${p1.spy.some(s => s[0] === 'd' && s[1] === 'ArrowLeft')}`);
  console.log(`[padtest] p2 翻转右转+全松   = ${JSON.stringify(p2.sent)} ups=${p2.ups}`);
  console.log(`[padtest] p3 拔线防卡键     = ${JSON.stringify(p3)}`);
  console.log(`[padtest] 截图 ${shot}`);
  console.log(`[padtest] ${ok ? 'PASS' : 'FAIL'}`);
  app.exit(ok ? 0 : 1);
}

app.whenReady().then(async () => {
  protocol.handle('game', handleGameRequest);
  if (SMOKE) return smoke();
  if (PADTEST) return padtest().catch(e => {   // 探针永不挂死:任何异常=FAIL 退出
    console.error('[padtest] FAIL', e?.message ?? e);
    app.exit(1);
  });
  const win = makeWindow({ show: true });
  win.on('closed', () => app.quit());
});
app.on('window-all-closed', () => app.quit());
