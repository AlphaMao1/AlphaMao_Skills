<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner_light.png">
  <img alt="AlphaMao Skills" src="./assets/banner_light.png" width="100%">
</picture>

**English** | [简体中文](README.zh-CN.md)

Production-grade `SKILL.md` agent workflows for Claude Code, Codex, Antigravity, and open agent hosts — covering creator research tracking, structured thinking tools, UI showreel pipelines, and persistent study workspaces.

**Core Design Guardrails**
- **Workflow Protocol Over Prompt Snippets**: Every skill defines clear scope boundaries, progressive reference disclosure, and concrete deliverables — never one-shot generic prompts.
- **Deterministic Computation Boundary**: Parsing, validation, transcript fetching, and state scaffolding run in deterministic local scripts; the LLM focuses on synthesis and judgment.
- **Single Canonical Source**: General-purpose skills live here; canonical financial research systems live in **[investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab)** and standalone repositories (backward-compatible stubs remain under `skills/`).

---

### Workflow Map

```mermaid
flowchart LR
    subgraph RT["1. Information & Thinking"]
      CRT["creator-research-tracker<br/>X / YouTube / Newsletter Dossier Intake"]
      IP["intuition-pumps<br/>77 Dennett Thinking Tools"]
      STT["serenity-thesis-tracker<br/>PaiWork Thesis & Claim Ledger"]
    end
    subgraph SK["2. Study & Knowledge Systems"]
      NCP["notion-course-pack-init<br/>8-Page Notion Learning Workspace"]
      SVC["stanford-vibe-coding-course<br/>Stanford CS146S Study System"]
    end
    subgraph MU["3. Media & Decision Utilities"]
      USF["ui-showreel-forge<br/>Chained-Keyframe UI Showreel Director"]
      PMT["pick-movie-theater<br/>Evidence-Based Cinema & Format Picker"]
    end
    FIN["investment-ai-lab<br/>Canonical Financial AI Portfolio ->"]

    RT -. "Finance Workflows" .-> FIN
```

---

### 1. Active Skills (`skills/`)

| Skill | What It Solves | Deterministic / Anti-Hallucination Mechanism | Docs & Path |
| :--- | :--- | :--- | :--- |
| **Creator Research Tracker** | Converts recurring X/Twitter, YouTube, newsletter, and podcast updates into auditable incremental research leads | Blocks X UI auto-translations & search snippets; separates creator commentary from your `Current Model`; includes YouTube transcript fetch scripts | [`skills/creator-research-tracker/`](./skills/creator-research-tracker/) |
| **Intuition Pumps** | Untangles stuck reasoning, straw-man arguments, and conceptual confusion using Daniel Dennett's 77 thinking tools | Problem-shape router recommends 1+4 tools first and loads individual tool cards on demand; outputs verifiable rewrites and counterexamples | [`skills/intuition-pumps/`](./skills/intuition-pumps/) |
| **UI Showreel Forge** | Eliminates frame-to-frame visual drift when turning static UI screenshots into AI product demo videos | Chained-keyframe method (each frame grounds the next) with establish/effect pairs compiled into Kling/Omni director scripts | [`skills/ui-showreel-forge/`](./skills/ui-showreel-forge/) |
| **Notion Course Pack Init** | Prevents book/course AI study sessions from losing state across chats | Full-source mapping into an 8-page Notion workspace with explicit read-back validation scripts & CI checks | [`skills/notion-course-pack-init/`](./skills/notion-course-pack-init/) |
| **Stanford Vibe Coding Course** | Turns Stanford CS146S (*The Modern Software Developer*) into a persistent, trackable learning workflow | Curriculum router, spaced-review prompts, Obsidian Markdown / Canvas notes, and structured assignment review rubrics | [`skills/stanford-vibe-coding-course/`](./skills/stanford-vibe-coding-course/) |
| **Pick Movie Theater** | Matches film release specs to actual auditorium hardware (IMAX / Dolby / CINITY / LED) and live showtimes | Four-object verification (film × venue × auditorium × showtime); zero login/CAPTCHA bypassing; unit-tested format helpers | [`skills/pick-movie-theater/`](./skills/pick-movie-theater/) |
| **Serenity Thesis Tracker** | Structures recurring social thesis streams into verifiable claim ledgers and supply-chain logs (PaiWork edition) | Atomic claim extraction, persistent company files, and explicit host boundary (local host-agnostic version in `creator-research-tracker`) | [`skills/serenity-thesis-tracker/`](./skills/serenity-thesis-tracker/) |

---

### 2. Relocated Financial & Investment Research Skills

To prevent dual-copy drift across repositories, four investment-research skills moved to dedicated financial repositories (backward-compatible redirect stubs remain here):

| Skill | Canonical Repository | Local Stub |
| :--- | :--- | :--- |
| **Technology Mapping** | [AlphaMao1/AlphaMao-technology-mapping](https://github.com/AlphaMao1/AlphaMao-technology-mapping) *(60★)* | [`skills/technology-mapping/`](./skills/technology-mapping/) |
| **Progressive Investment Research** | [AlphaMao1/progressive-investment-research](https://github.com/AlphaMao1/progressive-investment-research) *(10★)* | [`skills/progressive-investment-research/`](./skills/progressive-investment-research/) |
| **Market Sizing** | [investment-ai-lab/modules/market-sizing](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing) | [`skills/market-sizing/`](./skills/market-sizing/) |
| **Position Thesis Monitor** | [investment-ai-lab/modules/position-thesis-monitor](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor) | [`skills/position-thesis-monitor/`](./skills/position-thesis-monitor/) |

---

### Quick Install

```bash
# Install any single skill via skills.sh CLI
npx skills add AlphaMao1/AlphaMao_Skills --skill creator-research-tracker
npx skills add AlphaMao1/AlphaMao_Skills --skill intuition-pumps
npx skills add AlphaMao1/AlphaMao_Skills --skill ui-showreel-forge

# Or clone and copy skills/<name> into .claude/skills/ or .codex/skills/
git clone https://github.com/AlphaMao1/AlphaMao_Skills.git
```

---

### Comparison & FAQ

| Dimension | Generic Prompt Collections | AlphaMao Skills (`SKILL.md`) |
| :--- | :--- | :--- |
| **Structure** | Single static prompt snippets | Multi-stage protocols with schemas, reference cards, fixtures, and validation scripts |
| **Determinism** | LLM guesses data, math, and state | Deterministic local scripts handle scraping/validation/scaffolding; LLM handles judgment |
| **Portability** | Locked to one web chat UI | Open `SKILL.md` standard compatible with Claude Code, Codex, Antigravity, and Cursor |

**FAQ**
- **Which AI coding agents support these skills?** Any host supporting the `SKILL.md` convention (Claude Code, OpenAI Codex, Antigravity, Cursor, and `npx skills`).
- **Are these skills free and open source?** Yes — released under the [MIT License](LICENSE).
- **Where are the fundamental equity research, DCF, and financial AI systems?** See the curated financial portfolio hub at [AlphaMao1/investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab).

---

*More open-source agent workflows & financial research systems at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab) · Released under the [MIT License](LICENSE).*
