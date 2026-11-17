# SPEC · 切片 1 轮盘时刻最小版(SPEC-slotbound-roulette)

> 创建:2026-11-17 · 状态:SPEC 定稿(自审通过) · 上游:`DESIGN-slotbound.md`(8 项决策 D1-D8)· 下游:`PLAN-slotbound-roulette.md`
> 范围:开局三轴抽取 + 场景切换轮盘时刻 + 结算构筑评分。**不含**塔防/幸运值(切片 2/3)/宠物 meta(切片 4)

---

## 1. 定案引用(不重复论证)

| 决策 | 内容 |
|---|---|
| D2 | 轮盘时刻 = 下 1/3 非模态浮窗,道路视线保持,3s 倒计时条贴浮窗边 |
| D3 | 打断即兜底:切挡/事故/暂停任一 → 立即收起给保底,`rideSnap` 零扩展 |
| D4 | 每 1000m 固定一弹(用户裁决,拒绝自适应降频) |
| D5 | 首遇教学 = 模式门入口卡一行速查+点击图鉴;首次抽取浮窗角标「点按停轴」 |
| D7 | 触屏 = 点按停轴(触点落哪列停哪列),与桌面同构;真机裁决调参 |
| 评审 | 轮盘局为模式门第 5 入口(§12 另有「替换现有入口」备选,推荐值=新增第 5) |

## 2. 数据层

```js
const RUN_TABLE = {   // 唯一常量表,调参只动这里
  coin: [
    { id:'coin_std',  label:'标准币局',   w:40, superRateMul:1, noteRateMul:1, magnetRMul:1,   coinScoreMul:1   },
    { id:'coin_sup',  label:'超级币雨',   w:20, superRateMul:3, noteRateMul:1, magnetRMul:1,   coinScoreMul:1   },
    { id:'coin_note', label:'音符币局',   w:20, superRateMul:1, noteRateMul:.6, magnetRMul:1,  coinScoreMul:1, comboMul:1.5 },
    { id:'coin_mag',  label:'磁吸局',     w:20, superRateMul:1, noteRateMul:1, magnetRMul:1.8, coinScoreMul:1   },
  ],
  pet: [
    { id:'pet_single', label:'单宠加强', w:40, petPassiveMul:1.5, dualPet:false, noPetCoinMul:1    },
    { id:'pet_dual',   label:'双宠同行', w:35, petPassiveMul:1,   dualPet:true,  noPetCoinMul:1    },
    { id:'pet_none',   label:'无宠补偿', w:25, petPassiveMul:1,   dualPet:false, noPetCoinMul:1.2  },
  ],
  item: [
    { id:'item_std',  label:'标准道具局', w:40, densityMul:1,   balloonRateMul:1 },
    { id:'item_rich', label:'丰饶局',     w:20, densityMul:2,   balloonRateMul:1 },
    { id:'item_poor', label:'荒漠局',     w:20, densityMul:.1,  balloonRateMul:1, coinScoreMul:1.15 },
    { id:'item_air',  label:'空中局',     w:20, densityMul:1,   balloonRateMul:3 },
  ],
  fallback: { coin:'coin_std', pet:'pet_single', item:'item_std' }   // 保底组合
};
let runMods = null;   // 本局规则组合(单 owner):轮盘写,驾驶系统读,结算读;null=非轮盘局
```

- **gseed 派生**:轮盘局模式开启时 `runSeed = (gseed||Date.now()) ^ 0x5B0D`,三轴各用确定性伪随机流(线性同余,与 genBiomes 同构思路)依次抽档——同 gseed 必同构筑
- `comboMul` 仅音符币档带;`coinScoreMul` 可叠加(荒漠局 ×1.15 与金币轴互斥,无叠点)
- 应用点乘法约定:各系统读 `runMods?.<axis>.<field> ?? 1`,非轮盘局零特判

## 3. 状态机(轮盘时刻)

```
IDLE ──(场景切换checkpoint 且 ride.mode=roulette 且 auto挡)──> ROLLING(≤3s 倒计时)
IDLE ──(待发门确认开局)──────────────────────────────────────> ROLLING(首抽,角标教学)
ROLLING ──(点按列)──> 该轴停止;三轴全停 ──> APPLY(写 runMods,toast 结果)──> IDLE
ROLLING ──(3s 到)──> FALLBACK(保底三档,toast)──> IDLE
ROLLING ──(切挡|撞炸弹|坠落断连|暂停)──> FALLBACK ──> IDLE   (D3:不冻结不恢复)
```

- 每 1000m 一次;同场景段不重复弹(ROLLING 中场景计数只进一次)
- 结算屏构筑评分 = 非常规轴数 × 100(0/100/200/300),入 countUp 区

## 4. UI 规格(D2)

- DOM:`#rollGate` 浮窗,`position:fixed; bottom:0; width:min(680px,94vw); left:50%; translateX(-50%)`,z-index 低于塔预警层(切片3 预留,本片无冲突)、低于暂停门
- 三列各 = 图标 + 档名 + 滚动动画(复用现有关键帧语汇,≤5s 全程);倒计时条 = 浮窗顶 2px 收缩条
- 角标「点按停轴 · 触点落哪列停哪列」仅首抽显示(D5)
- 桌面:点击列停轴;触屏:touchstart 同语义(D7);热区 ≥40px(触屏底线)

## 5. 验收(探针 R1-R7 + 回归门)

| # | 断言 | 方式 |
|---|---|---|
| R1 | 同 gseed 两次开局 runMods 一致 | `ride._dbg.runMods` 读回 |
| R2 | 轮盘局自动挡过 checkpoint 弹窗;手动挡不弹;非轮盘局全程不弹 | `_dbg.rollState` |
| R3 | 3s 不抽 → 保底组合 + toast | 探针注入等待 |
| R4 | ROLLING 中切挡/撞炸弹 → FALLBACK | `_dbg.rollState` 轨迹 |
| R5 | 点按停轴(桌面 click + 触屏 touch 模拟) | Playwright 点击 |
| R6 | 结算屏构筑评分 0/100/200/300 | 结算 DOM 读回 |
| R7 | 主探针 74 项全绿 | `probes/prw_probe.py` |

真机裁决项(挂账汇总,不阻塞):触屏热区手感 · 浮窗遮挡感 · 844×390 缩档 · 点按停轴手感

## 6. 自审记录(2026-11-17)

- ✅ 范围守恒:未引入塔防/幸运值/meta 概念
- ✅ 数据流单向:runMods 单 owner,应用点只读乘法
- ✅ D1-D8 全引用,无新增未裁决设计
- ✅ 探针可 headless 化(真机项单列不混入)
- ⚠️ 唯一开放项:抽取表权重为 v1 提案值(goal 授权按推荐先行,尾期汇总)
