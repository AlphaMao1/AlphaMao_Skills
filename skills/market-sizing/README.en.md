# Market Sizing

[简体中文](README.md) | **English**

**Build an adjustable, formula-driven Excel TAM/SAM/SOM market sizing model where every assumption is traceable — no hardcoded guesses, no false precision.**

> **Source Code Location:** To avoid maintaining duplicate scripts across repos, the full `SKILL.md`, Python workbook builder, and QA validator live in **[investment-ai-lab/modules/market-sizing →](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing)**. You can install it directly from the command below without extra hops.

<p>
  <a href="https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing"><img src="https://raw.githubusercontent.com/AlphaMao1/investment-ai-lab/main/showcase/exhibit_04_market_sizing.png" alt="Market Sizing Formula-First Excel Overview" width="100%"></a>
</p>

## Why This Exists

Estimating a market size (TAM/SAM/SOM) isn't conceptually hard — it's structured Fermi decomposition. The real pain is everything around it:

1. Data is scattered across filings, white papers, and public databases.
2. Once you build version 1, changing a single assumption breaks formulas or leaves stale hardcoded numbers behind.
3. In a meeting, someone asks *"where did that 20% penetration number come from?"* and you have to reconstruct the entire trail from scratch.

**Market Sizing** doesn't pretend to calculate a magically exact number — markets are inherently uncertain. Instead, it turns the entire sizing workflow into a clean, transparent, adjustable **Excel workbook + decision memo** that anyone on your team can stress-test and audit.

## What You Get

- **Clear market boundaries before any math** — locks product scope, geography, buyer segment, time period, and units first so you never mix incompatible scopes into one number.
- **Formula-first Excel workbook (`核心结论` on Sheet 1)** — Sheet 1 gives a clean executive overview of annual TAM/SAM/SOM and market breakdown, powered 100% by live Excel formulas so changing any driver updates the entire model.
- **Traceable sources & assumption ledger** — every number links back to a source card and every rate/share/penetration assumption explains its reasoning (no bare uncontextualized `5%` guesses).
- **Cross-checks & deterministic scenarios** — pairs your primary model (Bottom-up / Top-down / Substitution / Value-chain / Value-based) with a sanity side check and explicit Bear/Base/Bull sensitivity tables instead of black-box Monte Carlo.

## Quick Install

Install directly into Claude Code, Codex, Cursor, or Kiro:

```bash
npx skills add AlphaMao1/investment-ai-lab --skill market-sizing
```

Example prompt:

> *"Build a 2025–2030 TAM/SAM/SOM Excel model for China's commercial pet cat food market using both bottom-up (cat population × annual spend) and top-down cross-checks, with full source cards and sensitivity scenarios."*

---

## For AI Agents & Developers

- **Canonical Repository**: [`AlphaMao1/investment-ai-lab/modules/market-sizing`](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing)
- **Built-in Tooling**: `scripts/report_generator.py` (formula-first Excel generator), `scripts/workbook_qa.py` (broken-formula & hardcoded-value QA checker), and `references/` (Fermi patterns, industry templates, data source tiers).

---

*Part of [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.en.md) & [AlphaMao_Skills](../../README.en.md) · [MIT License](../../LICENSE).*
