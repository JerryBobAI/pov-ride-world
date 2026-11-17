# SPEC · 切片 4 宠物合成 meta(SPEC-slotbound-pet)

> 创建:2026-11-17 · 状态:SPEC 定稿(自审通过,推荐值先行) · 上游:`DESIGN-slotbound.md` §7(方案 B)· 下游:PLAN
> 范围:碎片升阶 + synergy 表 + 图鉴页 + 跨局持久化(PWA 驱逐防御)。**不含**机油(切片 5)/自动反击宠物 synergy 扛塔(挂账 v2)

---

## 1. 定案引用与推荐值

| 项 | 推荐值 | 理由 |
|---|---|---|
| 「抽出重复宠物」落地语义 | 轮盘抽规则档不抽个体 → **跟随到已点亮种类=重复** → +1 碎片 | 现有系统宠物=路上锚 ihash 掷种(petOf),轮盘轴只是规则;「抽=相遇随缘,重复=已拥有」语义等价且零新模式 |
| 升阶需求 | 同种 **3 碎片** → 二阶;升阶后碎片清零 | 十种每种 10% 掷种,重复频率≈3~4 局/种,3 碎片≈半天收集节奏(留存层非速通层) |
| 二阶形态 | **petMul 2→3**(更强被动)+ 体型 ×1.25 + 金色光圈(torus 程序化) | 「体型+特效+更强被动」设计原文直译;×1.25 可辨不夸张 |
| synergy 表 v1 | **4 组**:`dog+duck` 磁吸扩大(mgR×1.5)/`cat+parrot` 超币强化(超币得分×1.5)/`frog+rabbit` 幸运共鸣(蓄幸运×1.5)/`loopy+nick` 久伴同行(跟随 30→45s) | 设计原文例 dog+duck/cat+parrot 直译;全做**运行时读点注入**(mgR/coinCollect/luck/petT 四个现成读点),零布点改动;pig/judy 留 v2 扩表 |
| synergy 生效条件 | 双只在跟(petN>=2)且组合匹配,上车瞬间判定+toast 揭示 | 「被动增益背景层运行,零驾驶注意力成本」;揭示只在上车时刻一次 |
| 图鉴页 | 设置面板新折叠节 **spDex**(v478 玩法说明同款语系);全集达成徽标纯展示 | 「全集模式并入图鉴点亮,不单开」+收敛纪律(零新模式入口) |
| 存储 | key `pov.petdex`(JSON),**try/catch 包裹+内存兜底** | PWA 驱逐坑:读失败/写失败静默降级内存态,游戏不崩;存量 8 个裸用 key 不动(挂账) |

## 2. 数据层(pov.petdex)

```js
// petDex = { lv:{dog:1,...}, frag:{dog:0,...}, seen:{dog:true,...}, syn:['dog+duck',...] }
```

- 启动读一次(`loadPetDex`):JSON.parse try/catch,任何异常=内存默认全缺省(lv 1/frag 0/未点亮),**零崩**
- 写节流:`savePetDex` 变化即写 try/catch 静默(无 debounce 必要=写频≈每次上车)
- startCommon **不清** petDex(跨局 meta 唯一持久层);只清局内 synergy 生效 flag

## 3. 碎片链(烂抽变肥料直译)

- 上车钩(petState 变 follow 处,路上单只/双宠同行轴/途中第二只全走):`dexMeet(kind)` 单入口
  - 未点亮 → seen=true 点亮 + coinSay「✦ 图鉴点亮 · {名}」+ toast 引导
  - 已点亮 → frag[kind]+1;满 3 → lv=2 + frag=0 + coinSay「✦ 升阶 · 二阶{名}」+ toast
- 双宠同行轴两只都计(双份碎片);升阶判定先后独立
- 途中第二只(petN 1→2)同样过 dexMeet

## 4. 二阶形态(上车生效)

- petMul:lv=2 时 2→3(与轮盘单宠加强轴 petPassiveMul 相乘:二阶+单宠轴=3×1.5=4.5,乘法链自然)
- petG/petG2 scale ×1.25 + 金色光圈 ring(lv=2 visible);reset/startCommon 归位;实现校正:ring **主体+车把玩偶 petDash 双挂**(玩偶=「它」的代表,主视线可见;不碰玩偶 scale 动画)
- 二阶**视觉自明**:光圈即升阶展示,图鉴页同步「二阶」字样

## 5. synergy 表(双宠组合技)

