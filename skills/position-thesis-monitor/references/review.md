# 强模型研究与反馈

## 领取与解决

从 `status` 选择 qualified 或到期 failed job，调用 `claim JOB` 获取 lease_token、event_ids 和 required_checks。一次研究可覆盖同事件所有检查，不因 Jev 的多个标签重复读全文。

先阅读可定位原文，再分别记录实际结果、管理层解释、市场预期和自己的推断。财报区分全年/季度、GAAP/非GAAP、累计/单季；无事前预期时明确没有历史基线。行情与一致预期缺口不能用语言模型印象补齐。

有限补证属于 B 的观察范围：补当前文件附件、跟踪明确原始公告或查计划内客户/供应商来源。需要新解释、新价值变量或新来源方向时由 C 研究；把有效的新观察方法回填下一版计划。

## 完成结果

```json
{
  "lease_token": "claim返回的token",
  "completed_checks": ["read_primary", "scope_and_period", "hypothesis_impact", "counterevidence"],
  "title": "发生的实质变化",
  "summary": "给用户看的简明解释，包含边界和下一步。",
  "urgency": "digest",
  "review_depth": "deep",
  "user_action": {"needed": false, "instruction": "本次无需用户行动；继续观察下一披露。"},
  "next_check": "下一可确认的事实与时间窗口",
  "findings": [
    {"basis": "fact", "conclusion": "核验后的事实", "hypothesis_id": "H1", "assessment": "supported", "evidence": [{"event_id": "真实事件ID", "quote": "至少12个字符且逐字存在于原始正文的定位片段"}]}
  ],
  "monitor_patch_proposals": []
}
```

`complete JOB FILE` 检查原文引用、完整检查项、任务范围和租约，然后保存事实评价并生成唯一提醒。引用匹配和字段完整只是结构验证，不能证明研究已经正确完成；宿主必须实际阅读并给出解释。

与论点无关的事实不强行指定 hypothesis_id。缺资料使用 `basis: unknown` 并解释缺口。`falsified` 需要明确触及核心条件且完成来源与范围核验；单条模型标签不足以赋予这一状态。

复核深度写清 `limited/deep/intake`。一般条件可以先有限核对；重大技术面变化或资料/市场冲突必须进入实际调查，不能用“无新闻”结案。市场信号本身可以挑战市场预期、价格路径和持仓风险假设；经营含义要查清，交易指令仍需独立授权。

market_review_required 的任务需要 review_depth=deep、market_investigation.evidence_refs 和明确 user_action。evidence_refs 引用当时已入库的 event_id 或 observation_id。资料不足时 defer 为 blocked 并写恢复条件，保留紧急提示；不可把检查项勾齐但只有 unknown 的总结冒充完成。

## 反馈与用户体验

每次明确：旧判断哪些部分改变；是否需要修订原命题；观察方法有什么要改。三者分别处理。事实能反驳原信念，但新研究猜想不能自动成为用户已确认信念。

若只有正常业绩兑现，按用户注意力政策汇总；新高危事实需要短提醒，研究未完成时标待核实。无变化默认不推送，按需回答可以展示观察记录。

行动复核还要解决剩余收益/损失来源、重新定价条件、可靠的市场预期和关键反证。不输出缺乏仓位与风险预算依据的精确仓位建议，不执行交易。

计划补丁记录在 monitor_patch_proposals。其含义不改变用户信念、费用或访问范围时，宿主可应用并运行相关回放。涉及这些边界时展示具体差异，再让用户决定。
