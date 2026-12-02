# UI Showreel Forge

**English** | [简体中文](README.zh-CN.md)

**Turn static UI screenshots into visually consistent product demo videos — keep device frames, lighting, colors, and angles locked across every shot when generating with Kling or Omni.**

## Why This Exists

Anyone who has tried feeding product screenshots directly into AI video generators knows the frustration: shot 1 looks sharp, shot 2 randomly changes the device bezel, background lighting, or UI colors, and by shot 3 it no longer looks like the same product.

**UI Showreel Forge** solves cross-shot visual drift with a **chained-keyframe workflow**: each generated frame becomes the physical reference for the next shot, pairing clean establish frames with motion/effect frames and compiling ready-to-paste director scripts for AI image-to-video models.

## What You Get

- **A complete product showreel storyboard** planned directly from your raw UI screenshots.
- **Consistent cross-shot keyframes** — locks device geometry, surface materials, lighting, and perspective from shot to shot instead of letting the AI improvise.
- **Model-ready director scripts** — outputs structured camera movement, pacing, and transition prompts ready for Kling / Omni image-to-video pipelines.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill ui-showreel-forge
```

Example prompt:

> *"Here are 4 screenshots of my desktop app. Plan a 20-second product showreel using chained keyframes and generate the shot-by-shot Kling director prompts."*

---

## For AI Agents & Developers

- **Chained-Keyframe Method**: Grounds every subsequent frame on the previous frame's visual carrier, separating establish frames from effect frames before compiling motion scripts.
- **Full Protocol**: See [`SKILL.md`](./SKILL.md) and `references/` for shot templates, visual-continuity checks, and Kling/Omni prompt specs.

---

*Part of [AlphaMao_Skills](../../README.md) · More tools at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE).*
