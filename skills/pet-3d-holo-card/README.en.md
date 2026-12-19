# Pet 3D Holo Card

[简体中文](README.md) | **English**

**Turn 1–2 everyday photos of your pet into a museum-grade 4×MSAA WebGL2 3D holographic collectible card — complete with real-time handheld flashlight 1:1 normal-map relief, optional dual-state 5-frame animation, unclipped break-frame effects, Pokemon Secret-Rare multi-pattern holography, and a 3D leather collector's binder.**

> **[Try the Live Interactive 3D Card Demo](https://alphamao1.github.io/AlphaMao_Skills/)** *(Single-card `哈欠惊雷` WebGL2 demo — drag or tilt to transform from calm sunlit shrine into roaring break-frame dragon thunder, or toggle the `GEM MT 10` Magnetic Grading Slab!)*

![Live 3D WebGL2 Tilt Transformation and GEM MT 10 Slab Demo](./assets/demo_holo_card.gif)

![Three Pet 3D Holo Cards Showcase](./assets/showcase_trio.jpg)

---

## What It Builds

Built around **Nano Banana 3**'s native semantic single-subject layer isolation, 1:1 pixel-locked OpenGL tangent-space normal maps, and multi-frame identity consistency — paired with a zero-framework Three.js WebGL2 4×MSAA engine:

| Mode | Best For | Interactive Highlight |
| :--- | :--- | :--- |
| **Mode 1: Dual-State 5-Frame Lenticular Card** *(Action/State Fully Customizable)* | 1–2 photos with a playful contrast (calm vs. yawning, sleepy vs. pouncing, curious vs. shocked) | Tilting the card smoothly steps through **5 real-identity keyframes** while shifting lighting/weather, illuminating 1:1 normal-mapped shrines, and blasting unclipped break-frame VFX right past the 24K gold bezel. |
| **Mode 2: Single-State High-Depth + Flashlight Normal PBR** *(Auto Per-Pet Z-Stack for Multi-Pet Photos)* | Classic single-shot moments (belly-up nap, top-down multi-pet feast, regal portrait) | Your cursor acts as a **live handheld flashlight** rolling metallic specular and rainbow bevel iridescence across NB3 1:1 normal-mapped relief, while each pet is semantically isolated by NB3 into independent Z-depth layers with soft natural fur lighting (zero plastic sheen). |

### 3D Leather Collector's Binder & Magnetic Grading Slab

Every card fits into a unified **3D leather flip-page binder** with spin-flip extraction (`poke-holo` style), sculpted 4-corner break-frame filigree mounts, and a one-click **`GEM MT 10` Magnetic Acrylic Slab** that neatly tucks pop-out elements inside the case.

![3D Leather Collector's Binder](./assets/showcase_binder.jpg)

---

## Quick Install

Install directly into Claude Code, OpenAI Codex, Cursor, Kiro, or any `SKILL.md`-compatible agent:

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill pet-3d-holo-card
```

Or copy `skills/pet-3d-holo-card/` into your agent's skills directory and provide 1–2 photos of your pet:

```text
Make a 3D holographic collectible card for my cat using these photos.
```

---

## For AI Agents & Developers

### Architecture & Responsibility Boundary

- **100% Semantic Layering via Nano Banana 3**: Multi-pet per-subject isolation (`#000000` black screen for light fur, `#00FF00` chroma green for dark/grey fur with natural occluded fur completion), empty high-saturation architectural midground (`L2`) with openwork depth cutouts, 1:1 pixel-locked OpenGL tangent-space normal maps (`#8080FF`), 4-corner sculpted break-frame mounts (`L5`), and unclipped `16:9` break-frame VFX.
- **Deterministic Pixel Utilities (`scripts/matting_utils.py`)**: Lossless green-screen despill (`G <= max(R, B)`), exterior flood-fill black keying (preserving interior shadows), edge-tapered pillowy body depth domes, grounded contact shadows, `phaseCorrelate` sub-pixel drift checks, 200% dark/light dual-background audit sheets, and WebP (`q=92`) packing (`~1.3 MB` per card).
- **Reusable Dual-Engine WebGL2 Templates (`templates/binder-3d/`)**:
  - `card2-webgl.js` — Mode 1 dual-state 5-frame lenticular + 6-layer stencil portal + normal-lit midground + break-frame VFX + Pokemon multi-pattern holo.
  - `card3-orbital-webgl.js` — Unified Mode 2 engine supporting 1 to `N` independent pet Z-layers via `binder-config.json` (`cats: [...]`), real-time handheld flashlight PBR, and Pokemon Secret-Rare multi-pattern holography.
  - `index.html`, `style.css`, `app.js` — 3D leather collector's binder shell.

### Privacy Guardrail

When publishing an online playable demo or sharing cards publicly, export **only** finished WebP card layers and templates — never upload raw home-background pet photos into public repositories.

### Credits & Open-Source Inspiration

This skill stands on the shoulders of three outstanding open-source projects:
- [simeydotme/pokemon-cards-css](https://github.com/simeydotme/pokemon-cards-css) ([poke-holo.simey.me](https://poke-holo.simey.me/)) — Multi-pattern holographic foil aesthetics, sweeping laminated glare, and 360° card extraction feel
- [everettfish/holo-card-studio](https://github.com/everettfish/holo-card-studio) — Organic liquid-prism shimmer and pinpoint 4-point diamond cross-star shader craft
- [nolimits4web/atropos](https://github.com/nolimits4web/atropos) ([atroposjs.com](https://atroposjs.com/)) — Multi-plane hard-edged Z-axis parallax depth architecture

---

*Released under the [MIT License](../../LICENSE) · Part of [AlphaMao_Skills](../../README.en.md).*
