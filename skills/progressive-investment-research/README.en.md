# Progressive Investment Research

[简体中文](README.md) | **English**

**Stop treating AI investment research as one-shot reports — maintain a rolling company & sector dossier that evolves as new filings and channel checks arrive.**

> **Source Code & Maintenance Note:** Full `SKILL.md`, scaffolding/validation scripts, and public fixture live in the standalone repo **[AlphaMao1/progressive-investment-research →](https://github.com/AlphaMao1/progressive-investment-research/blob/main/README.en.md)** (earlier Skill-only generation on light maintenance). If you want the evolved full workbench that syncs evolving research with live operating models, see **[research-studio](https://github.com/AlphaMao1/research-studio/blob/main/README.en.md)** ([Live Sandbox Demo](https://research-studio-856206696998.us-central1.run.app)).

## Why "Progressive"?

Most AI research workflows are one-shot: you ask for a company deep dive, get a long memo, and two weeks later when new earnings drop, the chat is buried and you start from zero.

Real fundamental investing is **rolling and cumulative**. **Progressive Investment Research** gives your AI agent a clean local Markdown workspace (`dossier/`) so every new filing, call note, or channel check updates your existing view instead of creating another orphan report.

## What You Get

- **Pick up right where you left off** — `current-synthesis.md` always gives a one-page snapshot of what you believe today, what you know, where evidence conflicts, and what to check next.
- **Full trail of how your view evolved** — every substantive update records *why* your judgment shifted in `update-log.md`.
- **Explicit open questions & falsifiers** — unanswered debates and thesis-breakers stay front and center in `open-questions.md` instead of getting lost in old chats.

## Quick Install

Install directly into Claude Code, Codex, Cursor, or Kiro:

```bash
npx skills add AlphaMao1/progressive-investment-research
```

Example prompt:

> *"Initialize a research dossier for [company / sector], absorb these filings and notes into our Current Model, and list our biggest open questions and falsifiers."*

---

## For AI Agents & Developers

- **Standalone Repository**: [`AlphaMao1/progressive-investment-research`](https://github.com/AlphaMao1/progressive-investment-research/blob/main/README.en.md)
- **Built-in CLI**: Zero-dependency Python scripts (`scripts/scaffold_dossier.py` & `scripts/validate_dossier.py`) + public example fixture (`fixtures/ai-industry-chain-mini/`).

---

*Part of [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.en.md) & [AlphaMao_Skills](../../README.en.md) · [MIT License](../../LICENSE).*
