# 执行与状态

## 持久状态

一个持久 workspace 对应一个 SQLite 数据库 `monitor.sqlite`。计划版本、原事件、每块语义判断、跨期信号、Review、扫描、水位、行动状态、事实评价和通知 outbox 分开保存。可 `export` 为结构化 JSON；`restore` 只允许空工作区，避免覆盖活跃状态。

本机开发 workspace 可以放在 D 盘；云端需提供跨运行持久卷或经验证的等价运行工具。暂时会话文件不能宣称持久状态已验证。

## 证据输入

```json
{
  "source_id": "sec",
  "source_url": "https://www.sec.gov/Archives/edgar/data/1045810/...",
  "origin_id": "sec:真实accession",
  "available_at": "2025-02-26T16:48:33-05:00",
  "title": "Annual report",
  "period": "FY2025",
  "text": "带结构与表格分隔的完整正文",
  "capture_path": "运行器生成的capture.json路径"
}
```

公开可知时间是录入门禁。`period` 表示原生观察周期，不是抓取日。相同 origin、正文和 case 重复录入幂等；正文修订保留新记录，兼容复核合并原事件。

`live` 输入需 `capture` 生成的采集凭据，程序验证来源范围、原始文件 hash 与正文 hash。该凭据是采集溯源，不是对来源说法真实的担保。模拟可使用明确登记的历史快照，不得冒充实时采集。

## 采集与运行

- `capture CASE SOURCE URL`：从已登记 HTTPS 范围采集 HTML/文本并保存原文凭据。拒绝不在范围的 URL、内网地址、自动重定向和未解析 PDF。
- `collect-us CASE SOURCE --as-of TIME`：使用 SEC 披露元数据抓取有限增量和正文，再提交水位；失败不推进。复用已有真实 `EDGAR_IDENTITY`。
- `ingest CASE FILE --as-of TIME`：将正文与来源持久化。A 股采集 helper 和已连接网页工具的结果需经正文 capture 后转换为该输入。
- `source-status CASE FILE`：文件包含 source_id、as_of、status、cursor、event_ids、error；成功水位只接受已存在且来源匹配的事件引用。
- `run CASE --as-of TIME`：批量处理当时可见的待处理事件。每块记录缓存；原事件全部分块完成后才标为 completed。失败或预算耗尽保持待续跑。
- `actions CASE OBSERVATION --as-of TIME`：数值条件使用原有有状态 predicate，并保存返回 next_state。观察必须有来源、单位和有效时间；取数环节先完成双源/适用性检查。
- `status CASE --as-of TIME`：查看当时可见的已保存状态。完整历史运行以各次 scan 与导出快照为准；当前水位表只保存最新水位。
- `day CASE --date YYYY-MM-DD`：按日导出实际输入、Jev 两阶段调用、复核及假设前后变化。普通行情也持久化，不只保留命中阈值的日子。每日回放完成后保存该日快照，避免后来的任务状态替代当时展示。

快照格式现为 `ptm-3.0`，包含 observations 与 fusions；旧数据库打开时添加新表，旧导出文件不冒充新格式。请求缓存按阶段、问题版本和完整输入匹配；scope_calls、direction_calls、market_calls 分开记录。市场输入不是正文分块，使用独立预处理和问题包，结果与资料面写入同一 signals/Review。

明确的交易日、价格、单位、日期比较与统计由代码完成。新增文件才触发财务检查；`forensic_risk.py financial` 先检查币种、会计范围、期间长度、准则与核心字段，空数据返回 unknown。

## 恢复

同一 case 一次只允许一个 scan writer。租约到期后可恢复；已保存分块不重算。Review 单独领取，完成时校验领取 token 与租约，旧 worker 的过期结果不能覆盖新结果。

`defer` 记录 blocked 的明确 blockers，或 failed 的未来重试时间。`resume` 必须显式列出已解决 blockers。失败只影响自身阶段，不撤销证据和水位。

通知先写 outbox，再由授权宿主发送；`ack ALERT --receipt ACTUAL_RECEIPT` 只在实际发送成功后执行。失败重试原 outbox 项，不重做研究。演示只展示 preview，不调用外部通知渠道。

## API 与预算

运行环境变量 `TYPESAFE_API_KEY` 优先，其次 workspace `.secrets/typesafe.env`。不要把 key 写入源码、计划、数据库或命令参数。`check` 只输出配置状态，不显示值。

Jev 错误保留 pending/failed 证据。暂时不可用时继续已有确定性检查和定期报告复核义务；只将有限紧急问题交给宿主，不把全量积压转给强模型。

每次记录实际模型输入/输出 tokens。`calls` 为尝试进入模型调用的次数，SDK 内 HTTP 重试可能更多；供应商账单费用须另核对，不能把粗估当账单。
