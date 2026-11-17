# PLAN · 切片 A 邮戳网格实施计划(PLAN-passport-sliceA)

> 创建:2026-11-17 · 状态:**已完成(P1-P8 全绿,v521,待合流)** · 上游:`SPEC-passport.md` §1 · 探索:2026-11-17(worktree v519=HEAD c297229 定位;**主仓在途 v520 未提交,行号漂移以本表为准**)

## 注入点清单(探索回填,行号基于 v519)

| 系统 | 位置 | 用法 |
|---|---|---|
| CSS 图鉴节 | :222-223(`.gRow.dexNo`) | 其后加 `ppGrid/ppStamp/ppNo` 类(spGuideBody 语系内) |
| HTML 设置面板 | :665(单行大块,`id="spDex"` 节→`<div id="chHistList">` 之间) | 插护照节三件套(hidden 默认收起) |
| JS 图鉴 meta 段 | :2958-3006(petDex 模块+dexRender) | 其后加护照只读模块 `passportCount/passportRender` |
| toggle 绑定 | :13264(`spDexHead` click→dexRender+toggle) | 旁加 `spPassHead` 同款(打开即渲染) |
| 面板打开刷新 | :13270(`renderHist(); dexRender();` 同行) | 追加 `passportRender()` 随开随刷 |
| seen 数据真源 | :3146-3151(`seenIO/seenMap`)· :3179(首抵写入 `seenMap[pi]=Date.now()`) | **零改动**,只读 |
| _dbg 探针口 | dex/dexRender 注册处(实施时 `grep -n 'dex:'` 定位) | 对称加 `passport/passportRender` |
| 版本指纹 | :5263(`__PRW_FACTORY_VER = 519`) | → **521**(520 让位主仓在途),注记写切片 A 摘要 |
| 探针 | `probes/prw_passport_probe.py` 新建(复刻 prw_petdex_probe.py 骨架:PORT/_dbg 等待/check 体例) | R1-R6 见 SPEC §1.3 |

## 实施步骤

1. CSS 三类(ppGrid 4 列/ppStamp 已到/ppNo 灰暗虚线)
2. HTML 护照节(尖括号结构复制 spDex 改 id)
3. JS 护照模块(只读:过滤 genSeed==null 计数+遍历渲染+日期格式化)
4. toggle+面板打开刷新两处接线
5. _dbg 对称口
6. 版本行 521+注记
7. 探针脚本+跑绿
8. `?s=` 截图目验 → 提交(消息体例:msg 只留索引,细节 ITERATION_SPEC §10.71)

## 风险对账

- 主仓 v520 合流:同文件异点位(对方=弹药/toast 段,本轨=设置面板段),git 自合后按行号白名单 diff 对账
- BIOMES 是否含 genSeed 段:实施时 `grep -c "genSeed: '"` 实证,N 探针断言对齐
