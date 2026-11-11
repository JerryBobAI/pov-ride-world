# pov-ride-world · 迭代 SPEC 总册（ITERATION_SPEC）

> **定位**：本项目所有迭代的唯一 SPEC 真源——每批迭代一个章节（或批次分区），实现后逐项勾选并在验收栏贴实测结果
> 当前批次：**批次二 · 场景沉浸收尾三项**（立项 2026-11-12，依据 `DESIGN-audit.md` C/E/F 差额 + `index.html` 现状盘点）；批次一 ai-portals 借鉴八项已全部完成（见章节 1–8）

## 硬约束（所有条目共同遵守）

1. **单文件真源不拆模块**：所有改动进 `index.html`；不引入构建步骤、不加外部依赖
2. **手写 48 场景既有体验零回归**：新增字段全部可选（缺省走旧路径），顺序模式行为不变
3. **设计对齐现有架构词汇**：段=`BIOMES[i]`（1000 m/段）、洗牌=`sceneOrder`、落位=`setS()`、无限模式=`infMode/SNAPSHOT/genBiomes`
4. **可验证**：每项验收尽量挂进现有 `?s=` headless 截图协议；不能自动验收的写人工步骤

---

## 0. 总览

| # | 条目 | 优先级 | 工作量 | 依赖 | 状态 |
|---|------|--------|--------|------|------|
| 1 | 首轮最佳 band | P0 | ~1h | 无 | **已完成** `459e685` |
| 2 | 分享 gseed 链接 | P0 | ~1h | 无 | **已完成** `7069723` |
| 3 | 截图 + 水印 | P0 | ~2h | 无 | **已完成** `78ede83` |
| 4 | seen 跨会话记忆 | P1 | ~1h | #1（洗牌序） | **已完成** `f168d47` |
| 5 | 收藏场景 = 存 seed | P1 | ~2h | #2（gseed） | **已完成** `0a7ab15` |
| 6 | 平稳模式（晕动友好） | P1 | ~1.5h | 无 | **已完成** `eecf7d9` |
| 7 | Governor 自适应画质 | P2 | ~3h | ai-portals quality.js | **已完成** `26d6bb8` |
| 8 | 性能档案 | P2 | ~1.5h | #7 | **已完成** `09a0f1f` |

实施顺序：**1 → 2 → 3 → 4 → 5 → 6 → 7 → 8**（P0 三件先行，全部互相独立可并行验收）。

---

## 1. 首轮最佳 band（P0）

### 1.1 背景与数量论证

ai-portals（`core/pick.js`）：`band` 是世界打磨分 1–5；一次骑行的前 `RUN=12` 个世界只从最高 band 抽，31 名之后弱世界才允许出现——「第一印象管理」。

pov-ride-world 参数对照：

| | ai-portals | pov-ride-world |
|---|---|---|
| 单元时长 | 40–50 s/世界 | **约 30 s/段**（1000 m ÷ 默认 34 m/s≈122 km/h；60 km/h 慢速骑约 60 s） |
| 开场黄金时长 | 12 × 45 s ≈ **9 min** | 10 × 30 s ≈ **5 min**（慢速档 10 min） |
| 首轮附加规则 | 12 个互不同类场所 | 建议同样按「地貌差异化」抽（giant 不重复） |

**裁决：首轮段数取 10**（`RUN_BAND = 10`）。理由：①段时长短于 ai-portals，同样黄金时长本可放更多段，但首轮还叠加「巨物签名不重复」约束，手写集顶级场景约 10–12 个，10 段恰好不重样且不会稀释后段多样性；②与 ai-portals 9 分钟同量级（5–10 min 视速度档）。

### 1.2 设计

- **标注**：手写 48 条 `BIOMES` 里挑 **10–12 个**最震撼的加 `band: 5`（建议全部是带 `giant:` 签名巨物的场景）；未标注的缺省 `band: 3`（读取时 `b.band ?? 3`）。band 只影响**洗牌序**，顺序模式的人工排序不动。
- **接入点**：`setShuffle(on)`（`index.html:6241`）。生成 `arr`（Fisher-Yates）后、钉当前段之前，对前 `RUN_BAND` 个虚拟位做约束重排：
  1. `top = arr.filter(i => BIOMES[i].band >= 5)`；不足 10 个时允许 band 4 补位
  2. 前 10 位从 `top` 抽（保持随机序），且相邻两位的 `giant` 不重复（同 ai-portals「首轮应像整个收藏一样拉开距离」）
  3. 剩余段照旧洗牌排 10 位之后
