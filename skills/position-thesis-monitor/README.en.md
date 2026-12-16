# Position Thesis Monitor

[简体中文](README.md) | **English**

**Keep live holdings anchored to why you actually bought them — check incoming filings, news, and daily price moves against your original buy thesis and falsifiers.**

> **Source Code Location:** To avoid duplicate copies across repos, the full `SKILL.md`, Python CLI (`scripts/ptm.py`), and tests live in **[investment-ai-lab/modules/position-thesis-monitor →](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor)**. You can install it directly below.

## Why This Exists

Once you own a stock, daily price swings and endless headlines quickly drown out your original reasoning. Six months in, it's easy to rationalize away a broken thesis — or panic-sell on noise that never actually touched the fundamentals.

**Position Thesis Monitor** separates routine daily screening from deep research: it feeds company filings, earnings transcripts, news, and daily market prices into one unified timeline, evaluates them strictly against your written investment thesis and risk triggers, and only escalates real divergences or material new evidence into focused research tasks.

## What You Get

- **Unified filings + market price flow** — stops treating news and stock action as separate worlds; highlights when price moves sharply without matching fundamental news (or vice versa).
- **Clear split between code and judgment** — Python handles source archiving, return/drawdown/MA/volume calculations, risk rules, and SQLite state; AI classifies relevance, direction, and thesis impact before surfacing tasks for deep review.
- **Built-in offline simulation & replay** — test the full monitoring workflow against historical or sample events before connecting live sources.

## Quick Install

Install directly into Claude Code, Codex, Cursor, or Kiro:

```bash
npx skills add AlphaMao1/investment-ai-lab --skill position-thesis-monitor
```

Example prompt:

> *"Set up a position monitoring plan for [Ticker] with my core buy thesis, key falsifiers, and primary sources, then run a daily review against this week's filings and price moves."*

---

## For AI Agents & Developers

- **Canonical Repository**: [`AlphaMao1/investment-ai-lab/modules/position-thesis-monitor`](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor)
- **Runtime**: Python 3.11+ stdlib CLI (`scripts/ptm.py`: `plan`, `capture`, `ingest`, `run`, `cycle`, `status`, `day`, `claim`/`complete`) + TypeSafe Jev classification + host Agent deep-review loop. Alerts only — never places trades automatically.

---

*Part of [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.en.md) & [AlphaMao_Skills](../../README.en.md) · [MIT License](../../LICENSE).*
