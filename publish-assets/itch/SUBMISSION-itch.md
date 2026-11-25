# SUBMISSION-itch — itch.io 提交材料与表单填法底账

创建:2026-11-25 · v611 · 承会话「准备下跟 diedaily 类似先发布 itch.io」
流程权威:`~/Skills/ship-html-game/`(SKILL.md 流程 + platform-reqs.md「新建项目表单清单」)
先行策略:itch 无审核即时上线,当天拿稳定链接做真人试玩 → 再走 CrazyGames(见 `../crazygames/SUBMISSION-crazygames.md`)

## 0. 材料清单(已备齐)

| 材料 | 位置 | 状态 |
|---|---|---|
| 游戏 zip(v616 起 1.4MB = index.html + vendor/) | `release/pov-ride-crazygames-v616.zip`;归档副本本仓 `publish-assets/itch/game-v616.zip` | ✓ 根目录 index.html + vendor/ 目录(v611 起 module 主脚本 import 'three' 走 importmap `./vendor/three/...`,**zip 必须带 vendor/——曾只打 index.html 单文件,itch 上 vendor 404 主脚本不执行 boot 卡 88% 实锤**) |
| 封面 630×500 | 本仓 `publish-assets/itch/cover-630x500.png` | ✓ Crystal Wastes 帧+标题带合成 |
| 缩略图 315×250(自测可读性用) | 同目录 `cover-thumb-315x250.png` | ✓ RIDE 大字缩略下可读 |
| 商店截图 ×14 | 同目录 `screenshots/`(3200×1800 全帧 POV),**文件名已带上传序号前缀(01~14),全选拖入即按序展示**,前 4 张是门面:01-sky-whale / 02-coin-rain-sakura / 03-pet-ducky / 04-crystal-wastes → 05-bomb-trap / 06-piano-road-belltown / 07-rainbow-road / 08-thunderstorm-rain / 09-banana-peel / 10-aurora-moonlit / 11-mega-arch-sunset / 12-petal-vale / 13-ring-rain-sanctuary / 14-skybridge-aloft。分组:场景 4 + 玩法 7(宠物/钢琴路/彩虹路/金币雨/炸弹/香蕉皮/天空鲸)+ 天气 3 | ✓ 2026-11-25 精简:删 sakura-night-plain(与 coin-rain 同 biome)、crystal-snow(与 crystal-wastes 同族撞型);**门面三帧返修**(用户「没看到金币雨/没看到宠物/没有时速」实锤):crystal-wastes 重抓(s=2500 一发命中,修 0km/h+paused 双泄漏)、pet-ducky-cockpit→pet-ducky(旧帧无鸭=归档内容错;重抓 ?s=271&pet=1 锚 s=331 前 10m 定格,黄鸭迎面站)、coin-rain-sakura 重抓(旧帧无金币;`ci.rain.arm(camS+25)` 手动臂双触发+低速 10m/s 骑行 1.1s 后冻结=半空+落地雨币 7 枚) |
| metadata | 本文 §2(自包含全文;与 `../crazygames/SUBMISSION-crazygames.md` §2 同文,改文案两处同步) | ✓ |

- 封面/截图抓帧管线(2026-11-25 定型):playwright headless `--use-gl=angle`,viewport 1600×900 dsf2,URL 带 `?coins=0`(关全部路币+塔防=零收币 toast)+ `s=N` 选段;PARK 冻结探针(`d.state.paused=true` + `speed=34` + `d.chaseSet(0)` **POV 视角**——0.94 是起跳追尾镜,背影小人读不出骑车感,用户裁决 POV 仪表盘版);HIDE 隐藏 `#pausefx`(35% 暗罩)+`#biomeSub`(paused 字样)+`#chSplash`,冻结后等 2~3s 截图。**天气帧**:天气层在 tick 的 `!paused` 门内,须先解暂停低速跑 ~4s 让 setWeather 收敛 → `setS` 回落位 → 再冻结。API 位置:`window.ride` 根对象(setS/setWeather/setLight/biome/weather),`window.ride._dbg`(state/keys/padSync/chaseSet/teachAll)。封面另加 PIL 合成(脚本 `/tmp/prw_make_cover_pov.py`,未入库;POV 版裁窗 y[130,1720] 切顶部 HUD 与底部操作条,标题+tagline 全收顶部带)。坑:骑行态相机不可控(13988 行注释),POV 必须冻结定格;`?ev=N` 事件速达(1whale/2aurora/16rainbow/17piano),`?pet=1`/`?piano=1` 同理。
- **道具帧管线(2026-11-25 补)**:`?banana=1`/`?bomb=1` 道具帧**禁带 `coins=0`**——COINS_OFF 时 CI 道具 mesh 不创建(`if (!COINS_OFF) it.mesh=…`,10428 行),全部道具挂空壳出不了镜;带币参数则收币 toast 冻结后等 6s 自然清(setTimeout 不受暂停影响)。带 `?s=N` 的 URL 自动进游戏(待发门自动收),进入瞬间 `setS(锚-N)` 拉回防自动巡航消耗道具(已消耗格窗滑回不复活);锚值种子固定:banana 锚 697、bomb 锚 222、duck 锚 331(off +2.3)。PARK 免骑定格:进入→setS(锚-13~15)→直接 PARK,距锚 7~13m 出镜最佳(6m 内道具糊成特写,15m 外太小)。
- **金币雨帧管线(2026-11-25 补)**:金币雨=type 15 事件,雨币是独立 rainTick 系统(9791 行)——`ci.rain.arm(evS)` 探针手动臂(同 evS 只一次,重复臂传不同 evS),arm 后 3s 落币窗每 0.13s 掷一枚落点=生成时 camS+20~30m 天降 y7~9 重力落体贴停;低速(10m/s)骑行中双臂(隔 0.5s)+1.1s 后冻结=半空+落地雨币同框。**HIDE 必藏 `#coinSay`/`#toast`**:Ring missed 等计分浮字冻结后不消(JS 计时链在 tick 内=暂停冻结)。**biome 段速查**:Crystal Wastes=?s 2500(内置表 idx2,Sakura Night Plain=s 600 段);setS 后 `#biome` 名不重算(段链 tick 推进),跨段场景只能靠 ?s 起点选定。
- 重打 zip:`node tools/pack-crazygames.mjs`(VER 自动从指纹行提取;rm 旧 zip 再打,itch 侧重传同理)。