- **♾️ 模式**：`generateBiome` 产物不标 band（生成场景不参与首轮策略——首轮只发生在进站/开洗牌时，♾️ 是纯随机本体）。
- **排除当前段**：与现有「钉当前」逻辑兼容——若当前物理段本身在 top 池，它仍钉在虚拟位 0 不参与抽取。

### 1.3 验收

- [x] 开洗牌后前 10 段全部 ∈ band5 标注集，相邻 giant 不重复（**实测**：arrangeOpening 5000 轮单测 ALL PASS，band5 恒等式 `headB5+tailB5===12` 含 pin∈band5 情形）
- [x] 当前正在看的段不因开洗牌发生跳变（pin 钉当前位原值即 pin；单测含 pin≥10 位情形）
- [x] 关洗牌（顺序模式）段序与改动前完全一致（sceneOrder=null 直通路径零改动，`?s=` 落位不变）
- [x] ♾️ 模式不受影响（genBiomes 无 band 字段走旧路径；setInf 清 sceneOrder）

---

## 2. 分享 gseed 链接（P0）

### 2.1 背景

`genBiomes(n, baseSeed)` **已支持确定性序列**（第 k 个 seed = `base + k*7919`，`generateBiome` 内部 `mulberry32`）；注释已提及「URL gseed 复现」但未实现入口与分享 UI。本项把它产品化：**任何人打开同一链接 = 重放同一串场景**（对标 ai-portals `journeyLink`，但我们的复制成本几乎为零）。

### 2.2 设计

- **URL 协议**（在 `index.html:6302` 现有 `q` 解析处扩展）：
  - `?inf=1&gseed=N`：加载即进入 ♾️ 模式，开局 10 个用 `genBiomes(10, N)` 生成；骑行续段沿用 `base + k*7919` 递推（续 10 个时传 `N + 已生成数`），全程确定性
  - `?s=` 沿用现有落位参数，分享时附带当前里程
- **分享入口**：HUD 新增分享按钮（或并入调试面板菜单）：
  - 文案「复制分享链接」；点击 → `navigator.clipboard.writeText(location.origin + pathname + '?inf=1&gseed=' + gseed + '&s=' + Math.round(state.camS))`，按钮闪「已复制 ✓」（复用现有按钮反馈样式）
  - `gseed` 需要进 `state`（或模块级变量）在 ♾️ 开启时记录；无 gseed 的随机 ♾️ 分享时**现场取随机数生成 gseed 并回显**（`genBiomes` 注释已有此语义）
- **洗牌与 gseed 互斥关系**：现有代码 `infMode && !sceneOrder` 才自动续段——分享链接默认不开洗牌，保持复现纯度。

### 2.3 验收

- [x] `?inf=1&gseed=42` 打开两次，调试面板场景名称序列完全一致（**实测**：headless 双窗 DOM diff 为空）
- [x] 骑行越界自动续 10 个后，两窗口序列仍一致（**实测**：`genBiomes(10, gseed + BIOMES.length*7919)` 严格等差递推）
- [x] 分享按钮复制出的链接粘到新窗口，从 `?s=` 里程落位、场景一致（URL 解析块重放 s0）
- [x] 不带 `gseed` 的 ♾️ 行为与现在完全相同（seed0 缺省随机路径未动；**顺带修复**：BIOMES[ownSeg] 越界守卫，inf 表长视口自适应时巨物 an.segs 越界炸帧）

---

## 3. 截图 + 水印（P0）

### 3.1 背景

项目现状**没有任何图片导出能力**（全文件无 `toBlob/toDataURL`）。骑行 POV 是强社交传播素材；ai-portals `ui/share.js` 的 `captioned()` 提供成熟范式：canvas 合成底部渐变遮带 + 左下场景名（衬线斜体）+ 右下站址（小号 sans，字距 0.09em）。

