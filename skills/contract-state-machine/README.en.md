# Contract State Machine

[简体中文](README.md) | **English**

**Stop asking AI to guess contract risks from free-form text — turn complex deal agreements into executable state machines to exhaust every possible sequence of events, expose mid-deal deadlocks and counterparty lock-in traps, and verify your redline fixes before signing.**

![Formal Contract State Machine Verification — Twitter-Musk $44B Merger Case Study](./assets/demo_fsm_audit.gif)

## Why This Exists

When an M&A agreement, investment SPA/SHA, escrow arrangement, or repurchase contract goes through five rounds of redlines across multiple linked documents, two failures happen immediately:

1. **Nested clauses become exhausting to read linearly** — tracked Word edits, preamble carve-ins, and cross-references silently shift who bears personal liability.
2. **Human intuition cannot simulate every event order** — you only check scenarios you already thought of, while real deal disasters happen where two or three clauses collide (e.g., your first tranche goes out, a later condition stalls, and the contract leaves you with neither a path forward nor a way to unwind).

**Contract State Machine** turns formal verification ideas into a lightweight, zero-dependency agent skill: instead of letting an AI improvise generic bullet-point warnings, it separates deterministic checks from legal reasoning — cleaning Word redlines, enumerating every reachable deal path in Python, isolating states where the counterparty can unilaterally lock you in, and re-running the model after your proposed redlines to prove the trap actually drops to zero.

## Worked Case Study: Elon Musk × Twitter ($44B Merger Agreement)

Feed **only** the public April 25, 2022 SEC filing (zero post-signing news) into this skill from the buyer's perspective:

- **Runnable 1-minute verification**: [`examples/twitter_musk_2022/fsm_spec.json`](./examples/twitter_musk_2022/fsm_spec.json) reproduces `239` reachable states and `130` terminal outcomes (`32` normal closings, `88` states locked in the seller's control, `40` severe out-of-control paths) — and proves the proposed redlines cut lock-in and out-of-control paths to **`0`**.
- **Full zero-hindsight blind review report**: Read [`examples/twitter_musk_2022/sample_blind_report.md`](./examples/twitter_musk_2022/sample_blind_report.md), generated in a clean isolated run — independently surfacing Preamble personal binding across 8 core sections, the seller-only $1B termination switch, the ultra-high MAE threshold, personal non-disparagement backfiring into mutual-breach deadlocks, Delaware/New York split-forum stall, Tesla 20% LTV collateral squeeze, and even a real broken internal cross-reference (`Section 5.12`) in the signed SEC agreement.

```bash
# Reproduce the worked Twitter–Musk state machine + guard-mutation check in 1 second (Python 3.10+ stdlib only)
python scripts/verify_contract_fsm.py --spec examples/twitter_musk_2022/fsm_spec.json --mutate-guards

# Export a label-stripped JSON spec for zero-context blind roundtrip verification
python scripts/verify_contract_fsm.py --spec examples/twitter_musk_2022/fsm_spec.json --strip-for-backtranslation --no-patch

# Verify the sample blind report passes the plain-language delivery gate
python scripts/lint_report.py --report examples/twitter_musk_2022/sample_blind_report.md
```

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill contract-state-machine
```

Example prompt:

> *"Use contract-state-machine to review this investment SPA and SHA from the investor's perspective. Clean the Word tracked changes first, enumerate all closing/unwind paths, find any broken-chain deadlocks, and test minimal redline patches."*

---

## For AI Agents & Developers

- **Four-Layer Architecture (`L1 -> L4`)**:
  - `scripts/extract_and_lint.py` — L1 baseline extractor & static linter (`.docx` tracked `<w:del>` stripping, `<w:ins>` acceptance, `<w:comment>` extraction, `.htm/.txt/.md`, section indexing, broken cross-reference detection, money/ratio/date anchors, preamble & signature-block personal direct-binding scan).
  - `references/modeling_checklist.md` — L2 8-stage full-lifecycle checklist enforcing Condition / Termination / Remedy separation and an explicit Human Commercial Judgment Zone.
  - `scripts/verify_contract_fsm.py` — L3 declarative JSON FSM verifier (safe predicate evaluator with zero `eval()`, bounded BFS, complete terminal distribution table, broken-chain deadlock detector, backward fixed-point adversarial lock-in attractor, 0-hit dead-transition & rule fire/block coverage, single-guard mutation vacuity check via `--mutate-guards`, label-stripped export via `--strip-for-backtranslation` for blind roundtrip reconciliation, and inline/`--patch` regression diff).
  - `scripts/lint_report.py` — L4 plain-language delivery gate blocking leaked rule IDs, `snake_case`/`ALL_CAPS` tokens, unexpanded acronyms, untranslated jargon, and mind-reading phrasing.
- **Zero Dependencies & Tested**: Python 3.10+ standard library only. Run `python -m unittest discover -s tests -v` from the skill root.
- **Full Protocol**: See [`SKILL.md`](./SKILL.md) and [`examples/twitter_musk_2022/README.md`](./examples/twitter_musk_2022/README.md).

---

*Part of [AlphaMao_Skills](https://github.com/AlphaMao1/AlphaMao_Skills/blob/main/README.en.md) · More tools at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE).*
