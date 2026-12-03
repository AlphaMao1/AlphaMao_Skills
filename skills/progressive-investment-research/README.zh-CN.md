# Progressive Investment Research（渐进式投资研究档案）

[English](README.md) | **简体中文**

**告别一次性 AI 研报——用结构化本地档案库（Dossier）持续滚动更新公司与行业研究。**

> **源码主仓与维护说明**：完整 `SKILL.md`、脚手架/校验脚本与公开样例维护于独立仓库 **[AlphaMao1/progressive-investment-research →](https://github.com/AlphaMao1/progressive-investment-research/blob/main/README.zh-CN.md)**（早期纯 Skill 版本，目前低频维护）。如果你希望把「持续演进的研究观点」与「经营假设建模」打通成完整工作台，建议直接看 **[research-studio](https://github.com/AlphaMao1/research-studio/blob/main/README.zh-CN.md)**（[在线沙箱体验](https://research-studio-856206696998.us-central1.run.app)）。

## 为什么叫「渐进式（Progressive）」

过去用 AI 做投研，大多数时候是一次性的：聊完出篇长文，两周后新财报或调研纪要来了，旧对话早就断片，只能重新喂资料重来一遍。

但基本面研究本质上是**动态、滚动更新的**。**Progressive Investment Research** 通过一套结构化纯文本工作区（`dossier/`），让每一批新材料都能增量吸收到既有判断里，而不是越写越散。

## 你会得到什么

- **随时快速恢复现场**——打开 `current-synthesis.md`，一页纸看清当前核心观点、已知事实、证据冲突与下一步最值得验证的问题。
- **保留观点演变轨迹**——每次实质更新都会在 `update-log.md` 里记清楚立场为什么变、依据是什么。
- **盯住未解分歧与反证条件**——关键待验证问题与证伪条件单独沉淀在 `open-questions.md`，不会埋进历史聊天记录。

## 快速安装

直接安装到 Claude Code、Codex、Cursor 或 Kiro：

```bash
npx skills add AlphaMao1/progressive-investment-research
```

使用示例：

> *“为 [目标公司/赛道] 初始化一个研究 dossier，把这批财报和纪要吸收到 Current Model 里，并列出当前最关键的开放问题和反证条件。”*

---

## For AI Agents & Developers

- **独立源码仓库**：[`AlphaMao1/progressive-investment-research`](https://github.com/AlphaMao1/progressive-investment-research)
- **内置工具**：零第三方依赖 Python 脚本（`scripts/scaffold_dossier.py`、`scripts/validate_dossier.py`）与公开行业样例（`fixtures/ai-industry-chain-mini/`）。

---

*隶属 [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md) 与 [AlphaMao_Skills](../../README.zh-CN.md) · [MIT License](../../LICENSE)。*