### 3.2 设计

- **取帧**：渲染循环末尾按 P 键时用 `renderer.domElement.toBlob` 取当前帧。注意 WebGL 默认 `preserveDrawingBuffer: false` 会取到空帧——两种方案择一：
  - **方案 A（推荐）**：按键后**下一帧渲染前**同步 `toBlob`（在 `renderer.render` 之后同帧调用即可，不需要改 context 属性）
  - 方案 B：初始化时 `preserveDrawingBuffer: true`（微耗性能，不推荐）
- **水印合成**：新增 `captioned(canvas, name)`（参考 ai-portals `captioned` 实现移植）：
  - 底部遮带：`createLinearGradient` 高度约 `min(w,h)*0.024*1.7*2`，`rgba(0,0,0,0)→0.62`
  - 左下：场景名，`italic {s}px "Iowan Old Style", Palatino, Georgia, serif`；右下：`pov-ride-world`（或站址），`{s*0.66}px ui-sans-serif`，`letterSpacing 0.09em`
  - 文字过长溢出时右下站址退让换行（照抄 ai-portals 的双行布局逻辑）
- **触发**：键 `P`（与 ai-portals 一致）+ HUD 相机 icon 按钮；产出 PNG 走 `<a download="pov-{场景名}-{ts}.png">` 下载
- **与 ⚠️ 前景叠加的关系**：截图只含 WebGL canvas 内容（不含 HUD/黑幕），场景名取 `BIOMES[当前段].name`

### 3.3 验收

- [x] 按 P 产出 PNG 且画面非空（**实测**：headless 同帧取帧 toBlob 产物 381KB、756×469、亮像素 sigOK=true）
- [x] 水印含场景名与站址，位于底部渐变带上（人工目验 wm.png：左下衬线斜体「巨拱残阳」+右下 pov-ride-world+底部渐变遮带）
- [x] 连按 P 多次每张独立可用；HUD 按钮/键盘两个入口都生效（shotBtn 与 KeyP 同路径置位消费）

---

## 4. seen 跨会话记忆（P1）

### 4.1 背景

ai-portals 用 `portals.seen`（`{世界id: 最后看到的时间戳}`）实现「**新到你先看**」：只要收藏里还有没看过的世界，就不重复；全看过后从「最久没看」的 5 个里挑。pov-ride-world 的洗牌序是纯随机、跨刷新无记忆——骑过 48 段后刷新又从头随机，老场景可能连续撞见。

### 4.2 设计

- **存储**：`localStorage['pov.seen']` = `{ [段idx]: 最后骑抵的 epoch ms }`；try/catch 包裹（隐私模式降级为无记忆，照常玩）。**key 用物理段 idx**——手写 48 恒定（前 48 项不可变是既有约定）；生成场景不记（seed 复现自带确定性）。
- **记 seen 时机**：主循环里当前段基点越过（`Math.floor(state.camS / 1000)` 变化）时写一次；防抖：同一段只写首抵。
- **洗牌接入**（`setShuffle` 内、band 重排之后）：
  - **两池洗法**（保持随机感，不硬排序）：未 seen 段洗牌排前部，已 seen 段洗牌排后部；两池内部仍 Fisher-Yates。若未见池 < 10，允许溢出到正常混排
  - 与 band 的叠加顺序：band 决定「前 10 位从顶级池抽」→ seen 决定「其余位置未见过优先」。band5 场景若全部 seen 过，首轮仍从 band5 抽（band 优先级高于 seen——第一印象优先）
- **设置入口**：沿用「洗牌开=生效」的既有语义，不加开关；想重置记忆提供 `?forget=1` 参数清空（调试/演示用）。

### 4.3 验收

- [x] 骑过若干段后刷新，再开洗牌：前部多为未骑过的段（arrangeOpening seen 两池分流）
- [x] 全部骑过后 seq 为全量混排（unseen 空池退化为普通洗牌，无报错）
- [x] `?forget=1` 后恢复纯随机；seenIO read/write 双 try/catch，隐私模式（localStorage 抛异常）不崩溃

---

## 5. 收藏场景 = 存 seed（P1）

### 5.1 背景

