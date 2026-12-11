# L2 Full-Lifecycle Contract Modeling Checklist & Spec Quick-Reference

Before writing any FSM spec, walk through **all 8 lifecycle stages**. Every stage must be modeled into transitions OR explicitly recorded as `N/A` with a 1-line reason so the review cannot cherry-pick a single obvious clause.

## 1. Eight-Stage Full-Lifecycle Coverage

| # | Lifecycle Stage | Clauses to Extract & Check |
| :-: | :--- | :--- |
| 1 | **Subject & Direct-Binding Boundary** | Preamble, signature block, personal guarantors, actual controller / founder joint liability (`连带责任` / `solely for purposes of Sections ...`), SPV shell isolation vs personal carve-ins. |
| 2 | **Competing Proposals, Exclusivity & Pre-emption** | No-shop, fiduciary-out, superior proposal match rights, ROFR / ROFO, drag-along / tag-along, break-up & tail-fee thresholds (time window + percentage trigger). |
| 3 | **Governance Approvals & Regulatory Clearance** | Stockholder / board / LPAC votes, antitrust / foreign-investment / state-owned asset approvals, automatic drop-dead extensions, filing-fee allocation, final injunction exits. |
| 4 | **Interim Covenants, Info Rights & Public Statements** | Ordinary-course covenants, access/audit limits, non-disparagement / confidentiality / public-announcement rules, notice & cure periods (e.g., 30-day cure). |
| 5 | **Financing, Escrow, Margin / LTV & Payment Flow** | Debt/equity commitment letters, "financing is not a condition" clauses, margin loan-to-value (LTV) collateral top-up triggers, escrow release switches, installment milestones. |
| 6 | **Closing Conditions & MAE / Carve-out Thresholds** | Bring-down accuracy standards, sub-MAE deviations that cannot block closing, MAE carve-outs (industry, macro market, stock price, buyer identity/statements). |
| 7 | **Termination Rights, Bars & Drop-Dead Clocks** | Exclusive holder of each termination switch, material-breach bars stripping termination eligibility, drop-dead date vs automatic freeze during litigation. |
| 8 | **Remedies, Caps & Split-Forum Enforcement** | Specific performance vs liquidated damages / reverse break-up fee, liability caps, redemption/repurchase triggers, split governing law/courts (e.g., Delaware vs New York), statutory execution blockers (asset freeze, corporate capital-reduction procedure, third-party registry). |

## 2. Three-Rights Separation & Invariants

Extract every operative commitment into:
`Clause | Guard & Carve-outs -> Action (Actor) -> Next State | Deadline`

1. **Separate Three Distinct Powers** (never collapse them into one transition):
   - **Condition**: What must hold before payment, share transfer, or closing becomes due.
   - **Termination**: Who holds the unilateral switch to walk away, under what bar/notice/clock.
   - **Remedy**: What happens upon non-performance (specific performance, liquidated damages, repurchase, escrow forfeiture).
2. **Declare Hard Invariants Before Modeling**:
   - **Legal invariants**: e.g., cash released without title and without unilateral unwind; mutual-breach limbo; unwaivable statutory block with no fallback remedy.
   - **Economic invariants**: e.g., cost of breach or stall is lower than cost of performance; uncapped exposure under a supposedly capped deal.
3. **Reserve an Explicit Human Commercial Judgment Zone**:
   - Keep valuation/pricing tradeoffs, risk-appetite choices, acceptable fee size, and confidentiality boundaries out of hard-coded `bad_outcomes`; list them explicitly for human sign-off.

## 3. Common Adversarial Moves to Model Explicitly

Free-form reading assumes good-faith sequential execution. Explicitly add legal-but-adversarial moves not closed by the contract text:

