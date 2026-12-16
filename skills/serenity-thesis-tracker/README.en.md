# Serenity Thesis Tracker

[简体中文](README.md) | **English**

**Turn Serenity (`@aleabitoreddit`) X threads inside PaiWork into structured company files, verifiable claims, supply-chain links, and recurring daily/weekly digests.**

> **Not using PaiWork?** Use the local, host-agnostic version **[`creator-research-tracker`](../creator-research-tracker/README.en.md)** instead — it works in Claude Code, Codex, Cursor, and Kiro for any creator across X, YouTube, podcasts, and newsletters.

## Why This Exists

Serenity's threads pack dense semiconductor, AI infrastructure, and supply-chain observations into fast-moving X posts. Reading them casually in a feed makes it almost impossible to remember how a specific supply-chain thesis evolved over months or which claims were actually verified later.

**Serenity Thesis Tracker** is built specifically for PaiWork's scheduled workspace tools so every post is broken into checkable claims and filed under the companies and supply-chain links they affect.

## What You Get

- **Daily & weekly structured digests** summarizing new posts without losing original context.
- **Persistent company & supply-chain ledgers** — tracks tickers, dependencies, and how views shift over time.
- **An open verification backlog** — turns social claims into concrete items to verify against filings and channel checks.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill serenity-thesis-tracker
```

---

## For AI Agents & Developers

- **Host Scope**: Tailored to PaiWork workspace tools and scheduled feeds; for host-agnostic local workflows, use [`creator-research-tracker`](../creator-research-tracker/README.en.md).
- **Claim-Level Extraction**: Splits raw threads into atomic verifiable claims, company mentions, and open verification queues.
- **Full Protocol**: See [`SKILL.md`](./SKILL.md), `references/`, `assets/`, and `scripts/`.

---

*Part of [AlphaMao_Skills](../../README.en.md) · More tools at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE).*
