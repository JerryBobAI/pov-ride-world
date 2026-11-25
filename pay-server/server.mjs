// pov-ride-world 支付服务端 —— access 协议（买断权益查询）
// 零依赖，Node 内置模块。
//   mock   ：不接支付宝——前端联调与参赛演示兜底（buyer 含 "paid"=已买断）
//   nowpay ：即刻收直连买断——purchase.consult 查权益（真通道）；charge.query 商品自检
//
// 契约（前端唯一依赖）：
//   GET /access?buyer=<uuid>
//     → 200 {"state":"allow"}                    已买断
//     → 200 {"state":"locked","purchase_url":"…"} 未买断，附带购买入口
//   前端约定 fail-open：本服务任何非 200 / 超时 / 非 JSON → 前端全放行、不弹 UI。
//   服务端自身异常也返回 allow（宁可漏发不可错锁；真实运营期若想反转为 fail-closed，改 catch 分支即可）。
//
// GET /product —— 部署自检：nowpay 模式下调 charge.query 直出商品可售状态。
import http from 'node:http';
import https from 'node:https';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

// ---- .env 装载（KEY=VALUE，# 注释；已存在的环境变量优先）----
function loadEnv() {
  try {
    const raw = fs.readFileSync(path.join(__dirname, '.env'), 'utf8');
    for (const line of raw.split('\n')) {
      const m = line.match(/^\s*([A-Z_][A-Z0-9_]*)\s*=(.*)$/);
      if (m && process.env[m[1]] === undefined) process.env[m[1]] = m[2].split('#')[0].trim();   // 剥行内注释（值本身不含 #）
    }
  } catch (_) { /* 无 .env = 纯环境变量运行 */ }
}
loadEnv();

const PORT = Number(process.env.PORT || 8124);
const PROVIDER = process.env.PAY_PROVIDER || 'mock'; // mock | nowpay | webpay
const ALLOW_ALL = process.env.PAY_ALLOW_ALL === '1'; // mock 专用：1=全放行（参赛免费兜底）
const BASE_URL = process.env.PAY_BASE_URL || `http://localhost:${PORT}`;

// ---- 支付宝 OpenAPI（nowpay 直连买断）----
const GATEWAY = process.env.ALIPAY_GATEWAY || 'https://openapi.alipay.com/gateway.do';
const APP_ID = process.env.ALIPAY_APP_ID || '';
const PRIV_KEY_PATH = process.env.ALIPAY_PRIVATE_KEY_PATH || '';
const ALIPAY_PUB_RAW = process.env.ALIPAY_PUBLIC_KEY || '';   // 支付宝公钥（开放平台加签后展示的裸 base64）：配了才验签
const PRODUCT_ID = process.env.NOWPAY_PRODUCT_ID || '';   // 即刻收小程序商品 ID（out_product_id）
const CALLBACK = process.env.PAY_CALLBACK_URL || `${BASE_URL}/index.html?pay_return=1`;   // 支付完回跳游戏页（前端见 pay_return 即重查 /access）

let PRIV_KEY = null;
function privKey() {
  if (PRIV_KEY) return PRIV_KEY;
  if (!PRIV_KEY_PATH) throw new Error('未配置 ALIPAY_PRIVATE_KEY_PATH');
  PRIV_KEY = fs.readFileSync(path.resolve(__dirname, PRIV_KEY_PATH), 'utf8');
  return PRIV_KEY;
}

// ---- 响应验签（防伪造 consult/query 响应解锁权益）----
// 规范：网关返回 {"<respKey>":{...},"sign":"…"}；待验串=respKey 的 JSON 原文（不可重序列化，键序/空白会变）
//      验签串=`${respKey}\n${原文}`，RSA-SHA256 / 支付宝公钥。失败抛 SignError → /access 对其 fail-closed（返回 locked，
//      与网络故障的 fail-open 区分：网络故障=商业常态宁可放行，验签失败=主动攻击必须关死）。
let ALIPAY_PUB = null;
function alipayPub() {
  if (ALIPAY_PUB) return ALIPAY_PUB;
  if (!ALIPAY_PUB_RAW) return null;
  const body = ALIPAY_PUB_RAW.replace(/-----(BEGIN|END)[^-]*-----/g, '').replace(/\s+/g, '');
  ALIPAY_PUB = `-----BEGIN PUBLIC KEY-----\n${body.replace(/(.{64})/g, '$1\n').trim()}\n-----END PUBLIC KEY-----\n`;
  return ALIPAY_PUB;
}

function extractRaw(text, respKey) {   // 从响应原文中抠出 "<respKey>":{...} 的原文（大括号配对扫描，跳过字符串字面量）
  const m = text.match(new RegExp(`"${respKey}"\\s*:\\s*`));
  if (!m) return null;
  let i = m.index + m[0].length;
  if (text[i] !== '{') return null;
  const start = i;
  let depth = 0, inStr = false, esc = false;
  for (; i < text.length; i++) {
    const ch = text[i];
    if (inStr) { if (esc) esc = false; else if (ch === '\\') esc = true; else if (ch === '"') inStr = false; continue; }
    if (ch === '"') inStr = true;
    else if (ch === '{') depth++;
    else if (ch === '}') { depth--; if (!depth) return text.slice(start, i + 1); }
  }
  return null;
}