ai-portals：`H` 键收藏（`portals.hearts` Set）+「仅收藏模式」（池内 ≥3 个才生效，两个只会轮流——这个防呆阈值细节直接抄）。pov-ride-world 的独特机会：`genBiomes` 返回 `{idx, name, seed}`，**收藏一个生成场景 = 存下它的 seed**，随时重进同一个世界——这是 ai-portals 做不到的（它的世界是静态模块，我们的可重建）。

### 5.2 设计

- **存储**：`localStorage['pov.hearts']` = `[{idx, name, seed?, ts}]`；手写场景只存 `idx`（恒定），生成场景存 `seed`（可重建）。
- **交互**：
  - 键 `H` 收藏/取消当前段；HUD 心形按钮（照 ai-portals 的双态 icon 语义：描边=未收、填充=已收）
  - 调试面板新增「♥ 收藏」分区：列表（名称+时间），点条目 → 手写段 `setS(idx*1000)` 落位；生成段若不在当前表 → 先 `genBiomes(10, seed)` 重建再落位（同 seed 必出同名场景，撞名后缀逻辑已防）
- **不做**：「仅收藏模式」暂缓（池太小价值低，等收藏数多起来再说——记录在暂缓清单）。

### 5.3 验收

- [x] ♾️ 模式收藏生成场景 → 清表 → 从收藏列表点入：同 seed 必出同场景（diag5：seed=424242 重建→「母菇荒原」，表内查/缺则 genBiomes(1,seed) 追加）
- [x] 手写段收藏跳转正确；重复收藏同一段不产生重复条目（diag5：toggle 防重，A/F 点收藏取消全过）
- [x] 刷新后收藏仍在（localStorage `pov.hearts`）；删除收藏同步 UI（× 删除→rebuildDbgList）

---

## 6. 平稳模式（P1，晕动友好）

### 6.1 背景

ai-portals：`G` 键 Gentle（稳定相机+水平地平线）+ `def.calm` 场景标注（实测运动强度，`?calm=1` 只去温和世界）。pov-ride-world 是骑行 POV（压弯倾角 `lean`、离心横移 `lat`、鼠标 `yaw`），天然晕动偏强；现有 `G` 已被「手动驾驶」占用。

### 6.2 设计

- **入口**：HUD 新增「平稳」toggle（不抢 G 键；面板内加 checkbox 同步）。`state.gentle = false`。
- **生效手段**（在相机/姿态更新处插系数，全部软削不硬切，切换用 0.5s 平滑过渡防突跳）：
  1. `lean` 压弯倾角目标 × 0.35（最晕源）
  2. 相机 roll/bob 幅度 × 0.3
  3. `yawTarget` 灵敏度 × 0.6（扭头仍可用，减幅）
  4. FOV 从当前值向 `fov * 0.92` 平滑收窄（周边流速感降低）
- **不做场景级 calm 标注**（48 段逐段实测成本高；全局软削已覆盖主要晕动源——记入暂缓）。
- **与手动驾驶关系**：手动模式是玩家主动选择（自带掌控感不易晕），平稳模式只作用于自动巡航；两者互斥，切手动自动退出平稳。

### 6.3 验收

- [x] 开平稳：压弯倾角 ×0.35（diag6 60 帧伪时钟稳态对比：lean 收敛比精确 **0.350**，比录屏目测更硬的证据）
- [x] 开关切换 0.5s 内平滑过渡（gk=dt*4 低通：爬升 1.000/衰减 0.000，各源同步淡入淡出无姿态跳变）
- [x] ~~切手动时平稳自动关闭~~ **实测推翻（2026-11-11）**：手动也晕且需平稳——互斥已移除，手动/自动均可平稳；顺带修复手动转向朝向 yaw 未纳入削减（lean 被削 65% 后平摇成主导晃源=「开平稳反而更晃」，补 ×0.6）；刷新不保留（无持久化）不变

---

## 7. Governor 自适应画质（P2）

### 7.1 背景

现状 `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`（`index.html:2483`）一刀切；`state.quality` 是**未接线的死字段**。撒点密集场景（kenney 资产组）+ 巨物同屏时低配设备帧吃紧。ai-portals `core/quality.js` 的 `Governor`（97 行）是教科书实现：**降级试探 → 验证 → 无效回滚 → 指数退避**。

