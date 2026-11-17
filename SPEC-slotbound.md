# Slotbound 借鉴切片 SPEC(SPEC-slotbound)

> 创建:2026-11-17 · 状态:**总索引——切片 1/2/3/4 已完成(v514/v515/v516/v517),切片 5 暂缓** · 上游:`DESIGN-slotbound.md`(why,已评审 4→8)
> 切片 1 → `SPEC-slotbound-roulette.md`(已完成)· 切片 2 → `SPEC-slotbound-luck.md`(已完成)· 切片 3 → `SPEC-slotbound-tower.md`(已完成)· 切片 4 → `SPEC-slotbound-pet.md`(已完成,均归档见 §A);切片 5 机油暂缓出范围
> 文档分工:DESIGN=为什么 · 本文件=切片级怎么实施(只展开下一片)· `ITERATION_SPEC.md`=实现后版本记录(角色不变)
> 防膨胀纪律:做完的切片压缩成 3 行归档入 §A,细节不双写

---

## 1. 切片 1 · 轮盘时刻最小版(全量展开)

### 1.0 范围与定案引用

- **范围**(DESIGN §11):开局三轴抽取 + 场景切换轮盘时刻 + 结算构筑评分;**不接**塔防、不接幸运值
- 已定稿设计决策直接引用,不重复:屏幕形态 D2(下 1/3 浮窗)· 边界态 D3(打断即兜底,`rideSnap` 零扩展)· 频率 D4(每 1000m 固定)· 首遇教学 D5(门页图鉴+角标)· 触屏 D7(点按停轴)
- 实现载体:单文件 `index.html`,`__PRW_FACTORY_VER` 递增,落地版本照常入册 `ITERATION_SPEC.md`

### 1.1 数据结构(提案)

```js
// 本局规则组合,轮盘抽出即写、驾驶系统读、结算读——单例单 owner
runMods = {
  coin:  { id: 'coin_std',  label: '标准币局',   superRateMul: 1, noteRateMul: 1, magnetRMul: 1, coinScoreMul: 1 },
  pet:   { id: 'pet_single',label: '单宠加强',   dualPet: false, petPassiveMul: 1.5, noPetCoinMul: 1 },
  item:  { id: 'item_std',  label: '标准道具局', densityMul: 1, balloonRateMul: 1 },
  rarity: 0  // 非常规轴计数,结算评分用
}
```

- 生成来源:`gseed` 派生(与现有跨设备同串语义同源)——**同 seed = 同构筑**
- 每局激活子集:驾驶/道具/宠物各系统读 `runMods` 对应字段做乘法,缺省=1(标准局零特判)

### 1.2 三轴抽取表(v1 提案,开工前可调)

**金币轴**

| 档 | 效果参数 | 初始权重 |
|---|---|---|
| 标准币局 | 全 ×1.0 | 40% |
| 超级币雨局 | `superRateMul: 3` | 20% |
| 音符币局 | `noteRateMul: 0.6`(替换普通币)+ 串级加分 ×1.5 | 20% |
| 磁吸局 | `magnetRMul: 1.8`(常驻小磁吸,现磁吸仅腾空触发) | 20% |

**宠物轴**

| 档 | 效果参数 | 初始权重 |
|---|---|---|
| 单宠加强 | `petPassiveMul: 1.5` | 40% |
| 双宠同行 | `dualPet: true`(双只双倍即刻生效) | 35% |
| 无宠补偿局 | `noPetCoinMul: 1.2`(烂抽变肥料哲学:无宠不亏) | 25% |

**道具轴**

| 档 | 效果参数 | 初始权重 |
|---|---|---|
| 标准道具局 | 密度 ×1.0 | 40% |
| 丰饶局 | `densityMul: 2` | 20% |
| 荒漠局 | `densityMul: 0.1` + `coinScoreMul: 1.15` | 20% |
| 空中局 | `balloonRateMul: 3`(空中刺针主打) | 20% |

- **保底组合** = 标准币局 × 单宠加强 × 标准道具局(全轴最「不出错」档)
- 权重全部落 `RUN_TABLE` 常量表,真机后调参只动表
- 构筑评分(结算屏,最小版)= 非常规轴数 × 100(0–300),入现有 countUp+暖金区

### 1.3 探针与验收(新增探针项,挂 `ride._dbg`)

| # | 探针项 | 对应定案 |
|---|---|---|
| R1 | 同 gseed 两次开局 → `runMods` 三轴一致 | gseed 耦合 |
| R2 | 自动挡过场景切换 → 浮窗弹出;手动挡 → 不弹 | D2/D4 |
| R3 | 3s 不抽 → 浮窗收起 + toast 保底组合 | 兜底 |
| R4 | 抽取中切挡 / 撞炸弹 → 立即收起给保底,无恢复逻辑 | D3 |
| R5 | 点按停轴响应,触点落哪列停哪列 | D7 |
| R6 | 结算屏构筑评分显示(0/100/200/300) | 结算 |
| R7 | 主探针 74 项全绿(回归门) | 现有门禁 |

**真机裁决点**:浮窗遮挡感(下 1/3 是否压仪表区)· 触屏热区(40/36px 底线)· 横屏矮视口 844×390 缩档 · 点按停轴手感

### 1.4 开工前置

- [ ] 抽取表 v1 数值确认(本节,用户过目/调整)
- [ ] `runMods` 注入点盘点:金币生成率/宠物被动/道具密度三处现有参数位置

---

## 2. 切片 2 · 幸运值互锁(已完成 v515,归档 §A)

