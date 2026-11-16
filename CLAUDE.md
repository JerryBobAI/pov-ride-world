# 静态服务启动纪律（2026-11-13 全局裁决：路线 1 收窄绑定）

真机/局域网测试需要起静态服务时，**一律用统一监管器**：

```bash
dtl pov-ride-world        # 启动；已在跑则重启并刷新 {lan} 绑定
dtl                       # 查看全机 dev 服务监听状态
dtl stop pov-ride-world   # 停止
```

- **禁止手敲** `python3 -m http.server … --bind 0.0.0.0`——全接口监听在公共 Wi-Fi 下同网段可访问（已发生多次，2026-11-13 裁决收紧）。
- `dtl` 注册于 `~/.config/dtl.json`：本项目端口 8123，`--bind {lan}` 启动时自动解析为当前局域网出口 IP（换网络重跑一次 `dtl pov-ride-world` 即恢复）。
- 双绑定（回环+局域网 IP）：本机 `http://localhost:8123` 与手机 `http://<当前局域网IP>:8123` 均可访问——**先 curl localhost:8123 确认服务在，再决定要不要起**，不要探测失败就自己起新的。
- 测试结束尽量 `dtl stop pov-ride-world` 还原现场，别留孤儿进程。

# 局域网 HTTPS 服务（2026-11-16 增：IP 无关域名，复刻 ghibli-ride 方案）

iOS 主屏 Web App 持久化/secure origin 需求走 HTTPS 入口（`tools/serve-https.mjs` + `tools/regen-cert.sh`，细节见 ITERATION_SPEC 10.57）：

- **iPhone 访问 `https://jerrybobs-m5.local:8443/`**（mDNS 域名，IP 变了照常用，零重配）；根 CA 复用 ghibli-ride（iPhone 已信任），新设备装证书开 `/ca.crt`。
- **换网络后只需确认服务在**：`curl -sk -o /dev/null -w '%{http_code}' https://127.0.0.1:8443/index.html`——域名解析自动跟随新 IP，无需任何重签；仅「IP 直访」场景才需重跑 `./tools/regen-cert.sh`（SAN 里 IP 过期）。
- 该服务 nohup 自管（dtl 只认 http.server/range_server/vite 三类，node 不在其册），日志 `/tmp/pov-ride-https.log`；**停止统一走 `dtl stop 8443`**。
- `certs/` 已 gitignore（含 CA 私钥，绝不入库）；服务自带防护（certs/密钥/点开头路径 403）。

# 提交消息体例（2026-11-15 裁决：git msg 只留索引，不留正文）

细节真源是 `ITERATION_SPEC.md`（对账以它为准），页面 ver 链是第二份；git 提交消息**不再复制全量细节**（历史上三重冗余导致单行千字 msg，`git log --oneline` 不可读）。体例：

```bash
git commit -m "feat: v451 曲池换真 MIDI + 演奏音量抬" -m "$(cat <<'EOF'
- 曲源：colorfigures/midi 真 MIDI 解析，top-note 主旋律，4 曲池
- 音量：pianoNote 峰值 0.17→0.32，声压过 BGM
- 触发：用户「音乐大声点，可以从 colorfigures 里面拿 midi」
- 验证：L0 2/2 + 主 probe 57/57 + CI24 14/14
- 坑实录×2 + 细目：ITERATION_SPEC 10.30（ver 链同册）
EOF
)"
```

- **首行**：`类型: vNNN 一句话摘要`（feat/refine/docs/merge 前缀沿用），`git log --oneline` 与指纹对账够用
- **body ≤10 行要点**：改动要点 / 用户触发反馈原话 / 验收探针结果一行 / 指向 SPEC 节号
- **全量细节只写 ITERATION_SPEC**：细目+坑实录+拍图记录，现有入册纪律不变；ver 链照常入册
- **禁止**单行超长 msg 复制 SPEC 正文；merge 等特殊提交 body 可超 10 行，但仍需分条结构
