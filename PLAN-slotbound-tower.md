# PLAN · 切片 3 塔防+石头实施计划(PLAN-slotbound-tower)

> 创建:2026-11-17 · 状态:**已完成(v516,塔防 18/18+主 74/74+轮盘 20/20 全绿)** · 上游:`SPEC-slotbound-tower.md`(推荐值已定)· 基于 v515

## 注入点清单(侦察完毕,行号基于 v515)

| # | 位置 | 用法 |
|---|---|---|
| 1 | 轮盘模块后(~3050) | TOWER_TABLE + towers Map + towerRebuild/towerTick/towerGate/towerHit/towerThrow 整模块 |
| 2 | animate 主循环(轮盘 rollTick 挂点旁) | towerTick(dt) 调用 |
| 3 | KeyF(7513,`balloonStrike(0)`) | 腾空/贴地分流:贴地+ammo>0 → towerThrow;腾空=现状 |
| 4 | warnFx 写入点(11531) | 塔锁定贡献 max 叠加(塔红光与贴边红光取 max,不覆盖) |
| 5 | bombBoom 容错池语义(8461-8464) | towerHit 照抄:time/roulette 扣 falls 池('掉×'),dist 扣 bombs 池('炸×'),0 再中=finish |
| 6 | CI_BANANA 契约(8698) | CI_ROCK 照抄(grid 97m/6%/0x70c9,拾取→ammo+1) |
| 7 | coinHud 惯例 | #ammoPill 弹药胶囊(speed 工具带旁,ammo=0 hidden) |
| 8 | tapHitsUI 白名单+pointer 落点 | 触屏点塔:pointerdown 世界投影命中检测(非 UI 白名单走塔检测) |
| 9 | edgeBeep(6816)/buzz | 三通道听觉/触觉;同屏只最高威胁 |
| 10 | _dbg(12026 区) | towers()/towerForce/ammoGet/ammoSet |
| 11 | 版本指纹 | 515→516 |

## 实施步骤

| # | 步骤 | 验证 |
|---|---|---|
| T1 | TOWER_TABLE+towers 布点(towerRebuild 确定性 ihash)+渲染(InstancedMesh+瞄准线) | R13 同 seed 同塔位 |
| T2 | 状态机 towerTick(IDLE/AIMING/FIRING/COOLDOWN/DUD)+模式 gate | R14 gate |
| T3 | 三通道预警(warnFx 叠加/edgeBeep 节奏/buzz)+towerHit 容错池 | R15 掉血链 |
| T4 | CI_ROCK+ammo+弹药胶囊 | 拾取→HUD |
| T5 | towerThrow(F 键分流+触屏点塔+飞行演出+哑火) | R16/R17 |
| T6 | 自动挡反击(0.6s 延迟+每塔一次) | R18 |
| T7 | _dbg 口+版本 516+探针 R13-R19 | 27 项全绿 |
| T8 | 主探针 74 回归+L3 截图(塔+瞄准线+弹药胶囊) | 回归门 |
| T9 | 提交+归档+ITERATION_SPEC 入册 | 对账 |

## 风险与回滚

- 塔渲染成本:InstancedMesh cap=4(同屏塔数上限,窗外不建)→ 渲染零增量风险
- 瞄准线为单根全局 Line(只画最高威胁塔)=并发受控
- 触屏点塔与骑行手势冲突:塔未高亮时点按走原有手势;高亮塔 40px 热区内=投掷(tapHitsUI 判定前插塔检测,命中即 stopPropagation)
- 回滚:单提交 git revert;towerGate=false 时全部路径零执行(自由骑/time 标准/轻松档与 v515 行为完全一致)