手动驾驶表现(贴边/极速/完美收串)→ 隐藏累积幸运值 → 轮盘浮窗内揭示加成(D6)。展开版见 `SPEC-slotbound-luck.md`。

## 3. 切片 3 · 塔防+石头(已完成 v516,归档 §A)

动态威胁层 + 三通道预警(D8)+ 道具家族第 5 成员 + 统一弹药池 + 双挡双解 + 哑火窗。展开版见 `SPEC-slotbound-tower.md`(含 §12 三项前置裁决定案)。

## 4. 切片 4 · 宠物合成 meta(已完成 v517,归档 §A)

碎片升阶 + synergy 表 + 图鉴页;持久化注意 PWA 驱逐坑(secure origin 前提)。展开版见 `SPEC-slotbound-pet.md`。

## 5. 切片 5 · 机油经济(暂缓)

跑最远模式专属(DESIGN §8),启动条件=A/B 落地后「乱度」评估通过。

---

## A. 归档区(切片完成后入此)

### 切片 1 · 轮盘时刻最小版(2026-11-17 完成,v514)

- 落地:模式门第 5 入口轮盘局(120s 计时变体 R0)+ 每段一抽三轴构筑浮窗(D2 下 1/3/D3 打断即兜底/D4 固定/D7 点按停轴)+ 结算构筑评分行(rarity×100);RUN_TABLE 调参表 + runMods 单例三系统 9 处乘法注入
- 验收:轮盘探针 14/14 + 主探针 74/74 + 截图 3 张人审;细节入册 `ITERATION_SPEC.md` §10.64;SPEC/PLAN 全文见 `SPEC-slotbound-roulette.md`/`PLAN-slotbound-roulette.md`
- 挂账:L4 真机(触屏热区/遮挡感/844×390 缩档/停轴手感/停轴音效);R0 底座变体与抽取表权重为推荐值,尾期汇总裁决

### 切片 2 · 幸运值互锁(2026-11-17 完成,v515)

- 落地:三来源蓄幸运(贴边+3/极速+2/连中里程碑+4 全 gate `!state.auto`=双挡循环)+ rollPick 权重偏置(非首档 ×(1+luck/100),h 不动=R1 不破坏)+ #rgLuck 浮窗内揭示(D6 零 HUD)+ 快照防分裂(roll.luck 定格 rollStart)+ rollApply 清零/rollFall 保留
- 验收:轮盘探针 20/20(真实链路 R8-R11)+ 主探针 74/74 + 截图人审;细节入册 `ITERATION_SPEC.md` §10.65;SPEC/PLAN 见 `SPEC-slotbound-luck.md`/`PLAN-slotbound-luck.md`
- 挂账:L4 真机(揭示行遮挡/蓄幸运节奏配比/双挡交替自然度);来源数值与偏置系数为推荐值,尾期汇总裁决

### 切片 3 · 塔防+石头(2026-11-17 完成,v516)

- 落地:确定性布点塔(TOWER_TABLE step173/rate0.5,ihash 同 seed 同塔位,路缘外 2.2~3.8m)+ gate(轮盘局/time 困难档/dist)+ 每塔状态机(idle/aim/cd/dud,towerTick 双循环=全里程 Map 维护+窄窗状态机)+ 三通道预警(瞄准线渐红/warnFx max 叠加/edgeBeep 最高威胁/buzz)+ towerHit 容错池(falls/bombs,0 再中=finish,scoreDelta(-10) 单路径)+ CI_ROCK 道具第 5 成员(97m/6%)+ 统一弹药池 ammo(上限 9)+ #ammoSlot 弹药段并入 coinHud + 投掷双通道(贴地 KeyF/触屏点塔 40px 热区)+ 自动反击 0.6s
- 验收:塔防探针 18/18(R13-R19)+ 主探针 74/74 + 轮盘探针 20/20 回归 + 截图 2 张人审;细节入册 `ITERATION_SPEC.md` §10.66;SPEC/PLAN 见 `SPEC-slotbound-tower.md`/`PLAN-slotbound-tower.md`;顺带修复存量 coins=0 调试通道(curtainG/lootG null 守)
- 挂账:L4 真机(三通道节奏/点塔热区/塔密度/投掷距离/哑火时长/瞄准线可见度偏淡/弹药段与 122 间距紧);塔防参数组为推荐值,尾期汇总裁决

### 切片 4 · 宠物合成 meta(2026-11-17 完成,v517)

- 落地:跨局持久层 pov.petdex(try/catch+内存兜底=PWA 驱逐零崩)+ 烂抽变肥料直译(重复=跟随到已点亮种类→碎片,3 个自动升二阶=陪伴×3+体型×1.25+金圈主体+车把玩偶双挂)+ PET_SYNERGY 四组合技(dog+duck 磁吸/cat+parrot 超币/frog+rabbit 幸运/loopy+nick 久伴,读点注入 mgR/val/luck/petT)+ 双宠同行轴 ihash 确定掷两只不同种(修恒 dog 缺口)+ 设置面板 spDex 图鉴节(种类+组合技+全集徽标)
- 验收:图鉴探针 14/14(R20-R25)+ 主 74/74 + 轮盘 20/20 + 塔防 18/18 终回归 + 截图 2 张人审;细节入册 `ITERATION_SPEC.md` §10.67;SPEC/PLAN 见 `SPEC-slotbound-pet.md`/`PLAN-slotbound-pet.md`
- 挂账:L4 真机(碎片节奏/金圈观感/synergy 数值/图鉴 compact 档/双宠掷种分布);全部数值为推荐值,尾期汇总裁决
