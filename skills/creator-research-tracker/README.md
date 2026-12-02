# Creator Research Tracker

**English** | [简体中文](README.zh-CN.md)

**Follow high-signal creators on X, YouTube, podcasts, and newsletters without drowning in feeds — turn their updates into clean digests and verifiable research leads.**

## Why This Exists

If you follow sharp analysts, engineers, or founders on X, YouTube, or Substack, the real bottleneck isn't finding them — it's keeping up consistently and remembering *what actually matters* two weeks later.

Scrolling feeds mixes noise with signal, auto-translated X snippets mangle technical nuance, and copying a creator's opinion straight into your own notes blurs the line between *what they think* and *what you actually believe*.

## What You Get

- **Clean daily/weekly digests** (`archive/creator-daily/<source>/<date>.md`) that filter out noise and keep links back to original posts or timestamps.
- **Actionable research leads, not blind conviction** — separates a creator's commentary from your own view, routing material clues into `source-leads-index.md`, `companies/`, and `open-questions.md` for you to verify.
- **Ready-to-run examples & transcript tools** — includes sample creator configs (Serenity, RihardJarc) and YouTube transcript helper scripts.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill creator-research-tracker
```

Example prompt:

> *"Track the latest X posts and YouTube talks from [Creator], generate a clean digest, and list which claims are worth verifying against our company notes."*

---

## For AI Agents & Developers

- **Source Authenticity Rules**: Rejects X UI auto-translations, unexpanded search snippets, and mirror scrapes; works locally via Chrome session, local bridge, or user exports (no PaiWork dependency).
- **Separation of Commentary vs. Belief**: Creator updates write to daily digests and lead queues — never silently overwriting your `Current Model`.
- **Full Protocol**: See [`SKILL.md`](./SKILL.md), `references/`, `fixtures/`, and `scripts/` for complete schemas and YouTube transcript helpers.

---

*Part of [AlphaMao_Skills](../../README.md) · More tools at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE).*
