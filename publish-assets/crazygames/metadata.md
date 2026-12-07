# OTHERWORLD RIDE — 商店页 metadata(itch / CrazyGames 复用,2026-12-01 · pov-ride-world v710)

源仓:`~/Workspace/Creation/pov-ride-world`(权威底账 = 其 `SUBMISSION-crazygames.md`,本档为发布素材中心归档副本)

## Title / URL

- Title: `OTHERWORLD RIDE`
- URL slug: `otherworld-ride`
- 中文名: 异界骑行

## Short description / tagline(CrazyGames one-liner)

> A chill endless motorcycle ride through 40+ surreal floating worlds — steer, jump, collect, unlock pets.   <!-- itch 120 字符限实锤后统一压缩版(104) -->

## Description(CrazyGames 详细描述)

> OTHERWORLD RIDE is a chill endless motorcycle ride through 40+ surreal floating worlds — clock-tower towns, coral shallows, sea-of-clouds sunrises and a world that spirals upward forever.
>
> - Grab the handles and steer — the road unrolls forever, you decide how to ride it
> - Collect coins and note coins on piano roads, ride rainbow roads, thread ring chains
> - Dodge bombs, banana peels and bee swarms — or jump them
> - Unlock pets that ride with you; pairs unlock combo skills
> - Spin the roulette for wild runs; hardcore one-life challenge if you want it
> - Share your ride in one key — screenshot, record with sound, or post to X with the shot attached
>
> No fail pressure — falling just bounces you back.

## Controls

- **Mobile**: drag left 2/3 of the screen to steer · slide right 1/3 up/down to change speed · tap the jump button to jump · tap both hands mid-air to pop balloons
- **Desktop**: arrow keys / WASD to steer and change speed · Space to jump · F mid-air to pop balloons · mouse wheel also works · X share to X with screenshot / P screenshot / K record with sound

## 提交包

- `pov-ride-crazygames-v710.zip`(index.html + vendor/ + assets/,9.8MB/277 文件;v710=+CG SDK data module 云存档 PRW_STORE 双写 shim+cgSync 对账,表单 Progress Save 申报口径改「Yes, using the Data Module」;v709=loadingStart/Stop 挂载,CG 才能测初始下载——否则 Portal 回退总大小 22.6MB 弹移动端 20MB 警告;VER 更新后随 `tools/pack-crazygames.mjs` 重出重拷)
- 技术指标:初始下载 ~4.4MB(zip 口径=仅 index.html+vendor,伺服 gzip 后更小;assets 音频/模型按需加载) << 50MB 限 / 无包外资源(module import 全走包内 vendor/ 相对路径) / PEGI12
- v708(2026-12-01):久石让三首真 MIDI 已于 v654 换公版曲池(献给爱丽丝 WoO 59 / 莫扎特 K.331 / 巴赫 BWV Anh.114),残留 i18n 死键删净——**版权风险清零**,CG 提交无音乐版权隐患

## Covers(图+视频均已归档,2026-12-01 齐)

- 图三件套(2026-12-01 二轮重出,双宠完整版):`cover-1920x1080.png` / `cover-800x1200.png` / `cover-800x800.png`(make_covers.py 管线,规格同 die-daily)。用户反馈「左右宠物要完整」后实测原图坐标重排裁窗:横版 16:9 窗天然含双宠;竖/方共用 1576 方窗(横向跨双宠 x 835-2330,顶带 y=104 + pill 底缘补天空),竖版顶部 400px=顶带镜像+强模糊天空延展
- 视频两支 v3.0b 定版(2026-12-01,playwright recordVideo+ffmpeg 混 bgm crf17 veryslow):`preview-landscape.mp4`(2560×1440 18s 原生实录)+ `preview-portrait.mp4`(800×1200 居中裁 2:3 窗填满零白边);录制脚本 `/tmp/prw-record-preview.mjs`(英文 UI);内容=猩红庭园(S35)pig 粉猪全程跟飞+**全程表底 122km/h 全速**(用户裁决「起码 150-200」,游戏物理表底 122 不造假)+轻蛇形 S 弯+穿拱门+金币环链+**出界强坠转场**(窗内 ~12s 处猩红庭园→Block Hamlet,实演「40+ 世界永续骑行」核心卖点,落点=新世界中央继续全速骑收尾),与封面三件套同场景对应;坑:①**recordVideo 不设 size 默认=viewport 缩到 fit 800x720**——五轮假 1080p(800x450 上采样)=「还是很模糊」真根因,正解=size 显式设 viewport 同值原生实录;②60km/h 跳落地反弹=摔车阈值(v2.7@95/v2.8@61 实锤),全速版不跳跃只蛇形;③竖版 scale+pad 白底白边占 62%,必须裁窗填满;④速度三参数耦合:速度上限由摔车物理决定/速度带由 ArrowUp 补油维持(松输入自衰减 95→54 实测)/剪窗由速度剖面决定(抽帧读速度计再定 -ss)
- Portal 上传走 Covers 引导(有 A/B Testing Your Covers 工具)
