# UI Showreel Forge

**English** | [简体中文](README.zh-CN.md)

Convert static UI screenshots into style-consistent chained keyframes and camera-ready director scripts for AI image-to-video models (Kling, Omni, etc.).

## Design Guardrails

- **Chained Keyframe Consistency**: Uses each generated frame as the physical visual reference for the next frame so device geometry, materials, lighting, and perspective never drift.
- **Establish-Frame / Effect-Frame Pairing**: Locks clean UI carrier consistency first before layering camera motion and visual transitions.
- **Model-Ready Script Compilation**: Outputs deterministic shot lists and director prompts directly usable by Kling / Omni pipelines.

## What It Does

- Plans full UI product showreel storyboards from raw interface screenshots.
- Generates chained reference frame prompts that maintain cross-shot visual continuity.
- Compiles camera movement, pacing, and transition cues into structured video-model director scripts.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill ui-showreel-forge
```

Full execution rules and schemas live in [`SKILL.md`](./SKILL.md).

---

*Part of [AlphaMao_Skills](../../README.md) · More workflows at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](../../LICENSE).*
