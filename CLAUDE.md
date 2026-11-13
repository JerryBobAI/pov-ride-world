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
