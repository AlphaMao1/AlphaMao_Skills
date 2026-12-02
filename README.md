# AlphaMao Skills

**English** | [简体中文](README.zh-CN.md)

**Production-grade `SKILL.md` agent workflows for Claude Code, Codex, and Open Agent Skills hosts — covering creator research tracking, structured thinking tools, UI showreel production, and personal study systems.**

MIT License · Standard `SKILL.md` Format · Zero-Magic Local Workflows

> **Looking for financial & investment research workflows?** All canonical fundamental research systems now live in **[investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab)** and dedicated standalone repositories (pointer stubs remain in `skills/` so existing links never break).

---

## Active Skills (`skills/`)

| Skill | What It Solves | Compatible Hosts | Path |
| :--- | :--- | :--- | :--- |
| **Creator Research Tracker** | Converts recurring X/Twitter, YouTube, newsletter, and podcast updates into auditable incremental research leads and dossiers | Claude Code · Codex · Antigravity | [`skills/creator-research-tracker/`](./skills/creator-research-tracker/) |
| **Intuition Pumps** | Routes, teaches, and applies Daniel Dennett's 77 thinking tools for stuck reasoning, argument audits, and conceptual clarity | Any `SKILL.md` host | [`skills/intuition-pumps/`](./skills/intuition-pumps/) |
| **UI Showreel Forge** | Turns UI screenshots into style-consistent chained keyframes and camera scripts for AI image-to-video models (Kling / Omni) | Claude Code · Codex | [`skills/ui-showreel-forge/`](./skills/ui-showreel-forge/) |
| **Notion Course Pack Init** | Initializes books, lectures, or paper sets into an 8-page Notion learning workspace with verifiable progress tracking | Codex · Claude Code · ChatGPT | [`skills/notion-course-pack-init/`](./skills/notion-course-pack-init/) |
| **Stanford Vibe Coding Course** | Structured curriculum navigator and assignment evaluator for Stanford CS146S (*The Modern Software Developer*) | Claude Code · Codex | [`skills/stanford-vibe-coding-course/`](./skills/stanford-vibe-coding-course/) |
| **Pick Movie Theater** | Recommends cinemas, auditorium formats (IMAX / Dolby / CINITY / LED), and seating zones grounded in live showtime evidence | Claude Code · Codex | [`skills/pick-movie-theater/`](./skills/pick-movie-theater/) |
| **Serenity Thesis Tracker** | Structures recurring social thesis streams into verifiable claim ledgers, supply-chain notes, and company review logs | PaiWork / Agent hosts | [`skills/serenity-thesis-tracker/`](./skills/serenity-thesis-tracker/) |

---

## Relocated Financial & Investment Research Skills

To enforce a **Single Canonical Source** across public repositories without duplicating code, four investment-research skills moved to dedicated finance repositories (local pointer stubs remain here for backward compatibility):

| Skill | New Canonical Home | Stub Path |
| :--- | :--- | :--- |
| **Technology Mapping** | [AlphaMao1/AlphaMao-technology-mapping](https://github.com/AlphaMao1/AlphaMao-technology-mapping) | [`skills/technology-mapping/`](./skills/technology-mapping/) |
| **Progressive Investment Research** | [AlphaMao1/progressive-investment-research](https://github.com/AlphaMao1/progressive-investment-research) | [`skills/progressive-investment-research/`](./skills/progressive-investment-research/) |
| **Market Sizing** | [investment-ai-lab/modules/market-sizing](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing) | [`skills/market-sizing/`](./skills/market-sizing/) |
| **Position Thesis Monitor** | [investment-ai-lab/modules/position-thesis-monitor](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor) | [`skills/position-thesis-monitor/`](./skills/position-thesis-monitor/) |

---

## Quick Install

### Option 1: Install via `npx skills` (`skills.sh`)

```bash
# Install a specific skill
npx skills add AlphaMao1/AlphaMao_Skills --skill creator-research-tracker
npx skills add AlphaMao1/AlphaMao_Skills --skill intuition-pumps
npx skills add AlphaMao1/AlphaMao_Skills --skill ui-showreel-forge
```

### Option 2: Direct Clone

```bash
git clone https://github.com/AlphaMao1/AlphaMao_Skills.git
```

Copy any folder under `skills/<skill-name>` into your agent's skills directory (e.g., `.claude/skills/`, `.codex/skills/`, or `.agents/skills/`).

---

## Design Principles & FAQ

| Dimension | Generic Prompt Collections | AlphaMao Skills (`SKILL.md`) |
| :--- | :--- | :--- |
| **Execution Model** | Single static prompt snippets | Multi-step protocols with explicit scripts, schemas, fixtures, and verification gates |
| **Determinism** | LLM guesses data, math, and state | Deterministic scripts handle parsing, validation, and state; LLM handles judgment |
| **Portability** | Locked to one UI | Open `SKILL.md` standard compatible with Claude Code, Codex, Antigravity, and Cursor |

### Frequently Asked Questions

- **Which AI coding agents support these skills?** Any agent host implementing the `SKILL.md` convention (Claude Code, OpenAI Codex, Antigravity, Cursor, and `npx skills`).
- **Are these skills free and open source?** Yes — all skills in this repository are released under the [MIT License](LICENSE).
- **Where are the fundamental equity research and DCF tools?** See [AlphaMao1/investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab) for the curated financial AI portfolio and modules.
