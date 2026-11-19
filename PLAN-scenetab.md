# PLAN · HUD 收纳切片(PLAN-scenetab)

> 创建:2026-11-18 · 状态:**已完成(P1-P8 全绿,v523,git 见 worktree-passport 轨)** · 上游:用户指令 2026-11-17「右上角的实数不要了吧仪表盘已经有了.场景列表放到设置页面里面的场景 tab 吧。有几个模式选择:顺序的、随机的,还有无限生成的」· 版本 **v523**(续 worktree-passport 轨)

## 探索结论(2026-11-18,基于 v522)

- **三模式全部已存在**:顺序(sceneOrder=null)/随机(ride.setShuffle 洗牌表 :2896)/无限生成(setInf ♾️ 纯生成 :2897,随机与无限互斥语义既存)——本切片是**入口收纳**非新功能
- `#dbg`(:648)=右上角场景组件(dbgTitle「⇅ ∞ 场景 ▾」+dbgList+自绘滚动条),**自由骑专属**(六处 hidden 链 :12914/:13009/13060/13089/13098/13125/13164,挑战/门态藏=v459)
- 竖屏 `#dbg{display:none}`(:342)=桌面验证工具定位;搬进设置面板=**转正**(竖屏隐藏一并解除)
- `#speed`:DOM :643/CSS :191-192+横屏档/elSpeed :11229/写入 :12098;名单 tapHitsUI :7429('speed','dbg')+SHOT_UI_IDS :12154('speed')
- shufBtn/infBtn 绑定 :12868-12887(rideorder 事件回同步;inf 点击 toast)
- dbgThumbSync 滚动条几何通用;dbgJump 键盘跳段保留;spCard overflow-y:auto 兜底列表高度

## 注入点清单

| 系统 | 位置 | 动作 |
|---|---|---|
| CSS #speed | :191-192 + 横屏矮档行 | 删 |
| CSS #dbg 基态 | :263 | 改面板内静态(opacity:1/静态定位/spGuide 分隔线语系) |
| CSS 竖屏 | :342 | `#dbg{display:none}` 删(转正) |
| CSS ppTab 作用域 | :233-235 | `#setPanel .spGuideBody .ppTab` → `#setPanel .ppTab`(scMode 复用) |
| HTML #speed | :643 | 删元素 |
| HTML #dbg | :648 → spPass 节后 | 整块搬入(去 .ui class;dbgTitle 删 shufBtn/infBtn;列表前加 scMode 三 chip 行) |
| JS elSpeed | :11229/:12098 | 删 |
| JS 名单 | :7429/:12154 | 'speed'/'dbg' 出名单 |
| JS 绑定块 | :12868-12887 | 两 icon 块 → scMode 三 chip 单选块(rideorder 回同步+inf toast 语义保留) |
| 版本指纹 | :5313 | 522→523 |
| 探针 | probes/prw_scenetab_probe.py | 新建 R1-R8 |

## 模式 chip 语义(单选三角,互斥既存)

- 顺 序=`!infMode && !ride.shuffled`;随 机=`ride.shuffled`;∞ 生 成=`infMode`
- 切「顺 序/随 机」先退 inf(setInf(false) 回快照)再 setShuffle;切「∞ 生 成」setInf(true)(内部清 sceneOrder)
- rideorder 事件=所有入口(按钮/控制台/URL)变化统一回同步

## 验收

专项探针 R1-R8 全绿+主探针零回归(3122 端口)+截图人审 `shots/scenetab.png`;`?m=time` 挑战态场景节隐藏语义主探针兜底
