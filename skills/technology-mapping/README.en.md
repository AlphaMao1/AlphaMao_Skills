# Technology Mapping

[简体中文](README.md) | **English**

**Trace who built what in frontier hard-tech — turn scattered papers, mother labs, and spin-offs into a clear technical lineage map and 16:9 deck slide.**

> **Source Code Location:** Full `SKILL.md`, OpenAlex/Wikidata lookup scripts, dual-mode Graphviz/Matplotlib renderers, and public examples live in the standalone repo **[AlphaMao1/AlphaMao-technology-mapping →](https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.en.md)** *(60★)*.
>
> **[Explore a Live Example: Robot Atlas →](https://alphamao1.github.io/robot-atlas/)** — 153 robotics & embodied-AI companies, 27 themes, 350 verified links.

<p>
  <a href="https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.en.md"><img src="https://raw.githubusercontent.com/AlphaMao1/AlphaMao-technology-mapping/main/examples/exhibit_02_tech_mapping.png" alt="Magnetic Confinement Fusion Technology Lineage Map" width="100%"></a>
</p>

## Why This Exists

When evaluating frontier hard-tech (fusion, robotics, BCI, neuromorphic chips, quantum), **team fit is everything**. What a team actually built in the past largely shapes the technical route they pick — and where their company will stand years from now.

Funding headlines only give you a flat startup list. **Technology Mapping** traces both directions — forward from seminal papers and national labs to spin-offs, and backward from funded founders to their real advisors, labs, and apparatuses — compressing days of manual lookup into a clean visual map while honestly flagging unverified nodes instead of guessing.

## What You Get

- **Forward & reverse lineage tracing** across academic advisors, national labs / big-science facilities, and industry-academia spin-offs.
- **Clear view of why technical routes split** so you can judge whether a founding team is truly suited for the route they chose.
- **One canonical dataset, two outputs** — renders both a full-resolution **Research Atlas** and a clean **16:9 Swimlane Slide** ready for investment memos.

## Quick Install

Install directly into Claude Code, Codex, Cursor, or Kiro:

```bash
npx skills add AlphaMao1/AlphaMao-technology-mapping
```

Example prompt:

> *"Map the technical lineage and commercial spin-offs in magnetic confinement fusion, covering key mother labs, competing technical routes, and both US and China teams."*

---

## For AI Agents & Developers

- **Standalone Repository**: [`AlphaMao1/AlphaMao-technology-mapping`](https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.en.md)
- **Built-in Tooling**: `scripts/academic_lookup.py` (OpenAlex + Wikidata P184, no paid API keys), `scripts/render_techmap.py` (Graphviz Atlas SVG), `scripts/render_techmap_slide.py` (16:9 Matplotlib Swimlane Slide), and public examples (fusion, BCI, neuromorphic).

---

*Part of [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.en.md) & [AlphaMao_Skills](../../README.en.md) · [MIT License](../../LICENSE).*
