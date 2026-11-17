# PLAN · 切片 2 幸运值互锁实施计划(PLAN-slotbound-luck)

> 创建:2026-11-17 · 状态:**已完成(v515,Q1-Q7 全绿)** · 上游:`SPEC-slotbound-luck.md`(注入点已侦察到行号,基于 v514)

## 注入点清单(全部侦察完毕)

| # | 位置 | 用法 |
|---|---|---|
| 1 | `rollPick`(index.html:2942) | 加 luck 参数:非首档 w×(1+luck/100);rollStop/rollApply 两调用点同传 |
| 2 | `coinCollect`(index.html:8017/8018) | 贴边高手 `edge>1` +3 / 极速收集 `spd===5` +2,gate `!state.auto` |
| 3 | 连中里程碑(index.html:8023) | `coinComboN%5===0` 达成 +4,gate `!state.auto` |
| 4 | `rollStart`(index.html:2950) | 渲染 #rgLuck 揭示行 |
| 5 | `rollApply`(index.html:2959) | 变现后 luck=0 |
| 6 | `rollFall`(index.html:2976) | 不动 luck(保留语义,注释写明) |
| 7 | `startCommon` | 清 luck(跨局零泄漏,与 runMods 清同点) |
| 8 | `#rollGate` DOM + CSS | #rgLuck 行(浮窗内 D6 揭示,浮窗外零显示) |
| 9 | `_dbg` | luck getter(读回口) |
| 10 | 版本指纹 | 514→515 + 注释链 |

## 实施步骤

| # | 步骤 | 验证 |
|---|---|---|
| Q1 | luck 变量 + rollPick 参数化 + 两调用点同传 | R10 落档对照 |
| Q2 | 三来源注入(贴边/极速/连中,gate `!state.auto`) | R8/R9 真实链路 |
| Q3 | #rgLuck DOM/CSS + rollStart 渲染 + rollApply 清零 | R11 DOM 读回 |
| Q4 | startCommon 清 + _dbg luck getter + 版本 515 | L0 |
| Q5 | 轮盘探针追加 R8-R11 段(probes/prw_roulette_probe.py) | 18 项全绿 |
| Q6 | 主探针 74 回归 + L3 截图(rgLuck 揭示态) | 回归门 |
| Q7 | 提交 + 归档 SPEC-slotbound.md §A + ITERATION_SPEC 入册 | 对账 |

## 风险

- rollStop/rollApply 公式分裂(显示档≠落档)→ Q1 两处同传,探针 R10 固定 h 断言对照
- luck 揭示行挤压浮窗布局 → rgLuck 一行 11px 小字,compact 档同步收
- 回滚:单提交 git revert;luck=0 时 rollPick 分布与 v514 完全等价(w×1)
