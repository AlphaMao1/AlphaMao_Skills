# Serenity Thesis Tracker

**English** | [简体中文](README.zh-CN.md)

Structure Serenity (`@aleabitoreddit`) X posts into verifiable investment claims, supply-chain links, company files, and recurring daily/weekly reviews (PaiWork-adapted edition).

## Design Guardrails

- **Claim-Level Auditability**: Breaks social threads into atomic claims, tickers, and supply-chain hypotheses rather than copying raw commentary.
- **Clear Host Boundary**: Built specifically for PaiWork's workspace tools and data feeds; for a host-agnostic local version, see [`creator-research-tracker`](../creator-research-tracker/).
- **Continuous Backlog**: Maintains persistent company dossiers and open verification queues across days and weeks.

## What It Does

- Collects and categorizes Serenity's posts into daily intake and weekly synthesis reports.
- Maps company mentions, supply-chain dependencies, and thesis shifts into structured markdown ledgers.
- Supports scheduled recurring intake inside PaiWork environments.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill serenity-thesis-tracker
```

Full execution rules and schemas live in [`SKILL.md`](./SKILL.md).

---

*Part of [AlphaMao_Skills](../../README.md) · More workflows at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](../../LICENSE).*