## 1. v611 SDK 桥在 itch 的行为(无需改包)

SDK init 后按 environment 分流:itch.io 域非 crazygames 域 → `disabled` → `__CG.on=false` 全调用恒丢,async 注入加载失败也无副作用。itch 上行为与 v610 纯净版一致,zip 直接复用 CrazyGames 包。

## 2. 商店页 metadata(英文,与 CrazyGames 复用)

- **Title**: OTHERWORLD RIDE
- **URL slug**: `otherworld-ride`
- **Short description**: A chill endless motorcycle ride through 40+ surreal floating worlds — steer, jump, collect, unlock pets.   <!-- itch 限 120 字符:原 141 超限(2026-11-25 表单校验实锤),压缩到 104 保 40+/pets 核心卖点 -->
- **Description**: OTHERWORLD RIDE is a chill endless motorcycle ride through 40+ surreal floating worlds — clock-tower towns, coral shallows, sea-of-clouds sunrises and a world that spirals upward forever. Grab the handles and steer — the road unrolls forever, you decide how to ride it. Collect coins and note coins on piano roads, dodge bombs and banana peels, thread ring chains, ride rainbow roads, unlock pets that ride with you (and unlock combo skills in pairs), spin the roulette for wild runs. Share your ride in one key — screenshot, record with sound, or post to X with the shot attached. No fail pressure — falling just bounces you back. One life plus ordered tracks if you want the hardcore challenge mode.   <!-- 2026-11-25 用户裁决:文档自包含直接写全文,不写引用;与 SUBMISSION-crazygames.md §2 同文,改文案两处同步 -->
- **Genre**: Racing(核心玩法驾驶;备选 Action)
- **Tags**: endless / relaxing / surreal / motorcycle / 3d(5 个,可加 arcade)
- **AI disclosure**: Yes(LLM 产出代码,诚信声明)

## 3. 新建项目表单逐区填法(照 platform-reqs DieDaily 沉淀适配)

| 表单区 | 填法 |
|---|---|
| Kind of project | **HTML**(默认可能停在 Downloadable,必改) |
| Cover image | 传 `cover-630x500.png` |
| Uploads | 传 zip;勾 **This file will be played in the browser**;不勾 Hide |
| Embed options | **Mobile Friendly 必勾**;Viewport **1280×720**;Fullscreen button 勾;**Auto start 不勾**(首击=启动+音频手势解锁) |
| Description | §2 short + long |
| Genre / Tags | §2 |
| AI disclosure | Yes |
| App store links / Custom noun | 留空 |
| Community | Disable |
| Visibility & access | **保持 Draft** → 草稿链接过真机清单 → 再切 Published。**「Disable new downloads & purchases」必不勾**(语义=禁用下载/购买暂停销售,非「无购买」声明;browser play 有被连禁风险,免费游戏零收益——2026-11-25 用户填表实锤误勾)。「Unlisted in search & browse」不勾=要被搜到 |

- 定价区:免费分发(No payments)起步,donation 后议。

## 4. Draft 后真机清单(切 Published 前)

1. 桌面 Chrome 草稿页完整加载到可玩、无 CORS/403(itch 子目录托管=相对路径已满足;v616 起包内含 vendor/ 目录,module import 全走包内相对路径,无包外资源)
2. 手机(同 WiFi 或蜂窝)草稿页进游戏:横屏触控转向/调速、全屏按钮可用
3. 音频有首击手势后正常出声(Auto start 未勾即为此设)
4. iPhone 主屏外场景:itch iframe 内 PWA 持久化不指望,localStorage 可丢——进度语义「游客态可接受」再上线
5. 加载时长:1.4MB zip(v616)秒级,远低于 20s 红线

## 5. 流程位置与挂账

- 2026-11-25 材料备齐(本文档),**待用户 itch 网页操作**:新建项目 → 按本文 §3 逐区填 → 传 zip/封面 → Draft → 真机过 §4 → Published
- Published 后:稳定链接记回本文,并作为 CrazyGames 提交的真人试玩链接(技能流程步骤 7)
- 封面若用户不满意:Cystal Wastes 帧可换(候选帧 `/tmp/prw-cover/` 还有 9 个 biome,归档 screenshots 里有 3 张备选主视觉)