| Pattern | Adversarial Mechanism | Typical FSM Signature |
| :--- | :--- | :--- |
| **Asymmetric Switch + Clock Freeze** | Only adversary can elect break-up fee; suing freezes drop-dead date indefinitely. | Adversary controls litigation edge into forced performance; `self` has no escape. |
| **Personal Carve-In Backfire** | Minor covenant breach (e.g., public remark) by directly bound individual triggers material-breach bar. | `self` loses termination right -> `MUTUAL_BREACH_LIMBO` or forced close. |
| **Silent Deadline / Infinite Stall** | Crucial obligation (registration, escrow release, consent) has no hard deadline or consequence. | Active state with self-loop or 0 outgoing `self` escape (broken-chain deadlock). |
| **Form Over Substance** | Adversary delivers formal certificate/notice while violating substantive obligation below MAE bar. | Advances phase without triggering `self` termination right. |
| **Non-Signatory Third-Party Holdout** | Closing/unwind requires non-signatory bank, regulator, minority shareholder, or registry. | `external` edge leads to stalled limbo or unenforceable remedy. |
| **Split-Forum Deadlock** | Merger/SPA sits in Court A while financing/guarantee sits exclusively in Court B. | `SPLIT_FORUM_STALL` terminal where neither court can issue a single complete order. |
| **Cross-Document Effectiveness Gap** | Main SPA takes effect before ancillary guarantee/pledge/escrow agreement or vice versa. | Cash/title moves while security/unwind right is inactive. |

## 4. Declarative JSON Spec Quick-Reference (`scripts/verify_contract_fsm.py`)

Write ONLY a clean declarative JSON spec (no Python BFS boilerplate):

```json
{
  "meta": { "title": "Deal Name", "perspective": "Buyer", "adversary": "Seller" },
  "initial_state": { "phase": "SIGNED", "outcome": "ACTIVE" },
  "bad_outcomes": ["FORCED_CLOSE", "LIMBO"],
  "outcome_labels": {
    "CLOSED": "Normal closing",
    "FORCED_CLOSE": "Forced closing at full price",
    "LIMBO": "Mutual-breach deadlock"
  },
  "transitions": [
    {
      "id": "R01",
      "clause": "Sec 8.1(d)",
      "label": "Plain-language action shown in shortest witness paths",
      "actor": "self | adversary | external",
      "when": { "phase": "SIGNED", "status": { "ne": "BREACHED" } },
      "set": { "phase": "TERMINAL", "outcome": "CLOSED" }
    }
  ],
  "risk_probes": [
    { "id": "P01", "label": "Risk description", "clause": "Sec 9.9", "scope": "all | terminal", "when": { "outcome": "FORCED_CLOSE" } }
  ],
  "patch": {
    "description": "What the proposed redline fixes",
    "disable_ids": ["R02"],
    "replace_transitions": [],
    "add_transitions": []
  }
}
```

**Supported `when` operators** (all safe, zero `eval()`):
- Field shorthand: `{"field": "VAL"}` (exact match) or `{"field": {"ne": "VAL"}}`, `{"field": {"in": ["A", "B"]}}`, `{"field": {"not_in": ["X"]}}`, numeric `lt` / `lte` / `gt` / `gte`.
- Logical combinators: `{"and": [...]}`, `{"or": [...]}`, `{"not": {...}}`.
- Active states with `outcome == "ACTIVE"` and `0` matching transitions are automatically flagged as **structural broken-chain deadlocks**.
- **Adversary lock-in semantics**: a state enters the lock-in zone if it is already a bad terminal/deadlock, if *all* outgoing edges stay in the lock-in zone, or if `adversary` has a move into the lock-in zone while `self` has no unilateral escape (`external` moves alone do not rescue `self` against an adversary force).
- **Guard mutation self-check (`--mutate-guards`)**: removes each non-skeleton guard conjunct (`phase` and `outcome` skipped) one at a time and re-runs BFS. Any guard whose removal changes `0` terminal outcomes, `0` lock-in states, and `0` deadlocks is reported under `vacuous_guards`—verify whether it is benign phase-implied redundancy or a missing upstream state transition that turned a real contractual safeguard into a no-op.
- **Blind roundtrip back-translation (`--strip-for-backtranslation --no-patch`)**: strips all prose `label`s, `meta` hints, and `risk_probes` so a zero-context subagent that has never seen the contract must reconstruct plain-language rules purely from `initial_state`, `actor`, `when`, and `set`. Reconcile that list against `clean_baseline.txt` to catch silently dropped exceptions (`unless` / `subject to` / `notwithstanding`) or hallucinated default waivers.
