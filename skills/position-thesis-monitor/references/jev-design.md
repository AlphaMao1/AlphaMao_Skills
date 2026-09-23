# Jev 语义层

当前实现使用 `jev-1.13.0` 和官方 `POST /v1/systemone`。独立问题共用同一 state 并行评估；需要前一步结果的新材料查询分阶段运行。

官方入口：[API](https://docs.typesafe.ai/api.md)、[模型限制](https://docs.typesafe.ai/models.md)、[并行问题](https://docs.typesafe.ai/cookbooks/parallel_questions.md)、[候选值抽取](https://docs.typesafe.ai/cookbooks/pre_parsed_value_extraction_cookbook.md)、[已知局限](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md)。修改集成前读当前版本。

## 实现

`questions.py` 对每条论点并行询问适用范围、证据性质、支持/削弱关系和明确反证；额外检查文段类别及假设外变化。问题正文引用具体 state 路径，问题 ID 只供程序使用。

当前版本 2.3 使用两阶段请求：第一阶段只判断范围、证据性质与文段类别；第二阶段仅对符合要求的论点询问方向和反证。不同阶段分别保存原始返回，未提问的方向标为未评估，而不是伪造一个 no_evidence 回答。

此前 2.2 在单次请求里并行问全部问题，再拦截范围不符的方向；真实年报仍会生成错误方向。2.3 不再提出这些不适用的方向题，并移除了对所有假设重复强调毛利率季度规则的提示。各假设可有自己的 scope_question，避免一个假设的期间限制影响其他假设。

可在 hypothesis.evidence_requirements 中写清季度/全年、GAAP/非GAAP及产品范围。不把年报中的全年毛利率下降当成最新季度毛利率恢复受阻。`not_addressed` 却高确定性 `supports` 等回答冲突形成复核原因，原始冲突记录保留。

state 包含初始基线、论点、当前原文及少量当时已完成的复核摘要。不会包含全部持仓成本或账户信息。完整文档按段落附近切分，保存起止字符位置，分块间保留重叠；重叠不增加证据数量。

`reported_fact/guidance_only/risk_only/not_addressed/unclear` 独立于方向。风险因素的条件句不可直接当成已经触发的反证；强模型负责检查矛盾输出、跨段因果和期间口径。

候选值抽取按“代码找候选 → Jev 选 span → 代码复制原值并校验”实现到具体数据任务中。当前通用运行器不让 Jev 生成任意数值，也不把 Score 插值当金额。

## 处理结果

- 高确定性的实质支持、削弱、混合或明确反证形成 Review 候选。
- 缺上下文的相关证据形成补证候选。
- 定期报告的复核义务由可信文档类型独立产生。
- `unknown`、非法结构、缺答案和服务失败不得记成无变化。
- 全部原始回答与问题包版本保留。阈值或显示权重调整可以复用未改变含义的判断；模型、问题含义或证据变化要重新判断。

方向与实际投资影响的差异由 C 复核解决，不能用高 confidence 省略来源阅读。中文效果、召回和错误升级率应单独测量。
