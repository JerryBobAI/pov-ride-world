# SPEC-i18n — 双语化(中/英)全量改造

日期:2026-11-24 · 用户需求:「游戏需要做英文版」
状态:已拍板三项决策 → 双语可切换 / 全量覆盖 / 游戏化本地化

## 0. 侦查底账(2026-11-24 实测)

| 项 | 数值 | 说明 |
|---|---|---|
| index.html 总行数 | 14653 | 单文件架构,无 SW 无外链 JS |
| HTML 静态中文文本节点 | 252 处 | 模式门/结算屏/设置面板六页签/限时门/横屏遮罩/录屏预览等 |
| title/aria 属性中文 | 2 处 | `<title>` + gearBtn title |
| JS 含中文字符串行 | 1209 行 | 含尾注释;真实动态写点估计 300~500 条 |
| 数据表文案字段 | 100 处 | label/tip/name/desc(RUN_TABLE、PET_SYNERGY、BIOMES、CH_DIFFS 等) |
| 字体栈 | `"SF Pro SC","PingFang SC",sans-serif` | 拉丁字符渲染无碍,无需换栈 |
| localStorage 前缀 | `pov.*` | 语言档 → `pov.lang` |
| 语音合成 | 无 | 纯文本 UI,不涉及音频重制 |

## 1. 已拍板决策

1. **双语可切换**:字典 + 设置面板语言档,默认跟随浏览器语言,手动切换持久化。
2. **全量玩家可见文案**:UI + toast/tips + 挑战 + 图鉴/组合技 + 轮盘 + 教学 + 录屏提示,不留中文残留(en 态)。
3. **游戏化本地化**:英文按游戏惯例重写(短句、大写强调),不逐字直译。

## 2. 架构设计

### 2.1 「原文即 key」字典(核心决策)

```js
const LANG = (() => {  // 'zh' | 'en'
  try { const v = localStorage.getItem('pov.lang'); if (v === 'en' || v === 'zh') return v; } catch (e) {}
  return (navigator.language || '').toLowerCase().startsWith('zh') ? 'zh' : 'en';
})();
const EN = { '选 择 模 式': 'CHOOSE MODE', '已切换': 'Switched to', /* …600+ 词条… */ };
const t = zh => LANG === 'en' ? (EN[zh] || zh) : zh;          // miss 回落原文=渐进覆盖不崩
const tp = (tpl, vars) => t(tpl).replace(/\{(\w+)\}/g, (_, k) => vars[k]);  // 参数化:'已录制 {n}s'
```

**取舍**:key 化(zh/en 双字典+语义 key)更正规,但 600 条 key 起名+zh 全量搬运成本巨大;
「原文即 key」zh 零维护(原文即显示),只有一本 EN 字典,miss 回落=分批交付期间中英混排但不破功能。
代价:未来改中文文案须同步 EN 字典 key(单人项目可接受);同形异义词条靠微调原文区分。

### 2.2 三类写点的接入方式

| 写点类型 | 接入方式 |
|---|---|
| HTML 静态文本(252 处) | boot 时 TreeWalker 遍历 `document.body` 文本节点,整节点 trim 后查 `EN` 命中即替换;仅 en 态执行,zh 态零开销 |
| JS 动态字符串(toast/tips/图鉴/轮盘…) | 写点包 `t('…')`;拼接文案拆成片段级 t()(`t('已切换 · ') + '<b>' + t(state.auto ? '自动巡航' : '手动驾驶') + '</b>'`),HTML 标签留在 t() 外 |
| 数据表字段(label/tip/name) | 表内中文原样不动,**渲染点**包 t()(每处渲染查字典);避免动 100 处数据定义 |

### 2.3 语言切换

