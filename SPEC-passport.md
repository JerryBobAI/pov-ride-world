# 骑行护照切片 SPEC(SPEC-passport)

> 创建:2026-11-17 · 状态:**总索引——切片 A/B 已完成(v521/v522 待合流),切片 C 暂缓** · 上游:`DESIGN-passport.md`(why)
> 文档分工:DESIGN=为什么 · 本文件=切片级怎么实施(只展开下一片)· `ITERATION_SPEC.md`=实现后版本记录
> 防膨胀纪律:做完的切片压缩成 3 行归档入 §A,细节不双写(全量见 ITERATION_SPEC §10.71/§10.72)

---

## §A 已完成切片归档

- **切片 A 邮戳网格**(v521,git 2d64059):设置面板「骑 行 护 照」折叠节(spPass 三件套)+只读 seenMap 48 段首抵邮戳(名+YYYY.MM.DD)+全集 dexAll 徽标+_dbg passport/passportRender 口。零新持久层
- **切片 B 三页签**(v522):场景/事件/天时三页签(`ppTabCur` chip+事件委托)——事件页=evSeen 18 章(EV_ZH 词表白捡,无日期);天时页=新账本 `pov.ppwx`(天气 11×光照 6,animate `passportSample` 2s 节流采样,首见才写盘)。组头「已抵 X/48」并入页签文本
- **切片 C 明信片**:暂缓——金币消费出口+正交层变体戳+盖章仪式演出,见 DESIGN §4

---

## 坑实录精选(跨切片复用)

- `ppStamps(got)` 回调参数是**数组索引**,按 key 查账的维度(事件页 evSeen)必须先索引映射回 key(`got=k=>evKeys[k]`),否则全灰暗而页签计数正常(两通道不同源)
- `#setPanel` 显隐是 classList `'on'`,**不是 hidden 属性**;探针须走 gearBtn.click() 真链
- 面板内 toggle 状态机:探针重开前先归一(收起再展开),否则二次 click=收起
- 截图前 `?nogate=1`:reload 后门页复现会挡面板
- CI15a 主探针在负载抖动期(另一会话活跃)会换脸连挂:同代码三种脸=环境 flaky 铁证,摘钩二分仍挂即可无罪释放(详见 ITERATION_SPEC §10.72)
