# 建档与监控计划

## 目标与分工

A 将投资意图转成能执行的监控计划；B 使用 Jev 与代码持续处理证据；C 解决新研究问题并修订观察方法。系统同时覆盖已知论点、未映射重大变化、行动条件和来源健康。

先确定证券身份、holding/watching/研究演示、预计观察窗口。允许缺少完整研究；只询问会影响监控正确性的缺口。用户不必逐条维护后台指标。

## 最小计划

```json
{
  "id": "DEMO",
  "mode": "simulation",
  "effective_at": "2025-01-01T00:00:00+00:00",
  "asset": {"ticker": "NVDA", "market": "US", "cik": "0001045810"},
  "hypotheses": [
    {"id": "H1", "claim": "待检验的具体机制与路径", "counter_condition": "可明确观察的反证条件", "status": "draft", "origin": "simulation", "user_confirmed": false}
  ],
  "baseline": [],
  "sources": [
    {"id": "sec", "family": "issuer:1045810", "kind": "primary", "url_prefix": "https://www.sec.gov/Archives/edgar/data/1045810/", "cadence": "daily"}
  ],
  "budget": {"max_calls": 100, "max_events": 20, "max_chunks_per_event": 120},
  "policy": {"review_confidence": 0.8, "calibration_status": "pilot", "review_positive_evidence": true},
  "expected_events": [],
  "actions": []
}
```

`0.8` 仅为试运行门槛，不能描述为已校准。正式标的应通过实际样本设定门槛；低确定性且相关的证据进入补上下文的复核候选，而非静默丢弃。

`live` 模式的 `core` 论点必须有 `user_confirmed: true` 和真实 `confirmation_ref`。推断先保留 `draft`，不能由 Agent 自填确认。模拟独立使用 `origin: simulation`。

每个 baseline 项保存 `summary/source_url/available_at`，时间不能晚于计划起点。公司指引与市场一致预期分开记录，不以事后事实重建事前预期。

## 编译论点

写清原因、结果、时间窗、价值变量、反证和主要混杂。对于无法直接观察的变量，记录未来可确认事件或 source gap，不强行寻找遥远代理。

对每个关键机制考虑直接结果、领先过程、独立外部观察和反证。观察候选可多于核心论点；根据可得性、因果距离、原生频率、重叠和边际发现价值选择。Jev 可比较已有候选，强模型生成新机制和新来源候选。

监控方法保存在计划可选 `monitoring_methods`：每项关联 hypothesis_ids、observable、source_ids、native_frequency、due_when、fallback、confounders。宿主根据这些安排来源任务；当前代码不会把自然语言 observable 自动转换成不存在的数据 API。

## 修订

`plan` 将不同内容追加为新版本，不允许用更早 effective_at 覆盖历史。计划不变时幂等。新版本用于新运行；要重新评估旧事件，应将相同证据重新 ingest 到新版本映射，不修改原始记录。

用户确认只针对意图和约束变化。正常维护问题措辞、解析结构、数据映射时保留版本，并回放与该修改相关的反例。