function verifyResp(text, respKey, data) {   // 配了支付宝公钥则强制验签；失败抛 SignError
  const pub = alipayPub();
  if (!pub) return;   // 未配置=跳过（本地联调）；正式收费必须配置
  const sign = data && data.sign;
  if (!sign) throw Object.assign(new Error('响应缺 sign 字段'), { code: 'ALIPAY_SIGN' });
  const raw = extractRaw(text, respKey);
  if (!raw) throw Object.assign(new Error(`响应原文无法提取 ${respKey}`), { code: 'ALIPAY_SIGN' });
  const ok = crypto.createVerify('RSA-SHA256').update(`${respKey}\n${raw}`, 'utf8').verify(pub, sign, 'base64');
  if (!ok) throw Object.assign(new Error('支付宝响应验签失败'), { code: 'ALIPAY_SIGN' });
}

function nowStamp() {   // 网关要求 yyyy-MM-dd HH:mm:ss（本机时区）
  const d = new Date(), p = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

function alipaySign(params) {   // RSA2 = SHA256withRSA：key 字典序拼串 → 私钥签名 → base64
  const content = Object.keys(params).sort().map(k => `${k}=${params[k]}`).join('&');
  return crypto.createSign('RSA-SHA256').update(content, 'utf8').sign(privKey(), 'base64');
}

function alipayPost(form) {   // 网关 POST（x-www-form-urlencoded）→ JSON
  const body = Object.entries(form).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join('&');
  return new Promise((resolve, reject) => {
    const u = new URL(GATEWAY);
    const req = https.request({
      hostname: u.hostname, port: 443, path: u.pathname + (u.search || ''), method: 'POST',
      headers: { 'content-type': 'application/x-www-form-urlencoded', 'content-length': Buffer.byteLength(body) },
    }, res => {
      const bufs = [];   // 按字节收集——网关响应实测 GBK 编码（charset=utf-8 请求下仍回 GBK），逐 chunk 按 UTF-8 拼串会把中文损坏成 U+FFFD 不可逆
      res.on('data', c => bufs.push(c));
      res.on('end', () => {
        const raw = Buffer.concat(bufs);
        let text;
        try { text = new TextDecoder('utf-8', { fatal: true }).decode(raw); }   // 合法 UTF-8 直用
        catch (_) { text = new TextDecoder('gbk').decode(raw); }                // 否则按 GBK（网关实测行为）
        let json;
        try { json = JSON.parse(text); } catch (_) { reject(new Error(`网关响应非 JSON: ${text.slice(0, 200)}`)); return; }
        resolve({ json, text });   // text 原文随行——验签要对原文，不可重序列化
      });
    });
    req.on('error', reject);
    req.setTimeout(10000, () => req.destroy(new Error('网关超时 10s')));
    req.end(body);
  });
}

async function alipayCall(method, biz) {   // 公共参数 + biz_content + RSA2 签名 → 提取响应 → code 校验
  const params = {
    app_id: APP_ID, method, charset: 'utf-8', sign_type: 'RSA2',
    timestamp: nowStamp(), version: '1.0',
    biz_content: JSON.stringify(biz),
  };
  params.sign = alipaySign(params);
  const { json, text } = await alipayPost(params);
  const respKey = method.replace(/\./g, '_') + '_response';
  const resp = json[respKey];
  if (!resp) throw new Error(`响应缺 ${respKey}: ${JSON.stringify(json).slice(0, 200)}`);
  if (String(resp.code) !== '10000') throw new Error(`[${resp.code}] ${resp.msg}${resp.sub_code ? ' ' + resp.sub_code : ''}${resp.sub_msg ? ' ' + resp.sub_msg : ''}`);
  verifyResp(text, respKey, json);   // 配了支付宝公钥=强制验签（失败抛 SignError → /access fail-closed）
  return resp;
}

async function nowpayConsult(buyer) {   // 买断权益查询；biz 参数蛇形=nowpay-direct 文档实锚（控制台文案 outProductId 为展示名）
  return alipayCall('alipay.aipay.nowpaydirect.purchase.consult', {
    out_product_id: PRODUCT_ID,
    external_buyer_id: buyer,
    callback_url: CALLBACK,
  });
}

// ---- providers：async (buyer) => {state:'allow'} | {state:'locked',purchase_url} ----
const providers = {
  mock: async (buyer) => {
    if (ALLOW_ALL) return { state: 'allow' };
    if (String(buyer || '').includes('paid')) return { state: 'allow' };
    return { state: 'locked', purchase_url: `${BASE_URL}/mock-purchase-page?buyer=${encodeURIComponent(buyer)}` };
  },

  nowpay: async (buyer) => {
    const r = await nowpayConsult(buyer);
    if (r.decision === 'ALLOW') return { state: 'allow' };
    if (r.decision === 'PURCHASE_REQUIRED') return { state: 'locked', purchase_url: r.purchase_url || r.purchase_qr_code || '' };
    console.log(`[nowpay] DENY buyer=${buyer} reason=${r.reason_code || '-'}`);   // DENY：不放行不建入口
    return { state: 'locked', purchase_url: '' };
  },

  // TODO(公开通道兜底)：AI 网页应用收款（alipay-aipay Skill / 网页支付按钮）
  //   需要 buyer→订单表（本地 JSON 或 sqlite）记录买断；下单接口另议
  webpay: null,
};

const provider = providers[PROVIDER];
if (!provider) {
  console.error(`[pay-server] unknown PAY_PROVIDER: ${PROVIDER}（可选：mock/nowpay/webpay）`);
  process.exit(1);
}
if (PROVIDER === 'nowpay') {
  const missing = [
    !APP_ID && 'ALIPAY_APP_ID',
    !PRIV_KEY_PATH && 'ALIPAY_PRIVATE_KEY_PATH',
    !PRODUCT_ID && 'NOWPAY_PRODUCT_ID',
  ].filter(Boolean);
  if (missing.length) {
    console.error(`[pay-server] nowpay 缺配置: ${missing.join(', ')} —— cp .env.example .env 后填写`);
    process.exit(1);
  }
  console.log(`[pay-server] nowpay 商品=${PRODUCT_ID}`);
  console.log(`[pay-server] callback_url=${CALLBACK}（生产改公网地址；本地开发回跳失败不影响支付，手动返回即可）`);
  if (!ALIPAY_PUB_RAW) console.warn('[pay-server] ⚠️ 未配 ALIPAY_PUBLIC_KEY=响应验签关闭（本地联调可；正式收费必须配置——开放平台加签页复制支付宝公钥）');
  else console.log('[pay-server] 响应验签已启用（支付宝公钥）');
}

// ---- http ----
const jsonHeaders = { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'access-control-allow-origin': '*' };   // CORS：游戏与支付服务跨端口/跨域部署（?payapi=），无此头=响应被拦→前端 fail-open 永放行

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, BASE_URL);

  if (url.pathname === '/access') {
    const buyer = url.searchParams.get('buyer') || '';
    console.log(`[access] provider=${PROVIDER} buyer=${buyer}`);
    try {
      const result = await provider(buyer);
      res.writeHead(200, jsonHeaders);
      res.end(JSON.stringify(result));
    } catch (err) {
      if (err && err.code === 'ALIPAY_SIGN') {   // 验签失败=疑似伪造响应：fail-closed（网络故障才 fail-open，两态必须区分）
        console.error('[access] 验签失败 → fail-closed locked', err.message);
        res.writeHead(200, jsonHeaders);
        res.end(JSON.stringify({ state: 'locked', purchase_url: '' }));
        return;
      }
      console.error('[access] provider error → fail-open', err.message || err);
      res.writeHead(200, jsonHeaders);
      res.end(JSON.stringify({ state: 'allow' }));
    }
    return;
  }

  if (url.pathname === '/product') {   // 部署自检：charge.query 商品可售状态（nowpay 模式）
    if (PROVIDER !== 'nowpay') {
      res.writeHead(400, jsonHeaders);
      res.end(JSON.stringify({ error: '仅 nowpay 模式支持（PAY_PROVIDER=nowpay）' }));
      return;
    }
    try {
      const r = await alipayCall('alipay.aipay.nowpaydirect.charge.query', { out_product_id: PRODUCT_ID });
      res.writeHead(200, jsonHeaders);
      res.end(JSON.stringify(r, null, 2));   // 看 capability_status：ENABLED=可售
    } catch (err) {
      res.writeHead(502, jsonHeaders);
      res.end(JSON.stringify({ error: String(err.message || err) }));
    }
    return;
  }

  if (url.pathname === '/mock-purchase-page') {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    res.end(`<!doctype html><meta charset="utf-8"><title>mock 购买页</title>
<body style="font-family:sans-serif;text-align:center;padding-top:15vh">
<h1>mock 购买页（无真实收款）</h1>
<p>buyer: ${url.searchParams.get('buyer') || '-'}</p>
<p>真实购买页由支付宝托管（purchase_url / 收银台）。</p>
<p>模拟支付完成请手动返回游戏标签页并刷新（真实通道由支付宝 callback_url 自动回跳）。</p>
</body>`);
    return;
  }

  res.writeHead(404, jsonHeaders);
  res.end(JSON.stringify({ error: 'not found' }));
});

server.listen(PORT, () => {
  console.log(`[pay-server] provider=${PROVIDER} allow_all=${ALLOW_ALL} → ${BASE_URL}`);
  console.log(`[pay-server] GET ${BASE_URL}/access?buyer=xxx${PROVIDER === 'nowpay' ? `  |  ${BASE_URL}/product（商品自检）` : ''}`);
});
