# Intuition Pumps

**English** | [简体中文](README.zh-CN.md)

Route, study, and apply Daniel Dennett's 77 thinking tools as an interactive agent skill for untangling hard problems, weak arguments, and stuck reasoning.

## Design Guardrails

- **Shape-First Routing**: Diagnoses whether the problem belongs to argumentation, concepts, explanation, perspective, evolution, consciousness, agency, or metacognition before recommending tools.
- **Progressive Context Disclosure**: Surfaces 1 primary recommendation + 4 alternatives first, loading only the selected tool card on demand.
- **Checkable Outputs**: Produces concrete steel-manning rewrites, edge cases, counterexamples, mechanism chains, or verification tests — not vague philosophy.

## What It Does

- Includes 77 standalone tool cards covering all eight sections of *Intuition Pumps and Other Tools for Thinking*.
- Explains each tool's book origin and exact operational procedure before applying it to your problem.
- Helps rescue stuck agent reasoning loops when an explanation hides 'skyhooks' or unexamined jumps.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill intuition-pumps
```

Full execution rules and schemas live in [`SKILL.md`](./SKILL.md).

---

*Part of [AlphaMao_Skills](../../README.md) · More workflows at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](../../LICENSE).*