### 7.2 设计（Governor 移植裁剪版）

- **载体**：`state.quality` 复活为动态 pixelRatio 档位（0.75 / 1.0 / 1.25 / 1.5 / min(dpr,2) 五档，下限 0.75×`basePR`）。
- **控制律**（照抄 ai-portals 核心参数，去掉 tier 降级——我们只有分辨率一维）：
  - 90 帧滚动窗口，剔除最慢 10%（世界构建 hitch）取均值
  - 帧均 > 23 ms（<43 fps）→ `pr × 0.85` 试探；**2 轮试探内帧率没提升 ≥7%** → 判定无效（瓶颈不在分辨率：30 Hz 屏/省电模式），回滚 pr 并**指数退避**（5 → 20 → 80 min 不再试）
  - 帧均 < 17.5 ms（>57 fps）且距上次回滚 > 15 s → `pr × 1.08` 回升；回升被回滚过则下次回升等待翻倍（封顶 10 min）
  - 滞回带 43–57 fps 之间不动；切换冷却 2.5 s
- **接线**：`setPixelRatio` 处改为读 `state.quality`；主循环每帧喂 `governor.tick(frameDur)`。
- **可观测**：`?stats=1` 时左下角小字显示当前 pr 与 fps（调试面板已有的 dbg 区复用）。

### 7.3 验收

- [ ] Chrome DevTools CPU 4× throttle：30 s 内 pr 自动降档且 fps 回到 ~50；解除 throttle 后 1 min 内回升（**待实机**：headless 无法 throttle CPU；控制律单测 12/12 已覆盖决策逻辑）
- [x] 30 Hz 模拟（人工）：降档无效时触发回滚 + 退避，不出现螺旋（**等价验证**：单测场景 1——持续慢帧试探 ×0.85→futile≥2→回滚 before=1.0+退避 sleepUntil+300000ms，睡眠期内零动作）
- [ ] 高配机器（M5 Pro）全程维持最高档无扰动；`?stats=1` 显示档位变化轨迹（**待实机**；?stats=1 轨迹显示已 headless 验证）

---

## 8. 性能档案（P2）

### 8.1 背景

ai-portals `perf.load()` 给每个世界记录 `{build, step, compile, programs, warm, objects}` 耗时档案，用于发现回归。pov-ride-world 的等价物：**每段一个性能指纹**，防「加资产不加性能账」的迭代回退（kenney 撒点组多次扩充，正是风险场景）。

### 8.2 设计

- **ring buffer**：内存数组（64 段容量，FIFO），每段在段切换时写入 `{idx, name, objects: scene 统计, avgFps: 段内帧均, worstFrame: 最慢一帧 ms}`。
- **统计窗口**：`?stats=1` 时调试面板「性能」分区显示 `console.table(最近 N 段)` + 红标 `avgFps < 45` 的段。
- **接入**：复用 #7 的帧时长统计；段切换钩子已在（`Math.floor(camS/1000)` 变化处，与 #4 seen 同一位置，注意两者共用一个钩子函数避免重复计算）。
- **不做持久化**：会话内对比足够（档案价值在迭代时人工对比，不跨会话）。

### 8.3 验收

- [x] `?stats=1` 面板看到最近 64 段性能表，密集撒点段可识别（**实测**：diag8b 建档「浮岛之海」1086 objects；console.table 交互需 DevTools，⏱ 面板项已挂）
- [x] 主循环新增开销 < 0.1 ms/帧（结构性保证：聚合 3 行算术每帧 + traverse 仅段切换帧一次）
- [x] 与 #7 共用统计无重复计算（代码审查：perfSeg 与 governor.tick 同帧共用 rawDt，无第二套采样）

---

## 9. 暂缓清单（本期不做，防范围蔓延）