```js
const PET_SYNERGY = { 'dog+duck':{label:'磁吸扩大',mg:1.5}, 'cat+parrot':{label:'超币强化',sup:1.5},
                      'frog+rabbit':{label:'幸运共鸣',luck:1.5}, 'loopy+nick':{label:'久伴同行',dur:+15} };
```

- key 规范化:`[a,b].sort().join('+')`(组合无序)
- 判定点:petN 变 2 时(petKind+pet2Kind 查表)→ synOn=true + toast「✦ 组合技 · 磁吸扩大」+ 图鉴 syn 点亮
- 读点注入 4 处:mgR(磁吸)×syn.mg/coinCollect 超币 ×syn.sup/luck 三来源 ×syn.luck/上车 petT+syn.dur
- **pet_dual 轴掷种修复**(前置缺口):现双只恒 'dog' 缺省种 → synergy 永不可达;改为 ihash(rollSeed,新盐) 确定掷两只不同种(同 seed 同组合,R1 语义保持)

## 6. 图鉴页(设置面板 spDex)

- 结构仿 v478 spGuide:头「宠 物 图 鉴」+ 正文两组
  - 种类组:10 行「{名} ×{lv} · 碎片 n/3」;未发现=灰「? · 未相遇」
  - 组合技组:已点亮「小狗+鸭鸭 · 磁吸扩大」;未点亮=灰「???」
- 全集达成(lv 全 2 + syn 全亮):头部「✦ 全集达成」徽标,纯展示无奖励
- 打开即读 petDex 内存态渲染(折叠 toggle 同 v478)

## 7. 数据流纪律

- `_dbg` 口追加:`dex()` 读回、`dexSet(patch)` 注入(lv/frag/seen/syn 直写+落盘)、`synNow()` 当前生效组合
- 探针编号顺延 R20 起(probes/prw_petdex_probe.py 新文件)
- 确定性:宠物掷种/双宠轴掷种全 ihash(同 seed 同组合);碎片账本=玩家历史(天然非确定,探针用 dexSet 注入)

## 8. 验收(探针 R20-R25 + 回归门)

| # | 断言 | 方式 |
|---|---|---|
| R20 | 首遇点亮:force 种+上车 → seen=true+localStorage pov.petdex 写入 | petForce + `_dbg.dex()` |
| R21 | 重复+碎片:已点亮再上车 → frag+1;不重复点亮 | dexSet 注入+第二次上车 |
| R22 | 升阶:fragSet(2) 后上车 → lv=2+petMul=3+光圈 visible | dexSet+读回 |
| R23 | synergy:双只 dog+duck → mgR×1.5+syn 点亮+toast | 双宠轴(d3 seed 选组合)或 dexSet 掷种 |
| R24 | 图鉴 DOM:spDex 行读回点亮态/碎片/组合 | 设置面板 DOM |
| R25 | 存储防御:tamper pov.petdex='{{{bad' → 读回默认零崩+游戏照跑 | evaluate 污染+reload |
| R26 | 主探针 74+轮盘探针 20+塔防 18 三回归全绿 | 三探针文件 |

真机裁决项(挂账):碎片节奏(3 个/升阶)· 二阶体型/光圈观感 · synergy 数值 · 图鉴排版 compact 档 · pet_dual 掷种分布

## 9. 自审记录(2026-11-17)

- ✅ 反堆叠:零新模式入口(图鉴=设置面板折叠节)/零新布点系统(复用 petOf 掷种)/零新 HUD(揭示全在上车 toast 瞬时)
- ✅ 「烂抽变肥料」语义修正写明:轮盘抽规则档,重复=路上相遇比对图鉴——与现有 pet_none 无宠补偿轴(×1.2)并存不冲突
- ✅ PWA 驱逐坑正面处理:新 key 全 try/catch+内存兜底;存量裸用 key 挂账不动(不主动修改无关内容)
- ✅ pet_dual 恒 dog 缺口是 synergy 可达性的前置条件,本片必修(不然探针 R23 只能靠 dexSet 造假)
- ✅ synergy 全运行时读点=零布点改动;四读点都是现成变量(mgR/coinCollect/luck/petT)
- ⚠️ 推荐值先行:3 碎片/×1.25/4 组合/数值 1.5——真机后只动表(PET_SYNERGY/DEX_TABLE)
- ⚠️ pig/judy 无组合=v2 扩表位;全集达成条件含 syn 全亮,当前 4/4 可达