- 入口:设置面板标题区加语言段(`中 文 / ENGLISH` 两档 segment,复用 `.tgSegs` 样式语言)。
- 行为:写 `pov.lang` → `location.reload()`(**刷新生效**,不做运行时热切——单文件内数百动态写点实时替换成本高且易漏;世界状态全持久化,reload 无损)。
- `<html lang>` 与 `document.title` 按 LANG 同步(en 态 title 纯英文 `OTHERWORLD RIDE`)。

### 2.4 排版规范

- 中文文案原样保留(含「点 按 开 始」字间空格排版——那是中文排版习惯)。
- 英文:大写+自然空格,**不复制字间空格**;现有 CSS `letter-spacing` 对大写英文天然成立,无需改样式。
- 富文本(`<b>`/`<small>`/`✦`/`★` 符号)保留符号语言,en 只换汉字部分。

## 3. 文案基调示例(游戏化本地化对标)

| 中文(原文) | English |
|---|---|
| 选 择 模 式 | CHOOSE MODE |
| 点 按 开 始 | TAP TO START |
| 每日挑战 | Daily Run |
| 固定赛道 · 每天全网同款 | Fixed track · same for everyone today |
| 跑最远 | Distance Run |
| 一条命 · 顺序赛道 | One life · tracks in order |
| 物理 / 街机 | PHYSICS / ARCADE |
| 已切换 · 自动巡航 | Switched to · <b>AUTO CRUISE</b> |
| ✦ 大 奖 ✦ | ✦ JACKPOT ✦ |
| 请横屏体验 | Please rotate to landscape |
| 再来一局 | Run Again |
| 复制挑战 | Copy Challenge |

原则:短句、常用游戏术语(One life / Daily Run / Combo / Jackpot)、数字与符号位不变。

## 4. 分批交付计划(v588 起,一批一提交一 bump)

