---
name: contract-state-machine
description: "Formal state-machine verification and deterministic static linting for complex transaction contracts (M&A, SPA/SHA, earn-out/repurchase, escrow, multi-round redlines): cleans Word tracked changes and comments, exhaustively enumerates reachable deal paths and counterparty lock-in traps in zero-dependency Python, and regression-tests redline patches before signing. 用确定性静态校验与形式化状态机穷举审查复杂交易合同（并购、投融资 SPA/SHA、对赌回购、担保质押）：自动清洗 Word 修订痕、穷举全路径与对手锁死区、回归验证改稿补丁并输出零黑话因果链报告。"
---

# 合同状态机审查（Contract State Machine）

自由阅读只能抓住你本来就想到去查的失效模式。把静态校验、全路径交错遍历、对手锁死区计算和交付门禁校验交给确定性 Python 脚本；把推理精力留给精准条款建模与白话因果综合。

## 启动前检查

开始前确认两项输入：
1. **目标合同文件**（`.docx`、`.txt`、`.md`、`.htm`/`.html`）以及准确的审查基线。
2. **审查立场（`self` 对 `adversary`）**——例如买方对卖方、投资方对创始人/公司。

绝不臆造缺失事实，也绝不静默篡改基线。

## 工作流（L1 -> L4）

### L1 — 静态基线抽取与确定性校验

先对每一份输入合同文件运行 `scripts/extract_and_lint.py`（仅使用标准库，自动处理 `.docx` 的 Word `<w:del>` 删除痕剔除、`<w:ins>` 插入痕接受及 `<w:comment>` 批注提取）：

```bash
python scripts/extract_and_lint.py <contract_file> --dump-text <clean_baseline.txt>
python scripts/extract_and_lint.py <contract_file> --json
```

继续阅读前，先记录并核实以下内容：
- 修订插入/删除痕迹与批注（若为 `.docx`）；确认基线文本与预期版本一致。
- 条款索引、断链的内部交叉引用（将真正断链的条号与外部法规引用区分开）、未填占位符（`[●]`、`TBD`、`____`），以及金额/比例/日期的算术一致性。
- 序言与签署页的**主体直接绑定线索**（例如实际控制人/创始人连带责任、刺穿 SPV 隔离壳的 `solely for purposes of Sections ...` 直接绑定条款）。

### L2 — 全生命周期三权中间表示与不变量

阅读 `references/modeling_checklist.md`，按**全部 8 个生命周期阶段**抽取干净基线（主体直接绑定边界、竞购要约/优先权、审批与表决、过渡期承诺与公开表态、融资/托管/质押率 LTV、交割先决条件与重大不利影响 MAE 门槛、终止权与重大违约剥夺条款、救济方式与跨法域分裂管辖执行）。未涉及的阶段必须显式标注 `N/A` 并附 1 行理由——绝不挑拣单一已知争议。

强制执行三条建模规则：
1. **将条件（Condition）/ 终止（Termination）/ 救济（Remedy）拆分为独立守卫与转移**；绝不把交割先决条件与终止开关或违约救济混为一谈。
2. **提前声明硬不变量**：法律不变量（例如资金放款却未取得权属且无单方撤回路径；双方违约僵局）与经济不变量（违约/拖延成本低于履约成本）。
3. **划出人工商业判断区**：定价、风险偏好、分手费上限与保密边界保留在独立的人工决策清单中——不要把主观商业权衡硬编码为确定性失败。

### L3 — 声明式 JSON 状态机与对手锁死区验证

严格参照 `references/modeling_checklist.md`（以及 `examples/twitter_musk_2022/fsm_spec.json`），**只**编写声明式 JSON 规格文件。绝不从零手写广度优先遍历（BFS）循环或对手锁死区不动点计算。

运行确定性验证器：

```bash
python scripts/verify_contract_fsm.py --spec <fsm_spec.json> --mutate-guards
python scripts/verify_contract_fsm.py --spec <fsm_spec.json> --patch <patch.json> --json
python scripts/verify_contract_fsm.py --spec <fsm_spec.json> --strip-for-backtranslation --no-patch --output <stripped_fsm.json>
```

