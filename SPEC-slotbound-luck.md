# SPEC · 切片 2 幸运值互锁(SPEC-slotbound-luck)

> 创建:2026-11-17 · 状态:SPEC 定稿(自审通过) · 上游:`DESIGN-slotbound.md`(D6 定案)· 下游:PLAN(轻量,注入点已侦察)
> 范围:手动驾驶表现 → 隐藏蓄幸运 → 轮盘抽取权重偏置 + 浮窗内揭示。**不含**塔防/宠物 meta

---

## 1. 定案引用(不重复论证)

| 决策 | 内容 |
|---|---|
| D6 | 驾驶中幸运值**不可见**(零 HUD);轮盘浮窗弹出时浮窗内显示「幸运值 → 抽取加成」;常驻计量条**否决** |
| 双挡循环 | DESIGN §「手动驾驶段蓄幸运 → 自动挡段管塔防/宠物」——**蓄幸运 gate `!state.auto`**(自动挡=观赏模式不蓄) |
| 互锁语义 | 「抽之前先开得好」:驾驶收成到轮盘变现 |

## 2. 数据层(提案,推荐值 goal 先行)

```js
let luck = 0;   // 本局幸运值 0-100(隐藏累积;轮盘写/收币事件写/抽取消费;startCommon 清)
```

- **来源表(推荐值,尾期汇总)**:全挂在**现有计分事件**上,零新系统
  - 贴边高手(收币 `edge > 1`,index.html:8017)→ **+3**
  - 极速收集(收币 `spd === 5`,index.html:8018)→ **+2**(与贴边同帧可叠 → 单枚 +5)
  - 连中里程碑(`coinComboN % 5 === 0`,index.html:8023)→ **+4**
  - 上限 clamp 100;**手动挡 gate**:三处全部 `!state.auto` 才累积
- **变现规则**:rollApply(真实抽取)→ **清零**;rollFall(兜底/打断)→ **保留**(兜底已是安慰奖,幸运不没收);startCommon 清零=跨局零泄漏

## 3. 加成机制(权重偏置,h 不动)

```js
// rollPick 加 luck 参数:非首档(更稀有档)权重乘 (1 + luck/100);luck=0 → 原分布完全不变
const rollPick = (axis, h, luck = 0) => {
  const tbl = RUN_TABLE[axis];
  const ws = tbl.map((t, i) => i === 0 ? t.w : t.w * (1 + luck / 100));   // 首档(标准局)不偏
  const tot = ws.reduce((a, w) => a + w, 0);
  let x = h * tot;
  for (let i = 0; i < tbl.length; i++) { x -= ws[i]; if (x < 0) return tbl[i]; }
  return tbl[tbl.length - 1];
};
```

- **R1 语义边界**:首抽发生在 arm(开局瞬间 luck=0)→ R1「同 gseed 同构筑」**不破坏**;后续每段抽取按局内驾驶表现偏移=设计意图(互锁本意),让位于互锁
- 同 seed 同 h 不变;luck 只移动分割点 → 同一玩家同表现=同构筑(局内可复现)
- **rollStop 与 rollApply 必须同一公式**:rollStop 揭示文本 `rollPick(a.key, a.h, luck)`——两处调用点都传当前 luck,防止「显示档 ≠ 落档」分裂

## 4. UI 揭示(D6)

- `#rollGate` 浮窗内加一行 `#rgLuck`:「✦ 幸运 N · 高档权重 ×1.NN」;luck=0 显示「✦ 幸运 0」(灰暗态)
- 渲染时机:rollStart(浮窗弹出瞬间揭示);rollApply 后 luck=0 下次弹出归零
- 零 HUD 合规:浮窗外无任何显示;不弹窗时不渲染

## 5. 验收(探针 R8-R11 + 回归门)

| # | 断言 | 方式 |
|---|---|---|
| R8 | 手动挡极速收币 → luck ≥2(真实链路:手动挡+速度拉满+teleport 收币,spd===5 恒真) | teleport + `ride._dbg.luck` 读回 |
| R9 | 自动挡收币 → luck 不变(互锁 gate) | 同上对照 |
| R10 | rollApply 消费:rollSetH 固定 h + luck=0 vs luck=80 → 落档不同;apply 后 luck=0 | `_dbg.rollSetH` + 落档对照 |
| R11 | rollFall 保留 luck;rgLuck DOM 揭示(rollStart 后文本含幸运值) | `_dbg.rollFall()` + DOM 读回 |
| R12 | 主探针 74 项全绿 | `probes/prw_probe.py` |

## 6. 自审记录(2026-11-17)

- ✅ D6 合规:浮窗外零显示,无常驻计量条
- ✅ 双挡循环落进实现:蓄 gate `!state.auto`,抽 gate `state.auto`(切片 1 rollMaybe 已有)
- ✅ R1 不破坏(首抽 luck=0),语义边界写明
- ✅ 零新系统:三来源全挂现有计分事件,加成=rollPick 一处参数化
- ✅ rollStop/rollApply 同公式防显示落档分裂
- ⚠️ 来源数值(+3/+2/+4/上限 100/高档 ×(1+luck/100))全为推荐值,goal 授权先行,尾期汇总
