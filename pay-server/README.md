# pay-server — pov-ride-world 支付接入（预置，默认关闭）

为 PAYATHON Vibe Pay 赛道预置的买断收款服务端。**游戏当前是纯免费形态**：
前端主开关 `PAY_ENABLED=false` 时支付模块零行为，接入失败也不影响参赛提交。

## 三层开关（谁也不依赖谁）

1. `index.html` 内 `PAY_ENABLED = false` —— 源码级主开关。`false` = 无请求无 UI，
   与接入前逐字节同体验；**接入验证通过后改 `true` 重新发布**
   v652 起主开关只在本地/局域网主机名生效（localhost、127.x、`*.local`、10.x/172.16-31.x/192.168.x），
   itch/CrazyGames 等公网域名零注入（用户裁决「支付墙只是本地测试才加」）
2. URL `?pay=1` —— 任意主机强制启用，`?pay=0` —— 强制关闭，测试/演示用
3. **fail-open** —— `/access` 超时/出错/非 JSON 一律全放行不弹 UI；
   服务端 `.env` 设 `PAY_ALLOW_ALL=1` 可整体退回免费（mock 下参赛兜底）

## access 协议（前后端唯一契约）

```
GET /access?buyer=<uuid>
  → {"state":"allow"}                      已买断
  → {"state":"locked","purchase_url":"…"}  未买断
  任何异常 → 前端 fail-open 全放行
```

前端不感知支付通道；`nowpay`（即刻收，等白名单）与 `webpay`（网页支付，公开通道）
实现同一契约，可随时切换。

## 运行

```bash
cd pay-server
cp .env.example .env        # 首次
node server.mjs             # 默认 mock 模式，端口 8124
curl -s --noproxy '*' 'http://localhost:8124/access?buyer=test1'   # → locked
curl -s --noproxy '*' 'http://localhost:8124/access?buyer=paid1'   # → allow（buyer 含 paid）
```

注意：本机开发 curl 要 `--noproxy '*'`（Clash 会劫持 localhost）。

## 部署

公网需 HTTPS（支付宝 callback_url 回跳要求）。游戏端 `tools/serve-https.mjs`
那套是局域网方案，生产部署另选（小 VPS / 函数计算均可，本服务无状态、零依赖）。

## 密钥纪律

私钥只存本目录（`.env` 引路径），**绝不入库、绝不进 index.html**。
`server.mjs` 中 `nowpay`/`webpay` provider 为 TODO 桩，通道确定后填充。