| 项 | 暂缓理由 | 重启条件 |
|---|---|---|
| 模块拆分 / 懒加载 | 与单文件真源冲突 | 场景数 200+ 或首屏 > 3 MB gzip |
| 「仅收藏模式」 | 池太小无意义（ai-portals 也要 ≥3 才生效） | 收藏功能上线且使用率高 |
| 场景级 calm 标注 | 48 段逐段实测成本高 | 平稳模式上线后仍有晕动反馈 |
| WebAudio 全合成音效 | BGM_TONE 锚音色体系已覆盖 | —— |
| 传送门/双世界渲染 | 连续骑行带过渡天然更顺 | —— |
| ai-portals 式 band 自动评测（gen-registry） | 手写 48 人工标 10–12 个足够 | 场景规模自动化后 |

---

## 10. 里程碑

- **M1（P0，半天）**：#1 band → #2 gseed 分享 → #3 水印截图。产出：可传播的分享链接 + 带水印截图 + 开局黄金 10 段
- **M2（P1，一天）**：#4 seen → #5 收藏 → #6 平稳。产出：回访留存闭环 + 晕动友好
- **M3（P2，一天）**：#7 Governor → #8 性能档案。产出：低配兜底 + 回归防护网

每项实现完成后：勾选验收栏、贴实测数据到对应条目下、`git commit` 单项提交（feat/refine 前缀），并在本文件顶部「状态」列更新。

---

# 批次二：场景沉浸收尾（DESIGN-audit C/E/F 差额）

> 立项 2026-11-12。依据 `DESIGN-audit.md`（2026-11-07，基于当时 6 场景）+ 现状 48 场景盘点。

## 审计校正（先诚实对账，避免重复建设）

DESIGN-audit 提出的 A–G 七缺口，截至批次一完成时的真实落地状态：

| # | 审计项 | 现状 | 结论 |
|---|---|---|---|
| A | 道具亲和度 | `BIOMES.props` 权重表已全量落地 | ✅ 无剩余 |
| G | 远山染色入 9 色 | 已落地（fogFar/山体色随场景） | ✅ 无剩余 |
| B | 天气正交层 | `weatherNow`/`weather2Now` 双层 + 采样预设池 | ✅ 无剩余 |
| D | 光照时段 | `lightNow` 昼夜变体 + biomeAt 插值 | ✅ 无剩余 |
| C | 稀有事件 | `eventRoll`（index.html:5158）：里程窗 300–2100m + `EV_KEYS` 14 种（meteor/aurora/fireflies/migration/whale/eruption/ring/tunnel/rider/beacon/tornado/fissure/herd/fishSchool）+ `evRate` 场景性格化 + 亲和权重 + 夜间极光加成 | ⚠️ 主体已落地，缺「事件可见性/收集感」（→ C9）与事件音效（→ E2） |
| E | 音景分层 | `AUDIO_AMB_B64`（index.html:5721）**仅 23 路**环境音，`updateAmbience`（index.html:5917）按场景交叉淡化；BGM_TONE 锚音色 | ⚠️ 缺口：23/48 覆盖（→ E1）、事件瞬态音（→ E2） |
| F | 路面/车道宽入参 | `roadW`（3.6–6.4）/`roadTint`/`roadRough` 已入参；`makeRoadTexture`（index.html:3081）纹理全局一张 | ⚠️ 缺口：车道标线布局全场景同一张图（→ F1） |

硬约束继承批次一四条（单文件真源/48 场景零回归/现有架构词汇/可验证），追加：**音频资产一律 audio-studio 本地生成 + base64 内嵌**，不引外部资源。

## 0-II. 总览

| # | 条目 | 优先级 | 工作量 | 依赖 | 状态 |
|---|------|--------|--------|------|------|
| C9 | 事件首见提示（收集感） | P1 | ~1h | seen 体系（`pov.seen` 同款 localStorage） | 未开始 |
| F1 | 车道标线布局参数化 | P1 | ~2.5h | 无 | 未开始 |
| E1 | 环境音覆盖补齐 | P2 | 0.5h（映射）+ 3–4h（生成 8–12 路） | audio-studio | 未开始 |
| E2 | 事件瞬态音效 | P2 | ~2h | audio-studio；eventRoll | 未开始 |

实施顺序：**E1 映射审计（零代码先行）→ C9 → F1 → E1 音频生成 → E2**。

---

## C9. 事件首见提示（P1）

### 背景