| 批次 | 范围 | 词条量级 |
|---|---|---|
| **B1 基建** ✅(2026-11-24,v588) | LANG 检测+EN 字典+t()/tp()+boot 静态替换+设置面板语言档+reload+`<html lang>`/title 同步;通路词条 60 条(等待页/模式门/设置面板骨架/结算屏/横屏/录屏/限时门/HUD 档位);探针 18/18 PASS(`probes/i18n_b1.py`) | 60 |
| **B2 主流程** ✅(2026-11-24,v589) | toast 28+tipsFlash/Set 17+coinSay 53+挑战域 20(容错徽章/chTag/待发门/难度名)+结算屏 rTag/rBest+触屏两行+tipsQuick 速查条(拆条包 t)+tipsDetail 说明面板+zoneGuide+BIOME 名+天气·光照名(biomeSub 渲染点);探针 6/6(`probes/i18n_b2.py`)+B1 回归 18/18 | ~160 |
| **B3 设置面板+挑战** ✅(2026-11-24,v590) | 六页签动态渲染:挑战历史/详情(chdTag 四支/chdRec)+PLAY_GUIDE 四组 44 词条+徽章宫格(15 名+组名+RUN_TABLE label 渲染点)+spBank 双卡+场景列表 48 名+4 chip+调试区 26 项(真机复测/宠物选种器/性能档案);探针 5/5(`probes/i18n_b3.py`)+B1/B2 回归 24/24 | ~110 |
| **B4 宠物+轮盘** ✅(2026-11-24,v591) | 图鉴宫格(dexTile/dexTilePair:未相遇/二阶/碎片 tp/PET_NAMES+PET_SYNERGY label 渲染点)+护照三页签(ppStamps **函数内**统一包 t=五调用点一次覆盖/tabs 三/全集·全见达成/天气·时段组名)+轮盘真跑链(静态列头/rgVal 三写点/rgTip/幸运行 tp×2/JACKPOT 横幅/构筑行/任意键出发/停轴 splash);探针 5/5(`probes/i18n_b4.py`,轮盘 headless 真停轴)+B1~B3 回归 29/29 | ~40 |
| **B5 扫尾+审计** ✅(2026-11-24,v592) | 运行时审计探针 `probes/i18n_audit.py`(自由骑真跑→面板六页签+护照三子页+调试子页→轮盘真跑落档,TreeWalker 全 body 中文文本断言=0 白名单制)clean;长尾清零:chTag HUD 模式标签 3 处(SVG 尾字面量)+收币连击「N 连中」2 处+jumpBtn「跳 / 扎」词条;B1~B4 回归 34/34 | ~5 |
| **真机排版三修** ✅(2026-11-24,v593) | 用户真机截图两轮:①splash 副标题 en 档字距(.22em/.12em,zh 海报档 .4em+.3em 拉丁 66 字符行超视口)②轮盘浮窗 en 高度恒定(rgSum nowrap+rgTip 恒占位)③mgSub ESC 回门提示包 t(审计补回门态采样);全链回归+审计 clean | +2 |
| **真机反馈双修** ✅(2026-11-24,v594) | 用户「每个游戏模式开始的提示还是中文啊」+「第二行的字体不对」:①模式开局 splash 收尾——dist「跑 最 远 · 一 条 命」**两处**写点+freeStartHTML 两分支(螺旋/自由骑)+mgSpiralSub 回门副标包 t,词条 +3(术语对齐 FREE RIDE/SPIRAL WORLD)②#biome 加 `-apple-system` 前缀(iOS 无 SF Pro SC 字体族,en 拉丁落 PingFang Light Latin 发糊;汉字仍 PingFang=zh 零扰动);`probes/i18n_modes.py` 固化逐模式双语复验 5 断言;B1~B4+审计回归 36/36 | +3 |
| **全量复查+布局扫描** ✅(2026-11-24,v595) | 用户「整体中文有没有遗漏」+「所有行不能单行太长」:①静态全量中文写点扫描(排除字典/注释/数据表/内部串)揪出 **12 组漏网**——canvas fillText 表盘「自动/手动」(TreeWalker 不可达)/TIPS_INFO 动态 title(boot 只跑一次)/点塔投掷×2/petTag「宠物双倍」tp 语序/「N 连断了」×2/share title/录屏下载提示/啵噗 coinSay 通道(toast 通道已迁)/statsBox 三行 tp/mgSub 初始态/freeTag SVG 尾/zh 比对失效,词条 +14 ②genBiomes 程序化地名英文化(GIANT_EN 36 名+SUF1_EN,生成=纯会话态单存 nameEn,渲染点 nameEn‖t(name))③`probes/i595_en_layout.py` 12 态溢出/nowrap 检测(844×390+1200×800 双比例 0 溢出)+模式门 en 修(标题 15px 恒单行+副标恒两行=六卡等高);七探针回归 43/43 | +14 |
| **真机浮层/字体/呼吸感三修** ✅(2026-11-24,v596) | 用户「Toast在英文下是不是太大了」「会有类似的字体,都一起改了吧」「几个分组要有呼吸感」「语言第一个叫 English 第二个叫简体中文」:①en 全局档 coinSay 22→13px+toast 15→12px(22/15 是 zh 海报档,密度断点 max-height:500 在 iPad 类高视口不命中=en 必须全局档)+折行护栏(white-space:normal+max-width)②body+.ui 根类字体栈统一 -apple-system 首(#toast 无 .ui 类株连+#coinSay 走 .ui 老栈)③gGroup 组间距 9/3→22/8+ppGrid/媒体档同步(全局 zh 同调)④语言档名换序 English/简体中文;`probes/i596_floats_breath.py` 23/23+全链 8 探针 66 断言(审计白名单加「简体中文」合法中文例外) | 0(词条精简 −2 处措辞) |
| **toast 大屏占比校正** ✅(2026-11-24,v601) | 用户 iPad 截图「现在toast会太小吗」:量测实锤同文案占屏高 iPhone 密度档 8.5% vs iPad 类 4.3%=大屏相对缩水——基础档 en 13.5→14.5+zh 14→14.5 两语言拉齐(消 0.5px 特例),密度档 12px 不动;probes/i596(23/23)+i598(14/14) 断言随口径更新 | 0 |
| **真机四修+注释垃圾救活** ✅(2026-11-24,v599) | 用户「总金币跳到十几万再跳回」「Ink Jiangnan 字体还是不对」「toast 比刚才小比现在大中间一点/中文也同样小一点点」「数字应该跟左边一样高」:①金币跳变根除(scoreDelta 内同步 coinRun+HUD 恒本局口径,外部手拷删行防双倍)②#biome en 档字重 400+字距 .3em(SF Light 细糊)③toast en 13.5px/zh 基础档 14px+密度块内 en 例外(html[lang=en] 特异性压过媒体档的补法)④#chTime/#freeTime 14px 与模式标签同高+521 注释垃圾吞规则救活(#chTag 14px 从未生效的历史悬案,styleSheets 规则链 dump 实锤);`probes/i598_hud_polish.py` 14/14+九探针 72 断言 | 0 |

每批收尾:主探针回归 + 该批次截图(844×390 手机比例,zh/en 双态)。

## 5. 验收标准

1. **运行时审计探针**(`probes/i18n_audit.py`):en 态 headless 跑真流程(开局骑行→开设置→切各页签→抽轮盘→结算),收集可见文本节点含 `一-鿿` 者,断言 = 0(白名单制豁免)。这比 grep 可靠——覆盖动态拼接与数据表渲染。
2. zh 态回归:主探针照常全绿,zh 态视觉零变化(zh 走原路径,t() 直通)。
3. 切语言 reload 后:存档/挑战历史/图鉴/徽章全保留(`pov.*` key 不含文案)。
4. 双态截图对照:模式门/结算屏/设置面板/轮盘,zh/en 各一套。
5. grep 兜底:en 态源码审计=所有用户可见写点(排除注释)已包 t() 或在 boot 替换覆盖内。

## 6. 风险与坑(预登记+实录)

- **漏网写点**:1209 行含中文 JS 行里注释与文案混排,肉眼迁移必漏——兜底靠 §5.1 运行时审计,不靠 grep 逐行核。
- **【B1 实录】逐字标题拆 span**:`.btLogo`「异界骑行」是 4 个单字 span(`--i` 延迟动画),整词 key 永不命中 TreeWalker 替换——内核 boot 加逐字容器特例:en 态按词重拆 span 同动画(zh 原样)。同类结构再现时照此办理。
- **【B1 实录】setPanel 关闭态 visibility:hidden**(v535)使 `innerText` 返回空串——探针取文案一律 `textContent`;`hidden` 属性(display:none)反而 fallback textContent,两者行为相反。
- **【B1 实录】HUD 局部变量 `t` 遮蔽全局 `t()`**(syncHints 两处 `const t = ...`)——动态写点包翻译用 `window.t()` 显式调用,不重命名局部变量。
- **【B2 实录】字典 key 必须按 TreeWalker 实测节点形态写,不能按 HTML 源码视觉形态手打**:tipsDetail 首批 20 条 key 手打带前导空格/漏尾部「·」,全部 miss(HTML 里 `<b>x</b> 文案` 的空格在元素间隙,文本节点 trim 后无前导空格;尾「·」是独立节点)。修正流程:en 态跑一遍 dump 残留 textContent→逐字照抄做 key。
- **【B3 实录】模板串内不能用 JS 拼接**:`\`...分享（L）\`` 改成 `\`...' + window.t() + '\`` 是字面量不求值——模板串内必须 `${window.t()}` 插值;反引号串与单引号串的翻译包法不同。
- **【B3 实录】词条追加脚本条件分支会吞词条**:「随机」词条依赖「宠物 = 随机掷」不存在的分支,后者 B2 已录=分支跳过、「随机」没落字典→残留。批量脚本追加词条一律无条件插入(重复 key 靠前置 count 查重),不写条件分支。
- **【B5 实录】串尾部字面量替换必须查引号配平**:`</svg>跑最远';` → `</svg>' + window.t('跑最远') + ';` 产生未闭合串(`+ ';` 的 `'` 吞掉分号)——三处同批写入,跑 `new Function` 全 script 块语法机检才兜出。尾部字面量迁移的正确形态是 `</svg>' + window.t('…');`(收尾不补 `+ '`);改完一律过语法机检。
- **【B5 实录】HUD 模式标签藏在 SVG 拼接串尾部**(chTag 三处 `...svg/>跑最远`)——视觉上像 icon 串不像文案,grep「跑最远」命中的词条行会掩盖字面量行;运行时审计(SPEC §5.1)是唯一可靠兜底。
- **【v593 实录】en 态排版修正一律走 `html[lang="en"]` 选择器**:zh 的字号/字距(如 splash 副标题 .4em+.3em 汉字海报档)是为汉字设计的,en 66 字符同档=行超视口;只在 en 分支改值,zh 物理不可达=零回归面。轮盘浮窗同法(rgSum nowrap 单行+rgTip 恒占位)。
- **【v593 实录】审计采样必须覆盖「回门态」**:mgSub 的 ESC 回门提示只在骑行中 ESC 才渲染,首次门页没有——运行时审计的流程链要对着「用户实际会走到」的态清单设计,静态 HTML+单次流程采样都会漏。
- **【v594 实录】同名写点跨函数域再现,rg 全量是唯一防线**:dist splash「跑 最 远 · 一 条 命」字面量在 14578(模式门入口)与 14694(另一入口)两处**逐字相同**——Edit replace_all 一次覆盖,但若两处缩进不同 replace_all 会静默漏一处;rg 确认零残留才算迁完。B4 rgVal 三写点、B5 chTag 三处的同型坑第三次出现。
- **【v594 实录】iOS 无 `SF Pro SC` 字体族,拉丁落 PingFang 观感发糊**:字体栈 `"SF Pro SC","PingFang SC"` 在 macOS 有前者(拉丁=SF)而 iOS 两级全靠 PingFang 扛——**字重越大越不显、Light(300) 最糊**(用户截图 #biome 20px Light 场景名)。修法=栈首加 `-apple-system`(iOS/macOS 解析为系统 SF,汉字仍落 PingFang,zh 零扰动);桌面 Chrome 因 macOS 有 SF Pro SC 从不暴露这类问题,**真机字体反馈必须按 iOS 字体族清单核查**,不能只看桌面渲染。
- **【v595 实录】TreeWalker/boot 替换覆盖不到的三类盲区**:①canvas fillText(表盘「自动/手动」、路牌贴图)②**动态插入**的 title 属性(TIPS_INFO 每次 innerHTML 重写都带 zh,boot 只跑 DOMContentLoaded 一次)③canvas 2D 贴图文字——静态扫描(t() 参数反排除法)比运行时审计先暴露这类,两者互补。
- **【v595 实录】程序化生成内容名没有词条可言**:genBiomes 36 巨物×17 后缀动态组合,字典永远追不上——解法=生成时按 LANG 单存(nameEn),种子流隔离(后缀选坑用 seed 派生 hash 不吃主 R(),同 gseed 主随机流逐位一致=跨语言复现不互扰);渲染点 `nameEn || t(name)` 模式,内部键(used Set/撞名重采/zh 比对)恒 zh 零改动。
- **【v595 实录】「同行为双通道写点」**:气球币戳破同一次事件 coinSay+toast 各写一份,B2 只迁 toast——同名写点坑的变体,**迁一个写点前先 rg 该文案的全部通道**(coinSay/toast/tipsFlash/tipsDetail)。
- **【v595 实录】en 卡片布局等高两板斧**(v593 rgTip 同法复用):标题类缩字号/字距压回单行(20px×.22em→15px×.14em);说明类接受折行但 min-height 恒行数占位(2.7em)——行数一致=卡高一致,配合 grid-auto-rows:1fr 全栅等高。
- **【v595 实录】Playwright evaluate 在 isolated world 摸不到页面闭包**(经典 script 顶层 const 也一样)——需操作页面变量时注入 `<script>` 标签进 main world;DOM 共享所以 TreeWalker 采样不受影响。
- **【v596 实录】媒体密度断点是 en 修正盲区**:浮层字号收在 `max-height:500px` 断点内,iPad 类高视口(768/820>500)**永不命中**=用户真机恒看基础海报档;而 844×390 探针(390<500)一直在密度档=问题在桌面探针里从未暴露。浮层类 en 修正必须走 `html[lang="en"]` 全局档不依赖断点;验收要加 iPad 类视口(1180×800)看基础档,844×390 只代表手机密度档。
- **【v596 实录】修「类似的字体」找共性根类,不做单点补丁**:v594 只给 #biome 单点加 -apple-system,用户「都一起改了吧」暴露同类受害者全家族——#toast(无 .ui 类=继承 body)与 #coinSay(.ui 类但栈无前缀)通道不同根因不同;解法=body+.ui 两个根一次统一,单点修正留原处无害。
- **【v596 实录】语言档名=审计白名单合法中文例外**:语言选择器惯例是每档用母语自称(简体中文),运行时审计的中文残留检测必须豁免;换档名(中 文→简体中文)要同步白名单,python 比较式改元组用 `not in`(`!= 'a', 'b'` 是语法错)。
- **【v599 实录】注释垃圾吞规则是静默失效**:`*/（用户…` 第二段无 `/*` 开头的裸文本+悬空 `*/` 会被 CSS error recovery 连坐吞掉**下一条规则**(computed 值=继承值,永不报错)——#chTag 14px 从未生效过(恒继承容器 16px)直到用户「数字跟左边一样高」裁决才暴露;检测唯一可靠路=styleSheets 规则链 dump(matches 逐条),静态看 CSS 源码看不出来。
- **【v599 实录】html[lang="en"] 全局档特异性 (0,2,0) 恒压过密度媒体档 (0,1,0)**:en 档定值的字号在手机密度视口照样生效=小屏不收;密度敏感属性必须在密度块内补 `html[lang=en]` 同值例外(同特异性源序后赢)。
- **【v601 实录】px 恒定的浮层在多尺寸设备上占比随视口缩水**:13.5px 在 iPhone 密度档占屏高 8.5%、iPad 类只有 4.3%——「合适」的字号不是绝对值,调浮层必须量占屏比跨 844×390/1180×820/1280×800 三档对照;用户在两值间反复(15 嫌大→12 嫌小→13.5→?)时,反馈截图占比 vs 已知满意档定标,不猜。
- **拼接文案里的变量语序**:en 语序与 zh 不同(`'幸运 ' + n` → `Luck {n}`),片段级拼接若语序不兼容,该条升级为 tp() 模板整句处理。
- **coinSay 飘字宠物名拼接**:`PET_NAMES[petKind]` 是数据表渲染点,拼进词条时按 §2.2 数据表策略(渲染点包 t)。
- **分享剪贴板文案**(rShare 复制挑战):纯文本,同样走 t()。
- **竖屏遮罩 rotateMask**:静态 HTML,boot 替换覆盖。
- **`letter-spacing: .5em` 对英文标题**:大写英文+宽字距视觉偏稀,可接受(游戏惯例),不为此改样式。

## 7. 明确不做

- 不做 zh/en 之外的第三语言;不做运行时热切换;不做服务端 i18n;
- 不动注释(全部保留中文);不动数据表字段定义原文;不动音频;不动文件名/存储 key。
