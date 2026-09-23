# 两类输入，同一处理逻辑

资料 → 原文及来源；行情 → 代码计算的指标。两类输入统一进入：证据事件 → Jev 判断 → 假设信号 → 合并证据 → 记录/更新/提醒/研究。

## 输入与运行

```json
{"documents":[],"market_observations":[],"source_results":[]}
```

将该文件传给 `ptm.py --workspace ... cycle CASE FILE --as-of TIME`。文件中的时间不得晚于回放时点。`actions` 也会将可用行情排入证据队列，后续 `run` 同时消费资料与行情。

行情最小字段沿用 observation：as_of、market_session、provider、source_url、currency、adjustment，以及 values.close（USD 等真实单位）、values.daily_return（ratio）。有真实数据时加 volume、benchmark_return；不要用假数据填满输入。程序按同币种、同调整口径、此前不同交易日计算，未到历史长度时指标为 null。

当前计算：单日/5期/20期收益、观察窗口回撤、20期均值及其5期变化、量比、同日相对基准表现。缺基准时不能声称公司特有弱势；复权或公司行动未核实先排查。

## Jev 的日线判断

- trend：strengthening / weakening / range / unknown。
- move_type：ordinary / pullback / persistent_weakness / shock / unknown。
- market_scope：broad / specific / mixed / unknown。
- 各假设的 market_effect：supports / direct_counter / indirect_pressure / not_linked / insufficient_context。

保留原始回答和程序采用的作用。非直接市场假设的 direct_counter 只能降为间接压力；不把模型的价格解释当成新经营事实。

## 汇合与升级

`signals` 保存两类证据，`fusions` 保存按当时可知信息形成的一致/冲突结果。比较以前须检查主体、假设版本含义及时间；业绩发布前的收盘价不能解释成对该业绩的否定。

资料与行情一致时可以记录或按计划更新，不必次次调用 GPT。经营兑现而市场持续走弱，或行情自身形成重大压力时，交给 GPT 解决原因、预期与风险问题。

同一 case/date 的复核合并检查与证据。新的证据到来时会使旧领取结果失效，防止旧 worker 把新增义务一起关掉。完成市场复核需保留实际调查证据；若缺数据，使用 blocked/failed 并保留提醒，不能以“没有新闻”宣布解决。

## 风险底线与权限

market_policy 可配置 review_daily_move、urgent_daily_drop、review_drawdown、urgent_drawdown、lookback_observations、relative_lag 等。当前默认数值为试运行起点，不是普遍适用的交易策略；上线按标的与用户风险要求校准。

极端跌幅独立触发高优先级研究及通知。Jev 失败或返回 record_only 都不能压掉底线。判断重估、风险核查和交易执行是不同权限；本 Skill 不自动下单。

`market_role: direct` 与 `auto_assessment: true` 必须由计划明确给出，适用于真正的市场/价格路径命题。基本面压力交给进一步研究，不自动写成 falsified。

市场证据与合并判断会出现在 `day` 输出中，供前端展示程序、Jev、GPT 各自做了什么。本轮前端等待用户确认后再适配。
