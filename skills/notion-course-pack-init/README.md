# Notion Course Pack Init

**English** | [简体中文](README.zh-CN.md)

**Stop losing your place every time you open a new chat — turn any book, course, paper pack, or transcript collection into a structured Notion workspace built for multi-week study.**

## Why This Exists

Asking an AI to "teach me this book" works great for one evening — and falls apart on day three. Once you start a new chat, your progress, weak spots, and reading notes are scattered or forgotten, and the AI starts guessing what chapter you're on.

**Notion Course Pack Init** reads your full source material first and builds a clean, persistent 8-page learning workspace inside Notion so every future study session picks up right where you left off.

## What You Get

- **A structured 8-page Notion workspace** — cleanly separates your Course Home, Course Map, Learning Profile & Progress, Sources, Study Sessions, and Notes Inbox.
- **No made-up chapter outlines** — maps your actual book, papers, or transcripts before building your study plan.
- **Verified before handoff** — checks that every created Notion page and relation actually exists and reads back cleanly before your first lesson begins.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill notion-course-pack-init
```

Example prompt:

> *"Turn these course PDFs and transcripts into a Notion Course Pack so we can study two sessions a week without losing track of what I've mastered."*

---

## For AI Agents & Developers

- **8-Page Separation of Concerns**: Course Home, Runtime Snapshot, Course Map, State & Profile, Sources & Coverage, Sessions, Notes Inbox, and Maintenance.
- **Read-Back Verification Gate**: Re-reads created Notion pages and validates structural integrity via helpers in `scripts/`.
- **Full Protocol**: See [`SKILL.md`](./SKILL.md), `references/`, `assets/`, and `scripts/`.

---

*Part of [AlphaMao_Skills](../../README.md) · More tools at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE).*