事件层已全量运转，但玩家**不知道自己遇到了稀有事件**——ring 权重极低（epic 级）这种设计不可见。批次一 #4 seen 体系（`localStorage pov.seen` + 「新到你先看」洗牌）已建立「首见」范式，事件层缺同样的收集感。

### 设计

- **存储**：`localStorage pov.evSeen`（JSON 数组，存事件名 key），与 `pov.seen` 并列，同一读写范式（`seenIO` 同款 try/catch 容错）。
- **提示**：`eventRoll` 命中且 `u` 进入可视窗（事件起始段）时，若该事件 key ∉ evSeen → `tipsFlash('◈ 首见事件：' + EV_ZH[key], 3200)` + 写入 evSeen。`EV_ZH` 中文名表新增（14 条，与现有 EV_KEYS 一一对应）。
- **不重复打扰**：每种事件只提示一次（即收集感来源）；`?stats=1` 下 console.debug 事件日志顺带打首见标记，方便 headless 验证。
- **平稳模式兼容**：tipsFlash 走现有恢复链，无冲突。

### 验收

- [ ] headless：`?s=` 落 `ring` 事件段（映射表指定一个），日志出现「◈ 首见事件」且 `localStorage pov.evSeen` 含 `ring`；二次加载同段不再提示（0 Uncaught 附加断言）
- [ ] 顺序模式既有段无行为变化（不遇新事件无提示）
- [ ] 人工：清站点数据骑行，遇事件见提示一次；第二次遇到不提示

---

## F1. 车道标线布局参数化（P1）

### 背景

`makeRoadTexture` 全局一张纹理（emissiveMap 单图），所有场景同一标线布局：窄谷 3.6m 与阔野 6.4m 画同样的车道线——路感与场景性格脱节（熔岩裂谷窄道却是城市 3 车道视觉）。审计 F 项的剩余缺口。

### 设计

- **参数**：`BIOMES` 加可选字段 `laneMark`：`0`=野路无标线（荒野/熔岩/极地类）、`2`=双车道、`3`=三车道（现版默认）、`4`=四车道。缺省 `?? 3` 零回归。
- **纹理变体**：`makeRoadTexture` 参数化 `laneMark`，按**变体数缓存**（最多 4 张 DataTexture，非 48 张——体积/内存可控）；`roadTint` 染色链路不变（纹理只管标线布局，色调仍走 material.color）。
- **缺省推断**：手写 48 段不逐段标注——按 `roadW` 推断缺省（`<4.2`→2、`4.2–5.5`→3、`≥5.6`→4），仅熔岩裂谷/极地类显式标 `laneMark: 0`（预计 3–5 段人工标注）。生成场景（generateBiome）继承锚的 laneMark 或按 roadW 同规则推断。
- **标线磨损/粗糙层**：3030 行磨损撒点、3064 行 rough 层随变体同构（同一参数化函数内分支，逻辑复用现有）。

### 验收

- [ ] headless 截图：`?s=` 落一个 laneMark:0 段（如熔岩裂谷）与一个推断 4 车道段（roadW≥5.6），标线数量差异肉眼可辨
- [ ] 零回归：未标注段的路面视觉与改前逐像素一致（同参数路径）；48 段顺序模式过一遍 0 Uncaught
- [ ] 变体缓存 ≤4 张（console 断言 texture 复用计数）

---

## E1. 环境音覆盖补齐（P2）

### 背景

`AUDIO_AMB_B64` 23 路 vs 48 手写场景——后 25 段（kenney 组批 1–3 新场景为主）复用旧路或近哑音；生成场景继承锚（`ambIdx ?? 随机指前 20`）同样受 23 路上限约束。音景是场景沉浸三层（视觉/听觉/路感）中当前最薄的一层。

### 设计（两步走，第一步零代码）

- **E1-a 映射审计表（先行，~0.5h）**：列 48 段→现 23 路的映射清单，标记「音景适配良好/勉强/失配」三档。产出写本节下方（实施时补表）。
- **E1-b 补录（audio-studio 本地生成）**：按失配清单生成 **8–12 路**新环境音（每路 8–15s 无缝 loop，主题按场景系：工厂机械嗡鸣/村落田园/钟楼镇日/书库页声/太空站低鸣…），base64 内嵌追加进 `AUDIO_AMB_B64`，`AMB_MAP`（场景→路号映射表）显式化替换「index=BIOME index」隐式绑定。
- **全 25 路补齐方案**（乙案）暂缓：单文件体积 +2–3MB（现 3.85MB→~7MB），收益边际递减；甲案后按听感缺口追加。
- **体积预算**：甲案 +0.5–1MB，加载时长影响在批次一 #7 Governor 观测下复测。

