# PLAN · 切片 4 宠物合成 meta 实施计划(PLAN-slotbound-pet)

> 创建:2026-11-17 · 状态:**已完成(v517,图鉴 14/14+主 74/74+轮盘 20/20+塔防 18/18 全绿)** · 上游:`SPEC-slotbound-pet.md`(推荐值已定)· 基于 v516

## 注入点清单(侦察完毕,行号基于 v516)

| # | 位置 | 用法 |
|---|---|---|
| 1 | RUN_TABLE 后(~2960) | PET_SYNERGY 表+petDex 数据层(load/save/dexMeet/synNow)整模块 |
| 2 | rollApply 双宠上车段(2983-2989) | 双只 ihash 掷种修复(现恒 dog)+petT+syn.dur |
| 3 | 上车点(10100-10101) | dexMeet(kind) 钩+二阶 petMul(lv2→3) |
| 4 | mgR 读点(8347) | ×syn.mg 磁吸扩大 |
| 5 | coinCollect(8157-8158) | sup 币 ×syn.sup+三来源 luck ×syn.luck |
| 6 | 设置面板 v478 区(13134 旁) | spDex 图鉴节 DOM+渲染 |
| 7 | reset/startCommon(7579 宠物归位行) | 光圈/体型归位(petDex 不清) |
| 8 | _dbg(12238 pet 口旁) | dex()/dexSet()/synNow() |
| 9 | 版本指纹 | 516→517 |

## 实施步骤

| # | 步骤 | 验证 |
|---|---|---|
| P1 | petDex 数据层+PET_SYNERGY 表+synNow 判定 | L0 |
| P2 | dexMeet 上车钩+二阶 petMul/体型/光圈 | R20-R22 |
| P3 | synergy 4 读点注入+pet_dual 掷种修复 | R23 |
| P4 | 图鉴 spDex DOM+渲染+全集徽标 | R24 |
| P5 | 存储防御(tamper 读回默认)+版本 517 | R25 |
| P6 | _dbg 口+探针 prw_petdex_probe.py R20-R25 | 全绿 |
| P7 | 三探针回归(74/20/18)+L3 截图(图鉴+二阶光圈) | 回归门 |
| P8 | 提交+归档+ITERATION_SPEC 入册 | 对账 |

## 风险与回滚

- petDex 读写全 try/catch+内存兜底=存储层零崩面;localStorage 不可用环境(PWA 驱逐/无痕)退化为当局生效
- synergy 读点全 `?? 1` 缺省乘=非轮盘局/无组合时与 v516 行为完全等价
- pet_dual 掷种改 rollSeed 确定掷=同 seed 同组合,R1 语义保持;旧 seed 行为变化(双只不再恒 dog)=可接受(轮盘局本就是新内容)
- 回滚:单提交 git revert;petDex 为纯新增模块,零存量路径改写(上车钩/读点全部缺省直通)
