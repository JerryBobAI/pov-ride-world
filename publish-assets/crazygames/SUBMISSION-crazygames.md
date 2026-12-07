# SUBMISSION-crazygames — CrazyGames 提交材料与流程底账

创建:2026-11-25 · v611 · 承会话「payment 设置完成,可以发布了吗」 · 复审:2026-11-29 · v684 发布准备审计 · 复审:2026-12-01 · v708 版权清零+探针全绿 · 复审:2026-12-01 · v709 loadingStart/Stop 挂载+封面双宠重出+预览视频 · 复审:2026-12-01 · v710 data module 云存档+预览视频 v3.0b 定版(表底 122 全速+出界转场演出)
权威文档:docs.crazygames.com(requirements/intro + sdk/intro 已抓取核读)

## 0. 对本作的适配判定(2026-11-25 实测核对)

| 要求 | 本作现状 | 判定 |
|---|---|---|
| 初始下载 ≤50MB | zip 9.8MB / 277 文件(v710;解压 ~22.6MB=index.html + vendor/three + assets;v710=+data module 云存档);**Portal 实测口径**:loadingStart/Stop 未挂时 CG 测不了 initial download→回退总文件大小 22.6MB→弹「≥20MB 不上移动端首页」警告——v709 挂载后 CG 改测初始下载(=index.html+vendor,zip 口径 4.4MB,伺服 gzip 后更小;assets 音频/模型全按需加载不进初始下载) | ✓ 富余(v709) |
| 总文件 ≤250MB / 文件数 ≤1500 | 277 文件 | ✓ |
| 无外部登录 | 无 | ✓ |
| 无外部广告 | 无 | ✓ |
| PEGI12 | 无血腥/暴力/赌博 | ✓ |
| 英文 UI | i18n 五批收官+弹琴模式 en 残留专项审计=0(2026-11-29;唯一「简体中文」=语言段按钮语言本名,惯例白名单) | ✓ |
| 默认语言跟随浏览器 | `pov.lang` 未设时 `navigator.language` 检测 | ✓ 国际玩家打开即英文 |
| SDK & GameplayStart | v611 桥:head async 注入+init+arm 咽喉 gameplayStart;v709 补 loadingStart/Stop(初始下载可测化) | ✓(Basic 可选,提前满足) |
| viewport-fit=cover | v503 已有;iOS 全屏铺装 | ✓ |
| user-select: none | body 级 | ✓ |
| 相对路径 | importmap/vendor/assets 全包内相对路径;外链仅 CG SDK(async,disabled 零副作用)与 X 分享 intent(用户主动点击) | ✓ |
| Basic 禁内购 | PAYW 失败开放设计:CG 域 /access 404→catch→unlocked=true=购买门永不弹、全 48 景免费玩;付费墙仅同源服务部署生效(2026-11-29 用户确认口径) | ✓ |
| Game covers(图+视频) | 图三件套 2026-12-01 二轮重出(双宠完整版:竖/方 1576 方窗跨双宠+竖版天空延展,make_covers.py)+视频两支 v3.0b 定版(`preview-landscape.mp4` 2560×1440 18s 原生实录 / `preview-portrait.mp4` 800×1200 全屏无白边,playwright+ffmpeg 混 bgm crf17 veryslow;猩红庭园 pig 跟飞**全程表底 122km/h 全速**(用户裁决「起码 150-200」;游戏物理表底 122,不造假)+轻蛇形+穿拱门+金币环链+窗内出界强坠转场→Block Hamlet 新世界继续全速骑,实演「40+ 世界永续骑行」卖点,与封面同场景对应) | ✓ 材料全齐,待 Portal 上传 |
| 音乐版权 | v654 起曲池全公版(献给爱丽丝 WoO 59 / 莫扎特 K.331 / 巴赫 BWV Anh.114);v708 删净久石让三首 i18n 死键(用户裁决「久石让的有问题那就也下掉」2026-12-01) | ✓ 风险清零 |

## 1. v611 SDK 桥设计(全静默降级,不挡游戏)

