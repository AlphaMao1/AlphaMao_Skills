# Notion Course Pack Init

**English** | [简体中文](README.zh-CN.md)

Initialize a book, university course, paper set, or transcript collection into a verifiable 8-page Notion learning workspace built for multi-session study.

## Design Guardrails

- **Full Source Read Before Planning**: Reads and maps the complete source corpus before calibrating learner routes — never fabricating chapter outlines.
- **8-Page Separation of Concerns**: Splits Course Home, Runtime Snapshot, Course Map, State & Profile, Sources & Coverage, Sessions, Notes Inbox, and Maintenance cleanly.
- **Read-Back Verification Gate**: Re-reads created Notion pages and validates structural integrity before handing off daily teaching loops.

## What It Does

- Bootstraps Notion connectivity and creates a reusable 8-page Course Pack workspace.
- Tracks verified session progress, mastered concepts, and open review items persistently in Notion.
- Includes validation helpers under `scripts/` and CI workflow verification.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill notion-course-pack-init
```

Full execution rules and schemas live in [`SKILL.md`](./SKILL.md).

---

*Part of [AlphaMao_Skills](../../README.md) · More workflows at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](../../LICENSE).*