进入 L4 前必须通过以下强制验证门禁：
- **零建模死分支与护栏变异自检**：检查 `dead_transitions`（0 次触发的规则），修复守卫逻辑缺陷或移除不可达重复规则，直到每条已建模条款规则均能触发；同时核查 `--mutate-guards` 报告的 `vacuous_guards`（拆掉单个非骨架护栏后终局分布、锁死区与死锁数均无变化的条件），逐一区分“阶段隐含的良性冗余”与“上游漏建状态转移导致的摆设护栏”。
- **无上下文盲回译核对**：用 `--strip-for-backtranslation --no-patch` 剥离全部 `label`、元数据提示与 `risk_probes`，将纯形式化 JSON 交给**完全未接触过原合同的干净轻量 Subagent**，要求其严格按 `when`/`set`/`actor` 逻辑还原一份按条款号排列的《交易交割与解约规则白话清单》，再由主对话拿该清单与 `clean_baseline.txt` 逐条对账——凡出现原合同未约定的默认豁免/自动流转，或原合同关键但书（`除非`/`但`/`notwithstanding`/`subject to`）在回译中消失的，必须修正状态机后重跑。
- **逐一核查断链死锁**：每个仍有 `0` 条出边的活跃非终态，要么是真实的合同漏洞（“卡在交易中途既无法推进也无法退出”），要么是建模遗漏——必须对照合同原文分类核实。
- **审计对手锁死区**：识别 `adversary` 能强迫进入坏终局或死锁且 `self` 没有单方脱身路径的状态（绝不把对手方自愿让步算作脱身路径）。
- **消除误报**：在报告任何发现之前，对照合同原文逐字核验最短具体见证路径。
- **补丁回归门禁**：将拟议条款修订编码为 `patch`（`disable_ids` / `replace_transitions` / `add_transitions`）并重新运行 `verify_contract_fsm.py`。确认对手锁死状态与严重失控路径按预期下降，且新引入的死锁数为 `0`。

### L4 — 白话因果交付与报告门禁校验

撰写审查报告时，确保未读过原始合同的非技术决策者也能立即看懂每条风险机制并直接拿着改稿谈判：

1. **全路径与终局分布总览**：L1 静态摘要、总可达状态数、总终局路径数、对手锁死区占比，以及完整的终局结果分布表。
2. **按严重程度分组的四步因果链**（仅陈述客观事实；括号标注条款号）：
   - **触发情形**：启动该路径的客观事件。
   - **条款锁死机制**：按顺序逐条拆解条款链条，说明每个开关掌握在谁手里、为何表面看似存在的退路被堵死。
   - **法律与经济后果**：终局状态以及具体的资金或履约敞口。
   - **最小红线补丁**：明确区分**A 级文本补洞**（在不重定核心风险定价的前提下堵住起草漏洞）与**B 级商业重谈**（重新分配风险，并注明对手方可能的要价）。
3. **白话 Mermaid 流程图**：用纯自然语言标签画出生命周期主线与锁死红区。
4. **补丁回归对比**：对比改稿前后锁死状态数、失控路径数与断链死锁数的变化。
5. **人工商业判断区**：明确列出需要人类拍板的开放式商业决策。

运行交付门禁脚本并修复全部报错后再交付：

```bash
python scripts/lint_report.py --report <report.md>
```

在 `lint_report.py` 退出码为 `0` 之前禁止交付（零泄露的规则编号如 `R01`/`H1`、零 `snake_case` 或 `ALL_CAPS_ENUM` 标识符、零未展开缩略词如裸 `MAE`、零未翻译的法言法语或计算机术语如 `但书`/`吸引子`/`BFS`、零揣测主观意图的表述，且所有必需章节齐全）。

## 资源清单

- `scripts/extract_and_lint.py` — L1 文本抽取与静态校验器（支持 `.txt`、`.md`、`.htm/.html` 及 `.docx` 修订痕/批注）。
- `references/modeling_checklist.md` — 8 阶段全生命周期建模检查清单、常见对抗模式与 JSON 规格速查。
- `scripts/verify_contract_fsm.py` — L3 声明式全路径遍历、断链死锁检测、对手锁死区计算、护栏单点变异自检、去标签盲回译导出与补丁回归引擎。
- `scripts/lint_report.py` — L4 白话交付门禁校验器。
- `examples/twitter_musk_2022/fsm_spec.json` — 完整公开交易示例规格，复现 `239` 个状态 / `130` 条终局路径 / `88` 个锁死状态 / `40` 条严重失控路径 -> 补丁后降至 `0` / `0`。
