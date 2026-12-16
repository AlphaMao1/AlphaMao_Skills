<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner_light.png">
  <img alt="AlphaMao Skills" src="./assets/banner_light.png" width="100%">
</picture>

[简体中文](README.md) | **English**

**Ready-to-use AI agent skills built from real everyday workflows — turn pet photos into 3D holographic collectible cards, audit complex contracts as executable state machines, track creators without drowning in feeds, untangle stuck thinking, actually finish books and courses with AI, produce consistent UI demo videos, and pick the right movie theater.**

> Looking for fundamental investment research tools? Check out **[research-studio](https://github.com/AlphaMao1/research-studio/blob/main/README.en.md)** ([Live Demo](https://research-studio-856206696998.us-central1.run.app)), **[AlphaMao-technology-mapping](https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.en.md)**, and the full hub at **[investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.en.md)**.

---

## Pick a Skill

| Skill | When to Use It | Docs |
| :--- | :--- | :--- |
| **Pet 3D Holo Card** | Turn 1–2 real pet photos into a museum-grade 4×MSAA WebGL2 3D holographic collectible card and 3D leather binder using Nano Banana 3 semantic layering, 1:1 normal-map handheld flashlight lighting, optional dual-state 5-frame animation, unclipped break-frame effects, and Pokemon-grade multi-pattern holography ([Live Demo](https://alphamao1.github.io/AlphaMao_Skills/)). | [`skills/pet-3d-holo-card/`](./skills/pet-3d-holo-card/README.en.md) |
| **Contract State Machine** | A complex M&A, investment SPA/SHA, or escrow contract has been revised across rounds until human intuition can no longer simulate every event order — clean Word redlines, run deterministic Python state-machine verification to expose deadlocks and counterparty lock-in traps, and regression-test your redline fixes (includes worked Elon Musk × Twitter $44B case study). | [`skills/contract-state-machine/`](./skills/contract-state-machine/README.en.md) |
| **Creator Research Tracker** | You follow sharp thinkers on X, YouTube, podcasts, or newsletters — turn their recurring updates into clean Chinese/English digests and verifiable research leads instead of endless scrolling. | [`skills/creator-research-tracker/`](./skills/creator-research-tracker/README.en.md) |
| **Intuition Pumps** | Your thinking is stuck, an argument feels slippery, or an AI keeps looping on surface answers — pull the right thinking tool from Daniel Dennett's 77 intuition pumps and apply it directly. | [`skills/intuition-pumps/`](./skills/intuition-pumps/README.en.md) |
| **UI Showreel Forge** | Turning product screenshots into AI demo videos usually makes colors, angles, and layouts drift between shots — chain keyframes so every shot stays visually consistent for Kling/Omni. | [`skills/ui-showreel-forge/`](./skills/ui-showreel-forge/README.en.md) |
| **Notion Course Pack Init** | Asking AI to teach you a book or course breaks as soon as you open a new chat — turn any book, paper pack, or transcript into a structured 8-page Notion workspace that remembers your progress. | [`skills/notion-course-pack-init/`](./skills/notion-course-pack-init/README.en.md) |
| **Stanford Vibe Coding Course** | Self-studying Stanford CS146S (*The Modern Software Developer*) — get structured weekly walkthroughs, active-recall reviews, Obsidian notes, and real feedback on your assignments. | [`skills/stanford-vibe-coding-course/`](./skills/stanford-vibe-coding-course/README.en.md) |
| **Pick Movie Theater** | Want to know whether IMAX, Dolby Cinema, CINITY, or LED is actually worth the trip for a specific movie — checks the movie's real format, exact auditorium hardware, live showtimes, and best seat zone. | [`skills/pick-movie-theater/`](./skills/pick-movie-theater/README.en.md) |
| **Serenity Thesis Tracker** | Follow `@aleabitoreddit` (Serenity) inside PaiWork — extracts verifiable claims, company files, and supply-chain links into daily and weekly digests. | [`skills/serenity-thesis-tracker/`](./skills/serenity-thesis-tracker/README.en.md) |

## Quick Install

Install any skill into Claude Code, Codex, Cursor, Kiro, or any `SKILL.md`-compatible agent:

```bash
# Install a single skill via skills.sh
npx skills add AlphaMao1/AlphaMao_Skills --skill pet-3d-holo-card
npx skills add AlphaMao1/AlphaMao_Skills --skill contract-state-machine
npx skills add AlphaMao1/AlphaMao_Skills --skill creator-research-tracker
npx skills add AlphaMao1/AlphaMao_Skills --skill intuition-pumps
npx skills add AlphaMao1/AlphaMao_Skills --skill ui-showreel-forge

# Or clone and copy skills/<name> into your agent's skills directory
git clone https://github.com/AlphaMao1/AlphaMao_Skills.git
```

---

## Investment & Research Skills (Source Hosted Separately)

To keep code in a single canonical repository without duplicate scripts, four investment skills maintain their source code in dedicated repositories — each folder below still includes a full overview and direct one-line install instructions:

| Skill | Overview & Install | Canonical Source |
| :--- | :--- | :--- |
| **Technology Mapping** | [`skills/technology-mapping/`](./skills/technology-mapping/README.en.md) | [AlphaMao1/AlphaMao-technology-mapping](https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.en.md) *(60★)* |
| **Progressive Investment Research** | [`skills/progressive-investment-research/`](./skills/progressive-investment-research/README.en.md) | [AlphaMao1/progressive-investment-research](https://github.com/AlphaMao1/progressive-investment-research/blob/main/README.en.md) *(10★)* |
| **Market Sizing** | [`skills/market-sizing/`](./skills/market-sizing/README.en.md) | [investment-ai-lab/modules/market-sizing](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing) |
| **Position Thesis Monitor** | [`skills/position-thesis-monitor/`](./skills/position-thesis-monitor/README.en.md) | [investment-ai-lab/modules/position-thesis-monitor](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor) |

---

## For AI Agents & Developers

### Workflow Map

```mermaid
flowchart LR
    subgraph RT["1. Information & Thinking"]
      CRT["creator-research-tracker<br/>X / YouTube / Newsletter Intake"]
      IP["intuition-pumps<br/>77 Dennett Thinking Tools"]
      STT["serenity-thesis-tracker<br/>PaiWork Claim & Company Ledger"]
    end
    subgraph SK["2. Study & Knowledge Systems"]
      NCP["notion-course-pack-init<br/>8-Page Notion Learning Workspace"]
      SVC["stanford-vibe-coding-course<br/>Stanford CS146S Study System"]
    end
    subgraph MU["3. Media & Decision Utilities"]
      P3D["pet-3d-holo-card<br/>3D WebGL2 Pet Holo Cards & Binder"]
      CSM["contract-state-machine<br/>Formal Contract Deadlock & Lock-In Audit"]
      USF["ui-showreel-forge<br/>Chained-Keyframe UI Showreel"]
      PMT["pick-movie-theater<br/>Cinema, Auditorium & Seat Picker"]
    end
    FIN["investment-ai-lab<br/>Financial Research Tools ->"]

    RT -. "Finance Workflows" .-> FIN
```

### How These Skills Are Built

- **Protocols, not one-liner prompts**: Each skill includes explicit scope boundaries, on-demand reference cards (progressive disclosure), and clear output contracts.
- **Scripts handle mechanical work**: Fetching transcripts, verifying formats, validating Notion pages, and running tests happen in deterministic local scripts while the model focuses on synthesis and judgment.
- **Open `SKILL.md` standard**: Works across Claude Code, OpenAI Codex, Cursor, Kiro, and any `SKILL.md` host.

### FAQ

- **Which AI agents are supported?** Any agent supporting the open `SKILL.md` convention (Claude Code, OpenAI Codex, Cursor, Kiro, and `npx skills`).
- **Are these free and open source?** Yes — released under the [MIT License](LICENSE).
- **Where are the fundamental research, valuation, and modeling tools?** See [AlphaMao1/research-studio](https://github.com/AlphaMao1/research-studio/blob/main/README.en.md) and [AlphaMao1/investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.en.md).

---

*More open-source tools at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.en.md) · [MIT License](LICENSE).*