- **注入**:head `<script async src="https://sdk.crazygames.com/crazygames-sdk-v3.js">`——async 加载,失败(国内/无网/被墙)零副作用
- **init 分流**:`environment === 'disabled'`(自有域名/真机自托管)→ `__CG.on=false`,所有 SDK 调用恒丢弃;`local`(localhost/CrazyGames 预览)与 `crazygames` 域放行
- **队列桥 `__CG.call`**:SDK 未 init 决议前入队,决议后排空;disabled 判定后 `_q=null` 恒丢
- **事件**:挂 `gameplayStart`(挂 `challenge.arm` 待发门点按咽喉——挑战/自由骑/螺旋/轮盘全模式同源)+`loadingStart/Stop`(v709 2026-12-01:start=head 桥 init 后即调,stop=主模块尾部门页可交互点,disabled 环境零调用,_q 队列按入队序 flush=start→stop 时序恒正)
- **为什么 arm 全模式同源**:arm 是「待发门点按→正式开骑」唯一咽喉(v408 起待发门语义),四模式+Shift+R 重开都走这里

## 2. 提交材料(表单字段草稿,英文)

- **Title**: OTHERWORLD RIDE
- **Short description**: A chill endless motorcycle ride through 40+ surreal floating worlds — steer, jump, collect, unlock pets.   <!-- itch 限 120 实锤后压缩到 104,两平台统一 -->
- **Category**: Driving
- **Controls(表单「controls description」)**:
  - Mobile: drag left 2/3 of the screen to steer · slide right 1/3 up/down to change speed · tap the jump button to jump · tap both hands mid-air to pop balloons
  - Desktop: arrow keys / WASD to steer and change speed · Space to jump · F mid-air to pop balloons · mouse wheel also works · X share to X with screenshot / P screenshot / K record with sound
- **Description(长描述)**: OTHERWORLD RIDE is a chill endless motorcycle ride through 40+ surreal floating worlds — clock-tower towns, coral shallows, sea-of-clouds sunrises and a world that spirals upward forever. Grab the handles and steer — the road unrolls forever, you decide how to ride it. Collect coins and note coins on piano roads, dodge bombs and banana peels, thread ring chains, ride rainbow roads, unlock pets that ride with you (and unlock combo skills in pairs), spin the roulette for wild runs. Share your ride in one key — screenshot, record with sound, or post to X with the shot attached. No fail pressure — falling just bounces you back. One life plus ordered tracks if you want the hardcore challenge mode.

## 3. 提交流程底账(Developer Portal)

1. **Submit a game** → 新建游戏,填 §2 元数据
2. **上传游戏文件**:**Portal 上传区不收 zip**(2026-11-25 die-daily 实测)——把包内容全选拖入(`index.html` 必须在根;v684 起 = 拖 `index.html` + `vendor/` + `assets/` 整个目录(v684 审计实锤:打包脚本漏 assets 全程无声,已修))。**版本更新后必须删旧文件再传新 VER 全套**(2026-12-01 实锤:Portal 传过 v708 后改 v709,不清旧文件则大小/SDK 检测仍按旧包算)。本地包照旧 `tools/pack-crazygames.mjs` 产出 `release/pov-ride-crazygames-v<VER>.zip`(存档+itch 复用,上传时解压)
3. **Preview tool**(`crazygames.com/preview`):QA 环境里先预览,SDK local 环境自动模拟(localhost 同效),核查游戏在 CrazyGames 框架内表现
4. **Covers**:Portal 提交引导内制作/上传(图+视频;Portal 有 A/B Testing Your Covers 工具)
5. **提交 → QA 审核**(技术与质量要求)→ **Basic Launch**(≥7 天且 ≥500 plays;三项指标:平均游玩时长/进入玩法转化/留存 vs 全站基准)→ 达标邀请 **Full Launch**(届时补广告位等 Full Implementation;loadingStart/Stop 已于 v709 提前挂载)

## 4. 挂账

