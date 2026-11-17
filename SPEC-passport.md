# 骑行护照切片 SPEC(SPEC-passport)

> 创建:2026-11-17 · 状态:**总索引——切片 A 已完成(v521 待合流,细目 ITERATION_SPEC §10.71),切片 B/C 暂缓** · 上游:`DESIGN-passport.md`(why)
> 文档分工:DESIGN=为什么 · 本文件=切片级怎么实施(只展开下一片)· `ITERATION_SPEC.md`=实现后版本记录
> 防膨胀纪律:做完的切片压缩成 3 行归档入 §A,细节不双写

---

## 1. 切片 A · 邮戳网格最小版(全量展开)

### 1.0 范围与定案引用

- **范围**(DESIGN §4):设置面板新增「骑 行 护 照」折叠节 = 统计行 + 48 手写段邮戳网格;**只读** `seenMap`,零新持久层、零新机制、零数值接点
- 已定稿设计决策直接引用不重复:命名 D2(DESIGN §2)· 原则 D3(DESIGN §3)· 语系=宠物图鉴 dexNo 灰暗行+gGroup 组头+dexAll 徽标(v517)
- 实现载体:单文件 `index.html`,`__PRW_FACTORY_VER` 递增,**520 让位主仓在途改动(另一会话活跃实测),本切片 bump 521**

### 1.1 数据(零新增)

- 读:`seenMap`(:3149,key=BIOMES 索引,val=首抵 ts)· `BIOMES[i].name` · 手写段判定 `genSeed == null`(与 :3179 记账条件同构)
- 写:无(切片 B 才考虑新落盘;切片 A 连写都没有)

### 1.2 UI 规格(提案)

- 位置:`#setPanel .spList` 内 `#spDex` 节之后、`#chHistList` 之前(图鉴→护照→挑战历史详情顺序=收集区聚拢)
- 结构:`spGuide` 折叠节三件套(`spPass`/`spPassHead`「▸ 骑 行 护 照」/`spPassBody hidden`),默认收起,打开即渲染(随开随刷,同 :13270 dexRender 随开随刷惯例)
- 内容:`gGroup` 组头「已 抵 X / N」(N=手写段数,全集时附加 dexAll「✦ 全 集 达 成」) + 4 列 grid;已到格=场景名+首抵日期(YYYY.MM.DD),未到格=显名+灰暗虚线格(opacity .32,dexNo 同款降档)
- 双端:桌面+移动同构(spGuide 语系已双端验收过);字号 10.5/9px 真机截图后只动表

### 1.3 探针口

- `_dbg.passport()` → `{ total, seen, stamps: [{i, name, ts}] }`· `_dbg.passportRender()` 强制重渲染(对称 dex/dexRender)
- `probes/prw_passport_probe.py`(复刻 prw_petdex_probe.py 骨架):R1 手写段计数=48 · R2 空账本全灰暗 · R3 setS 真锚到段 → seenMap 落盘+重渲染亮格+日期 · R4 生成段不入册(若有) · R5 损坏 localStorage 零崩 · R6 面板截图人工目验

### 1.4 验收

- 探针全绿 + `?s=` 截图(护照节展开态)人工目验双端横屏
- 零回归:主探针 74 项跑通(改 HTML 必查);`git diff` 只含本节新增+版本行

---

## §A 已完成切片归档

(暂无)
