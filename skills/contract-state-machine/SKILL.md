---
name: contract-state-machine
description: "用确定性静态校验与形式化状态机穷举审查复杂交易合同（并购、投融资 SPA/SHA、对赌回购、担保质押、长周期商事协议）：自动清洗 Word 增删痕与批注、抽取全生命周期三权状态模型、通过确定性脚本穷举全路径与对手锁死区、执行改稿补丁前后回归并用交付门禁输出零代码黑话的因果链报告。不用于简单错别字校对、通用法条问答或无博弈结构的模板填空。Use when asked to formally verify or adversarially review complex contracts via state-machine analysis."
---

# Contract State Machine

Free-form reading only catches failure modes you already thought to check. Shift static checks, exhaustive interleaving traversal, adversarial lock-in computation, and delivery linting into deterministic Python scripts; reserve your reasoning for accurate clause modeling and plain-language causal synthesis.

## Pre-Flight

Confirm two inputs before starting:
1. **Target contract file(s)** (`.docx`, `.txt`, `.md`, `.htm`/`.html`) and exact review baseline.
2. **Perspective (`self` vs `adversary`)** — e.g., Buyer vs Seller, Investor vs Founder/Company.

Never invent missing facts or alter the baseline silently.

## Workflow (L1 -> L4)

### L1 — Static Baseline Extraction & Deterministic Lint

Run `scripts/extract_and_lint.py` on every input contract file first (stdlib only, handles `.docx` Word `<w:del>` stripping, `<w:ins>` acceptance, and `<w:comment>` extraction):

```bash
python scripts/extract_and_lint.py <contract_file> --dump-text <clean_baseline.txt>
python scripts/extract_and_lint.py <contract_file> --json
```

Record and verify before reading further:
- Tracked insertions/deletions and comments (if `.docx`); confirm baseline text matches intended version.
- Section index, broken internal cross-references (separating genuine broken numbers from external statutory citations), unfilled placeholders (`[●]`, `TBD`, `____`), and money/ratio/date arithmetic consistency.
- Preamble and signature-block **personal direct-binding cues** (e.g., actual controller/founder joint liability, `solely for purposes of Sections ...` carve-ins piercing an SPV shield).

### L2 — Full-Lifecycle Three-Rights IR & Invariants

Read `references/modeling_checklist.md` and extract the clean baseline across **all 8 lifecycle stages** (subject direct-binding, competing proposals/pre-emption, approvals/votes, interim covenants & public statements, financing/escrow/margin-LTV, closing conditions & MAE thresholds, termination rights & material-breach bars, remedies & split-forum enforcement). Mark unused stages explicitly as `N/A` with a 1-line reason — never cherry-pick a single known dispute.

Enforce three modeling rules:
1. **Separate Condition / Termination / Remedy** into distinct guards and transitions; never merge a closing condition with a termination switch or remedy.
2. **State hard invariants upfront**: legal invariants (e.g., funds released without title or unilateral unwind; mutual-breach limbo) and economic invariants (breach/stall cheaper than performance).
3. **Carve out the Human Commercial Judgment Zone**: pricing, risk appetite, fee caps, and confidentiality boundaries stay in a dedicated human decision list — do not hard-code subjective business tradeoffs as deterministic failures.

### L3 — Declarative JSON FSM & Adversarial Attractor Verification

Write **only** a declarative JSON spec following `references/modeling_checklist.md` (and `examples/twitter_musk_2022/fsm_spec.json`). Never hand-code BFS loops or attractor fixed points from scratch.

Run the deterministic verifier:

```bash
python scripts/verify_contract_fsm.py --spec <fsm_spec.json>
python scripts/verify_contract_fsm.py --spec <fsm_spec.json> --patch <patch.json> --json
```

Mandatory verification gates before moving to L4:
- **Zero modeling dead branches**: inspect `dead_transitions` (0-hit rules); fix guard bugs or remove unreachable duplicate rules until every modeled clause rule fires.
- **Inspect broken-chain deadlocks**: every active non-terminal state with `0` outgoing transitions is either a genuine contract gap ("stuck mid-transaction with no forward or exit path") or a modeling omission — classify and verify against contract text.
- **Audit the adversary lock-in zone**: states where `adversary` can force a bad terminal or deadlock and `self` has no unilateral escape (never count adversary voluntary concession as an escape).
- **Eliminate false positives**: verify shortest concrete witness paths against exact contract wording before reporting any finding.
- **Patch regression gate**: encode proposed clause fixes into `patch` (`disable_ids` / `replace_transitions` / `add_transitions`) and re-run `verify_contract_fsm.py`. Confirm adversary lock-in states and severe out-of-control paths drop as intended with `0` newly introduced deadlocks.

### L4 — Plain-Language Causal Delivery & Report Lint Gate

Write the review report so a non-technical decision-maker who has not read the raw contract can grasp every mechanism and negotiate redlines immediately:

1. **Full-Path & Outcome Distribution Overview**: L1 static summary, total reachable states, total terminal paths, adversary lock-in share, and complete terminal outcome distribution table.
2. **Severity-Grouped 4-Step Causal Chains** (objective facts only; cite clause numbers in parentheses):
   - **Trigger**: objective event that initiates the path.
   - **Clause Lock-In Mechanism**: sequential clause-by-clause chain explaining who holds each switch and why apparent exits are blocked.
   - **Legal & Economic Consequence**: terminal state and concrete financial/performance exposure.
   - **Minimal Redline Patch**: separate **Tier-A Textual Plug** (closes drafting hole without repricing core risk) vs **Tier-B Commercial Renegotiation** (reallocates risk; note likely counterparty ask).
3. **Plain-Language Mermaid Flow Diagram**: lifecycle mainline + lock-in red zones using natural-language labels only.
4. **Patch Regression Comparison**: before-vs-after counts of lock-in states, out-of-control paths, and broken-chain deadlocks.
5. **Human Commercial Judgment Zone**: explicit open business decisions requiring human sign-off.

Run the delivery lint gate and fix every reported error before delivering:

```bash
python scripts/lint_report.py --report <report.md>
```

Delivery is blocked until `lint_report.py` exits `0` (zero leaked rule IDs like `R01`/`H1`, zero `snake_case` or `ALL_CAPS_ENUM` tokens, zero unexpanded acronyms like bare `MAE`, zero untranslated legal/CS jargon like `但书`/`吸引子`/`BFS`, zero mind-reading phrasing, and all required sections present).

## Resources

- `scripts/extract_and_lint.py` — L1 extractor & static linter (`.txt`, `.md`, `.htm/.html`, `.docx` redlines/comments).
- `references/modeling_checklist.md` — 8-stage lifecycle checklist, adversarial patterns, and JSON spec reference.
- `scripts/verify_contract_fsm.py` — L3 declarative BFS, broken-chain deadlock, adversarial attractor, and patch regression engine.
- `scripts/lint_report.py` — L4 plain-language delivery gate.
- `examples/twitter_musk_2022/fsm_spec.json` — Complete worked public-deal spec reproducing `239` states / `130` terminals / `88` lock-in / `40` severe paths -> `0` / `0` after patch.