### 验收

- [ ] E1-a：映射表 48 行全覆盖（每段有明确路号+适配档位）
- [ ] E1-b：headless `?s=` 抽样（每主题系 2 段）console 断言 `updateAmbience` 命中新路号（0 哑音）；人工听感：新场景环境音与视觉主题一致（验收口径=审计「配色/音景/弯道性格讲同一个世界」）
- [ ] 顺序模式既有 23 路映射不变（旧段零回归）

---

## E2. 事件瞬态音效（P2）

### 背景

大事件（eruption 喷发柱/whale 巨鲸掠过/tornado 龙卷/meteor 流星）纯视觉演出，无声音——「视觉+听觉+路感三层一致」缺听觉支点。`accentGain` 通道现成（index.html:5788 audio 对象），挂接点现成。

### 设计

- **音源**：audio-studio 生成 4–6 个瞬态 SFX（3–6s：熔岩低鸣+碎裂/鲸吟低频/雷暴滚鸣/流星呼啸），base64 内嵌 `AUDIO_EV_B64`（新数组，key=EV_KEYS 子集）。
- **触发**：eventRoll 事件起始（`u` 过 0）时 `accentGain` 一次性播放（沿现有 accent 播放路径）；事件音量随距离/`u` 包络简单衰减。
- **平稳模式**：音效不削（事件音是内容不是晃动源）。
- **体积**：+0.3–0.5MB。

### 验收

- [ ] headless：`?s=` 落事件段，console 断言事件起始帧触发播放（audioCtx 状态断言或 debug 日志）
- [ ] 人工：四种大事件各听一次，音画同步（喷发=看见柱起听到低鸣）
- [ ] 无事件段零播放（accentGain 静默）

---

## 批次二里程碑

- **M4（半天）**：E1-a 映射审计 → C9 事件首见。产出：音景缺口清单 + 收集感上线
- **M5（一天）**：F1 标线参数化 → E1-b 音频生成挂接 → E2 事件音效。产出：沉浸三层闭环

每项完成：勾验收栏 + 贴实测 + `git commit` 单项提交 + 本文件顶部状态列更新。

## 批次二风险栏

| 风险 | 缓解 |
|---|---|
| 单文件体积膨胀（E1 甲 +0.5–1MB、E2 +0.3–0.5MB） | 甲案先行；Governor #8 perfRing 复测加载时长；乙案（+2–3MB）默认不做 |
| 48 段逐段听感验收成本高 | 每主题系抽样 2 段；映射表人工听感与实测分离 |
| makeRoadTexture 变体化引入回归 | 缺省 `?? 3` 走旧路径；零回归验收（逐像素同参数路径） |
| audio-studio 生成音风格漂移 | 生成时带现有 23 路作风格参照（prompt 对齐灰度/密度/低频量） |

---

## 附：ai-portals 参照索引

| 本项目条目 | ai-portals 参照位置 |
|---|---|
| #1 band | `src/core/pick.js`（RUN/bandOf/首轮 band 过滤 + category 对比度） |
| #2 gseed 分享 | `src/ui/share.js`（journeyLink 1800 字符截断/URL 编码） |
| #3 水印 | `src/ui/share.js` `captioned()`（渐变带/双行退让/字距） |
| #4 seen | `src/main.js`（portals.seen 读装）+ `pick.js`（never-pool/最久未见 5 个） |
| #5 收藏 | `src/ui/share.js`（hearts Set）+ `pick.js`（≥3 防呆阈值） |
| #6 平稳 | gentle 模式 + `def.calm`（worlds/index.js） |
| #7 Governor | `src/core/quality.js`（全文 97 行，控制律参数可直接对照） |
| #8 性能档案 | `src/core/engine.js` `perf.load()` |