- **打包脚本漏 assets/audio(2026-11-29 修复)**:v444 音频外置化(2026-11-15)后 `tools/pack-crazygames.mjs` 一直只打 index.html+vendor/——上线全程无声;加载端 v444 注释自己写着「console.warn=漏传目录 404 静音不再无痕」,但打包侧没跟上。已补 `assets` 入 zip(1.6MB→6.9MB,277 文件),归总档 zip 同步替换;**itch 侧同理必须带 assets/**(同 zip 复用)
- ~~Covers 视频待录~~ **已完成(2026-12-01,v3.0b 定版,十轮)**:视频两支归档(`preview-landscape.mp4` 2560×1440 18s / `preview-portrait.mp4` 800×1200 全屏,录制脚本 `/tmp/prw-record-preview.mjs`);图三件套同日二轮重出(用户反馈「左右的宠物都要完整」→ 竖/方改 1576 方窗跨双宠+竖版顶部天空延展;坑:FREE RIDE pill 实测底缘 y≈140 且压拱顶上方,顶带加深会切拱顶,改逐列补天空)
  - **视频四轮攻坚实录(用户反馈「要跟截图对应且清晰」)**:①模糊根因=playwright `recordVideo` 不设 size 时按 viewport CSS 尺寸(1280×720)录,ffmpeg 放大 1080p=拉伸 1.5x 必糊;**`size` 参数语义=画布尺寸而非内容缩放**(设 2560×1440+viewport 1280×720 → 画面缩在左上 1/4),正解=viewport 直接 1920×1080+dsf 1+size 不设(满幅 1:1 直出)。②场景对应=拨 S35 猩红庭园+`_dbg.ci.pet` 锚点枚举+setS 对齐 pig 锚(s=35417)自然上车。③双宠编排三轮实测不可行:S35 中线 speed bump(≈s35650)弹速两次把全速/中速骑手弹过世界边界(s36000)强坠转场;duck 锚(s=35748)后到边界仅 267m<22s 表演里程——**定版 pig 单宠全程跟飞**(双宠仅封面呈现,26km/h chill 慢速+双跳双扎)。⑤v2.5 低速+裁窗修(用户再反馈):糊的次要因=高速起步段(DOF+运动模糊+压缩糊)→起步即压速全程 26km/h;白屏=竖版 scale+pad 白底(白边占 62%)→**居中裁 2:3 窗填满**(pig/拱门/路中央全保留)。⑥**v2.6 真根因(用户三连「还是很模糊」)**:playwright `recordVideo` 不设 size 默认=viewport **缩到 fit 800x720**(非文档直觉的「按 viewport 录」)——v2.1-v2.5 五轮全程实录 800x450,ffmpeg scale 1920x1080=上采样假 1080p,抽帧看到的清晰帧是放大假象;修=size 显式 `{width:2560,height:1440}`(=viewport,画布满幅 1:1 原生 1440p,24MB)+竖版从 2560 裁 960x1440 下采样 800x1200(超采样)。⑦**v2.7-v2.9b 速度带摸索(用户「现在质量好了,但是速度太慢了」)**:全速直骑 95km/h 跳跃落地反弹+转向叠加=ragdoll 摔车(v2.7@95/v2.8@61 两版实锤)——**摔车物理阈值 ≈60km/h,26-42km/h 是安全带**;v2.9b 压速 50km/h+直道跳跃+落地静默期定版;速度自衰减实锤(松输入 95→54),巡航须 ArrowUp 补油。⑧**v3.0-v3.0b 全速+转场演出定版(用户「起码速度150-200」)**:游戏物理表底 122km/h,预览视频必须真实游戏行为不能改参数造假——方案=全程全速 122 不压速+轻蛇形 S 弯+主动冲出世界边界(s36000;S35 中线 speed bump ≈s35650 弹速助推)触发强坠转场→落点=S36 Block Hamlet 新世界中央继续全速骑收尾;**「40+ 世界永续骑行」核心卖点实演**;全速段不跳跃(⑦摔车阈值);抽帧读速度计画剖面定剪窗(FR≈raw-4.5s,窗 -ss 13 -t 18);坑:成片时长反常=表演段缩短后 raw 尾不够 18s 窗,新世界段延长 9000ms 修;缩略条小图色调误判「没转场」,转场判定必须抽大帧目检
- **v710 云存档(2026-12-01)**:CG SDK data module 接入(head 桥后 PRW_STORE shim:读=SDK 优先 null/异常回退 localStorage,写=localStorage 保底先落+SDK 云同步,del=双删;init 完成时 cgSync 三段对账:旧档上云迁移→固定 BASE 17 key 逐 key 云端权威 recon→云端可枚举(d.length/d.key 探测式)才全量回填;云端≠本地→回填+reload,sessionStorage `pov.cgSync` 防循环);63 处调用点全局替换;reset 走 PRW_STORE.del 双删防云端复活。**双写设计兜住 dataModuleDisabled**(Portal 忘选 Data Module toggle 时本地腿已落数据不丢;**提交表单 Progress Save 必须改选「Yes, using the Data Module from the CrazyGames SDK」**)。fake SDK 探针 84/84 全 PASS(`/tmp` 会话产物,断言迁移腿须复刻回归玩家场景:桥决议时主模块尚未写 pov.world)。已知限制:.local/localhost 均 disabled 环境,真 data 腿只能 CG Preview 实测
- **v708 验收记录(2026-12-01)**:久石让 i18n 死键删除后重打包重验收,主探针 77/77 全 PASS。坑:探针 `ride._dbg.rec` 口已随 _dbg 重构移除(挂显式 SKIP);游戏 v588 起 i18n 跟随 `navigator.language`,headless 默认 en-US 会令中文 toast 断言 FAIL——Playwright `new_page(locale="zh-CN")` 修复
- ~~loadingStart/Stop 未挂~~ **已挂(v709 2026-12-01)**:Portal 上传实测「Your game is large…≥20MB 不上移动端首页」+「SDK not currently detected, total file size is used(22.6MB)」——当时归因 loadingStart/Stop 从未挂载;v709 挂载后上传**仍提示 not detected,该归因证伪**(2026-12-01 实锤);主探针 77/77 全 PASS,zip 重出 `pov-ride-crazygames-v709.zip`(9.6MB/277 文件)
- **「SDK not currently detected」机制实锤(2026-12-01,v710 上传后仍提示→拉官方 SDK 源码逐行分析)**:SDK v3 `init()` 判定 environment 走**运行时握手**——hostname 在 localhost 白名单(`localhost/127.0.0.1/preview.construct.net` 或 `?useLocalSdk=true`)直接本地模拟;否则向 `window+parent×3` 广播 `{type:"checkCrazyGamesGF"}`,等平台回复 `crazyGamesGFConfirmation`(同时锁定 GF_WINDOW=上报目标),**7 秒超时**;握手成功→environment=crazygames→`loadingStart/Stop/sdkGameLoadStats` postMessage 到 GF_WINDOW 平台才收到。**Portal 提示语义=「这个 build 还没被 CG 环境运行过,没测到 SDK,先按总文件大小兜底计」**(「currently」+「This build has not been sent to QA」同义佐证)——每次上传新文件都是没跑过的新 build,提示恒在,**不是代码问题**;代码侧链路全核实:index.html:53 script 注入 / :75 init→on / :82 loadingStart / :7220 loadingStop。**行动:警告不拦截提交,QA 跑时实测初始下载(~4.4MB zip 口径)自动替换 22.6MB;想提前亲验=Preview tool 跑一把再回 build 页刷新**。v709 时代「挂载后 CG 改测初始下载」的推断同此机制修正:挂载只是让「运行后可测」成为可能,测量本身仍发生在 CG 运行时
- 手机访问 `https://jerrybobs-m5.local:8443` 为 disabled 环境:SDK 恒静默,行为与 v610 完全一致,不影响既有真机测试
- **localhost 实测观察(v611)**:headless 实测 `sdkLoaded:True, on:False`——SDK 判 localhost 为 `disabled` 而非文档所称 `local`(判定疑依赖 referrer/parent iframe)。不影响提交:`disabled`=零调用=安全行为;真环境判定自查走 **Preview tool**,进去一眼可见环境态
- **归档位置**:zip+商店页 metadata 副本落**本仓** `publish-assets/crazygames/`(2026-11-25 用户裁决自 die-daily 仓 `2823224` 迁回,素材跟项目走;项目名不嵌套,平台名一层够);VER 更新后随 `tools/pack-crazygames.mjs` 重出重拷
- **上传形式坑(2026-11-25 用户上午实测)**:CrazyGames Portal 传 zip 被拒,传解压目录下所有文件可以——已回写技能 `~/Skills/ship-html-game/platform-reqs.md` CrazyGames 节;itch 侧无此问题(itch 只支持 zip)
