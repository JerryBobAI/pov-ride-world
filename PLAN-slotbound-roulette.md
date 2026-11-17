# PLAN · 切片 1 轮盘时刻实施计划(PLAN-slotbound-roulette)

> 创建:2026-11-17 · 状态:**已完成(v514,P1-P10 全绿)** · 上游:`SPEC-slotbound-roulette.md` · 探索:2026-11-17(12860 行定位)

## 注入点清单(探索回填,行号基于 v513)

| 系统 | 位置 | 用法 |
|---|---|---|
| 模式门 HTML | :629(`mgDaily/mgTime/mgDist/mgFree`) | 加第 5 按钮 `mgRoll` |
| 模式门绑定 | :12627-12642(数字键 1~4 双表) | 加 `mgRoll.onclick=startRollMode`+键位 5 |
| 待发门/定格 | `challenge.hold` :2886;animate :10794 | 轮盘局复用 hold 定格,首抽挂点 |
| 场景切换 | `BIOME_LEN=1000` :715;HUD tick `vp=floor(camS/1000)` :11633 | 监听 vp 变化触发轮盘时刻 |
| 自动挡 | `state.auto` :6540;`toggleDrive` :6728-6738 | 弹出条件+切挡打断点 |
| 金币 | 常量 :7508-7509;`coinOf` :7613-7620(超级币率 :7622);音符币 :7566-7624;`coinCollect` :7862+(petMul/edge 消费 :7875-7880);`coinSettle` :7854-7860 | superRate/noteRate/magnetR/combo/coinScore/pet 补偿注入 |
| 宠物 | `petN` :9731-9736;`petMul` :7662;二只上车 :9777-9782 | dualPet 初始/单宠倍率 |
| 道具 | `CI_BANANA` :8566;`CI_BALLOON` :8601;`FLOCK_STEP` 族 :9236-9242(各 IIFE 格点步长+概率) | densityMul/balloonRateMul 概率处一行乘法 |
| 结算 | `challenge.finish` :12688;`countUp` :12697;`#resultMask` HTML :629 | 构筑评分行 |
| gseed | :2851;`setInf` :3186-3199;确定性 `ihash(strId, salt)` | 抽档随机流用 ihash 同构 |
| 探针口 | `_dbg` :11890;`ci` 注册表 :11895 | 加 `runMods/rollState` |
| toast | `toast(html)` :6723;`coinSay` 四档 :7840 | 抽取结果/兜底提示 |
| 打断 | `bombBoom` :8328;`state.fallT` :6541;暂停 :7369-7370/blur :6822 | D3 三路 FALLBACK |
| 手势豁免 | `tapHitsUI` :7166 白名单 | `#rollGate` 加入 |

## 新增决策 R0(推荐值先行,尾期汇总确认)

**轮盘局底座 = 120s 计时变体**(`challenge.mode='roulette'`,复用 time 模式全链路:横幅/倒计时/finish/结算/gseed-daily 机制),非跑最远变体。理由:finish/结算屏现成、时间盒短利于切片验证、`?m=` 直入机制现成。备选(DESIGN §4.1「你能活多久」语义)=dist 变体,切片 1 验证后再评估。

## 模式直入参数(新增)

`?m=roll&t=120[&gseed=N]` 直入轮盘局(仿 `?m=time` 解析处);数字键 5 = 模式门轮盘局。

## 实施步骤(顺序执行,每步可独立验证)

| # | 步骤 | 注入点 | 验证 |
|---|---|---|---|
| P1 | `RUN_TABLE` 常量表 + `runMods` 单例 + gseed 派生抽档函数 | 常量区(gseed 定义附近) | `ride._dbg.runMods` 读回 |
| P2 | 模式门第 5 入口「轮盘局」(HTML+CSS+点击处理,mode=`roulette`) | modeGate 构建处 | `?nogate=0` 手视+探针 |
| P3 | `#rollGate` 浮窗 DOM/CSS(下 1/3,三列滚动,倒计时条,首抽角标) | 浮层 DOM 区+CSS 尾部 | `?s=` 截图 |
| P4 | 轮盘时刻状态机(ROLLING/APPLY/FALLBACK+打断矩阵 D3) | 场景切换 checkpoint + 切挡/事故/暂停入口 | R2/R3/R4 探针 |
| P5 | 抽取交互(桌面 click/触屏 touchstart 点按停轴) | rollGate 事件绑定 | R5 Playwright |
| P6 | 效果应用:金币(superRate/noteRate/magnetR/combo)· 宠物(passiveMul/dualPet/noPet 补偿)· 道具(density/balloonRate) | 三个系统读点 | 数值断言探针 |
| P7 | 结算构筑评分(非常规轴×100)入 countUp 区 | 结算屏构建处 | R6 |
| P8 | 探针字段挂 `ride._dbg`(runMods/rollState)+ 新探针脚本 probes/prw_roulette_probe.py | 探针口 | R1-R7 全绿 |
| P9 | 主探针 74 项回归 + `__PRW_FACTORY_VER` 513→514 | 版本指纹 | R7 全绿 |
| P10 | 提交(msg 只留索引,细节入 ITERATION_SPEC)+ 归档 SPEC/PLAN 到 §A | git | 提交后对账 |

## 打断矩阵(D3,实现即验收标准)

| 打断源 | 检测点 | 动作 |
|---|---|---|
| 切挡 | 挡位切换入口 | FALLBACK |
| 撞炸弹/坠落断连 | 事故状态设置点 | FALLBACK |
| 暂停(ESC/blur/回门) | 暂停入口(rideSnap 之前) | FALLBACK,不进快照 |
| 场景切换重复触发 | checkpoint 计数 | 同段只进一次 |

## 风险与回滚

- 风险 1:三系统乘法注入点找错(密度参数可能是常数而非变量)→ P6 前逐点核对,找不到干净注入点则该字段本片降级为「暂不生效」并记录,不硬改系统代码
- 风险 2:浮窗 z-index 与现有浮层冲突 → **已侦察**:modeGate=58/recPrev=70/rotateMask=99,浮窗取 z-52(游戏内浮层低于门类;D3 暂停打断保证门开时浮窗已收,无共存)
- 项目纪律(ITERATION_SPEC 硬约束+验收协议,已核对):单文件不拆模块 · 新字段全可选缺省走旧路径 · L1 探针走 **3120**(`~/bin/pov-ride` 服务,已在跑)· L2 断言与实现同笔 · 调参外置(RUN_TABLE 加 URL 覆盖口 `?roll=`)· 完成=L0-L3 绿+L4 挂账写好
- 回滚:单提交,`git revert` 即回 v513 行为;runMods=null 时全部路径零特判

## 验收顺序

P1-P3 构建后先 `?s=` 截图自检(不弹窗,贴路径)→ P4-P8 探针逐条 → P9 主探针 → 真机项挂账汇总 → 提交。
