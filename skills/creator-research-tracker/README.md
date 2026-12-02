# Creator Research Tracker

**English** | [简体中文](README.zh-CN.md)

Turn recurring X/Twitter, YouTube, newsletter, and podcast creator updates into auditable, incremental investment-research workspace dossiers.

## Design Guardrails

- **Source Authenticity First**: Blocks X UI auto-translations, search snippets, public mirror scraps, and unexpanded threads from polluting research facts.
- **Separation of Commentary vs. Belief**: Creator opinions enter daily reports and source leads — never directly overwriting your `Current Model`.
- **Local & Host-Agnostic**: Works in Claude Code, Codex, Cursor, and Antigravity without PaiWork-specific dependencies (uses Chrome session, local bridge, or user exports).

## What It Does

- Generates structured daily digests under `archive/creator-daily/<source>/<date>.md`.
- Scores materiality and routes validated items into `source-leads-index.md`, `companies/`, `modules/`, and `open-questions.md`.
- Ships with built-in creator examples (Serenity, RihardJarc) and YouTube transcript helpers under `scripts/`.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill creator-research-tracker
```

Full execution rules and schemas live in [`SKILL.md`](./SKILL.md).

---

*Part of [AlphaMao_Skills](../../README.md) · More workflows at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](../../LICENSE).*
