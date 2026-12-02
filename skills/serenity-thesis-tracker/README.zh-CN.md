# Serenity Thesis Tracker

[English](README.md) | **简体中文**

**在 PaiWork 环境下长期追踪 Serenity（`@aleabitoreddit`）的 X 推文——把高密度半导体与 AI 供应链讨论沉淀成公司档案、可核验论点与日/周报。**

> **不在 PaiWork 里使用？** 请直接使用不绑定宿主的本地通用版 **[`creator-research-tracker`](../creator-research-tracker/README.zh-CN.md)**，支持在 Claude Code、Codex、Cursor、Kiro 中追踪任意 X / YouTube / 播客 / Newsletter 博主。

## 为什么做这个 Skill

Serenity 的推文里包含大量半导体、算力与供应链一线观察，但直接刷 X 很容易看过就忘——过两个月既想不起他之前对某家公司的核心论点，也分不清哪些判断后来被财报印证或推翻。

**Serenity Thesis Tracker** 面向 PaiWork 定时工作流，把每天的推文拆成可核验的论点条目，自动归档到对应公司与供应链关系文件中。

## 你会得到什么

- **结构化日/周报**——提炼核心增量观点，保留原帖语境。
- **持续累积的公司与供应链档案**——追踪标的、上下游依赖与观点变化轨迹。
- **待核验清单**——把社交平台上的观点转化为可对照财报和调研逐条查证的任务。

## 快速安装

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill serenity-thesis-tracker
```

---

## For AI Agents & Developers

- **宿主边界**：专用于 PaiWork 环境及定时任务；通用本地版见 [`creator-research-tracker`](../creator-research-tracker/README.zh-CN.md)。
- **原子化论点拆解**：将长推文拆为可核验 Claim、标的映射与持续追踪队列。
- **完整协议**：详见 [`SKILL.md`](./SKILL.md) 及 `references/`、`assets/`、`scripts/` 目录。

---

*隶属 [AlphaMao_Skills](../../README.zh-CN.md) · 更多项目见 [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE)。*
