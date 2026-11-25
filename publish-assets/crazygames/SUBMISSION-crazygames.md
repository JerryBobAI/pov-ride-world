# SUBMISSION-crazygames — CrazyGames 提交材料与流程底账

创建:2026-11-25 · v611 · 承会话「payment 设置完成,可以发布了吗」
权威文档:docs.crazygames.com(requirements/intro + sdk/intro 已抓取核读)

## 0. 对本作的适配判定(2026-11-25 实测核对)

| 要求 | 本作现状 | 判定 |
|---|---|---|
| 初始下载 ≤50MB | index.html + vendor/ ≈1.4MB zip(v615;v611 起有 vendor/) | ✓ 富余 |
| 总文件 ≤250MB / 文件数 ≤1500 | 1 文件 | ✓ |
| 无外部登录 | 无 | ✓ |
| 无外部广告 | 无 | ✓ |
| PEGI12 | 无血腥/暴力/赌博 | ✓ |
| 英文 UI | i18n v588~v596 五批收官,en 残留=0(审计探针 clean) | ✓ |
| 默认语言跟随浏览器 | `pov.lang` 未设时 `navigator.language` 检测 | ✓ 国际玩家打开即英文 |
| SDK & GameplayStart | v611 桥:head async 注入+init+arm 咽喉 gameplayStart | ✓(Basic 可选,提前满足) |
| Game covers(图+视频) | 未制作 | 待 Portal 提交时补 |

## 1. v611 SDK 桥设计(全静默降级,不挡游戏)

- **注入**:head `<script async src="https://sdk.crazygames.com/crazygames-sdk-v3.js">`——async 加载,失败(国内/无网/被墙)零副作用
- **init 分流**:`environment === 'disabled'`(自有域名/真机自托管)→ `__CG.on=false`,所有 SDK 调用恒丢弃;`local`(localhost/CrazyGames 预览)与 `crazygames` 域放行
- **队列桥 `__CG.call`**:SDK 未 init 决议前入队,决议后排空;disabled 判定后 `_q=null` 恒丢
- **事件**:只挂 `gameplayStart`(挂 `challenge.arm` 待发门点按咽喉——挑战/自由骑/螺旋/轮盘全模式同源);`loadingStart/Stop` 未挂(Basic 不强制,QA 工具反馈后再补)
- **为什么 arm 全模式同源**:arm 是「待发门点按→正式开骑」唯一咽喉(v408 起待发门语义),四模式+Shift+R 重开都走这里

## 2. 提交材料(表单字段草稿,英文)

- **Title**: OTHERWORLD RIDE
- **Short description**: A chill endless motorcycle ride through 40+ surreal floating worlds — steer, jump, collect, unlock pets.   <!-- itch 限 120 实锤后压缩到 104,两平台统一 -->
- **Category**: Driving
- **Controls(表单「controls description」)**:
  - Mobile: drag left 2/3 of the screen to steer · slide right 1/3 up/down to change speed
  - Desktop: arrow keys / WASD to steer and change speed · mouse wheel also works · X share to X with screenshot / P screenshot / K record with sound
- **Description(长描述)**: OTHERWORLD RIDE is a chill endless motorcycle ride through 40+ surreal floating worlds — clock-tower towns, coral shallows, sea-of-clouds sunrises and a world that spirals upward forever. Grab the handles and steer — the road unrolls forever, you decide how to ride it. Collect coins and note coins on piano roads, dodge bombs and banana peels, thread ring chains, ride rainbow roads, unlock pets that ride with you (and unlock combo skills in pairs), spin the roulette for wild runs. Share your ride in one key — screenshot, record with sound, or post to X with the shot attached. No fail pressure — falling just bounces you back. One life plus ordered tracks if you want the hardcore challenge mode.

## 3. 提交流程底账(Developer Portal)

1. **Submit a game** → 新建游戏,填 §2 元数据
2. **上传游戏文件**:**Portal 上传区不收 zip**(2026-11-25 die-daily 实测)——把包内容全选拖入(`index.html` 必须在根;v615 起 = 拖 `index.html` + `vendor/` 整个文件夹)。本地包照旧 `tools/pack-crazygames.mjs` 产出 `release/pov-ride-crazygames-v<VER>.zip`(存档+itch 复用,上传时解压)
3. **Preview tool**(`crazygames.com/preview`):QA 环境里先预览,SDK local 环境自动模拟(localhost 同效),核查游戏在 CrazyGames 框架内表现
4. **Covers**:Portal 提交引导内制作/上传(图+视频;Portal 有 A/B Testing Your Covers 工具)
5. **提交 → QA 审核**(技术与质量要求)→ **Basic Launch**(≥7 天且 ≥500 plays;三项指标:平均游玩时长/进入玩法转化/留存 vs 全站基准)→ 达标邀请 **Full Launch**(届时补齐 loadingStart/Stop、广告位等 Full Implementation)

## 4. 挂账

- Covers 未制作:规格实锤(同 die-daily 三件套)**1920×1080 / 800×1200 / 800×800**,可复用 `die-daily/publish-assets/make_covers.py` 管线出图(工具在 die-daily 仓);素材归档在本仓 `publish-assets/crazygames/`
- loadingStart/Stop 未挂:Basic 无强制,Full Launch 前补
- 手机访问 `https://jerrybobs-m5.local:8443` 为 disabled 环境:SDK 恒静默,行为与 v610 完全一致,不影响既有真机测试
- **localhost 实测观察(v611)**:headless 实测 `sdkLoaded:True, on:False`——SDK 判 localhost 为 `disabled` 而非文档所称 `local`(判定疑依赖 referrer/parent iframe)。不影响提交:`disabled`=零调用=安全行为;真环境判定自查走 **Preview tool**,进去一眼可见环境态
- **归档位置**:zip+商店页 metadata 副本落**本仓** `publish-assets/crazygames/`(2026-11-25 用户裁决自 die-daily 仓 `2823224` 迁回,素材跟项目走;项目名不嵌套,平台名一层够);VER 更新后随 `tools/pack-crazygames.mjs` 重出重拷
- **上传形式坑(2026-11-25 用户上午实测)**:CrazyGames Portal 传 zip 被拒,传解压目录下所有文件可以——已回写技能 `~/Skills/ship-html-game/platform-reqs.md` CrazyGames 节;itch 侧无此问题(itch 只支持 zip)
