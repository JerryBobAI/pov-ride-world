# OTHERWORLD RIDE（pov-ride-world）

第一人称 POV 穿行 40+ 手工调校的浮空异世界：金币串连击、宠物组合技、每日挑战与一命模式。无失败压力——掉下去弹回来，永远骑不到头。

在线玩：[onemac.fun/game/otherworld-ride/](https://onemac.fun/game/otherworld-ride/) ｜ 档案页：[onemac.fun/works/otherworld-ride/](https://onemac.fun/works/otherworld-ride/)

![异界骑行首页，月光下的倒悬之城与公路](docs/screenshots/home.jpg)

<details>
<summary>自由骑行，沿着金币穿过巨环</summary>

![自由骑行，沿着金币穿过巨环](docs/screenshots/play.jpg)

</details>

## 本地运行

零构建单页，任何静态服务器伺服根目录即可：

```bash
npx serve .
```

## 结构

```
index.html            游戏主体（单文件）
manifest.webmanifest  PWA 清单
assets/               GLB 模型 / BGM / 音效（大资产，走 R2）
vendor/               three.js 等本地依赖
desktop-shell/        桌面壳
pay-server/           支付侧服务（未上线）
docs/ · DESIGN-*.md   设计文档与迭代记录
publish-assets/       发布物料（视频/截图二进制已 gitignore，历史已剥离）
```

## 部署（onemac.fun）

- one-mac 的 `public/otherworld-ride/` 只取站点四件套（index/manifest/assets/vendor），由其 `scripts/sync-sites.sh otherworld-ride` 同步
- `assets/` 大资产走 R2 桶 `onemac-audio/otherworld-ride/assets/`，更新后 `npx wrangler r2 object put ... --remote`
- 注意目录名不同：本仓库叫 `pov-ride-world`，one-mac 落点叫 `otherworld-ride`

GitHub 仓库用途：源码备份（JerryBobAI/pov-ride-world，private；历史经 filter-repo 剥离发布二进制）。
