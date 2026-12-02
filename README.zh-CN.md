# AlphaMao Skills

[English](README.md) | **简体中文**

**面向 Claude Code、Codex 与开放 Agent 宿主的生产级 `SKILL.md` 工作流合集——覆盖信息源增量研究、结构化思维工具、UI 演示视频生产与课程学习系统。**

MIT License · 标准 `SKILL.md` 协议 · 确定性本地工作流

> **寻找金融投研与估值建模工作流？** 所有核心基本面投研系统均已迁至 **[investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md)** 及对应独立仓库（本仓 `skills/` 下保留原路径跳转说明，确保历史链接不断链）。

---

## 现役技能清单（`skills/`）

| Skill | 解决的实际问题 | 兼容宿主 | 目录 |
| :--- | :--- | :--- | :--- |
| **Creator Research Tracker** | 将 X/Twitter、YouTube、Newsletter 与播客博主的持续更新转为可审计的研究工作区增量 | Claude Code · Codex · Antigravity | [`skills/creator-research-tracker/`](./skills/creator-research-tracker/) |
| **Intuition Pumps（直觉泵）** | 将丹尼特《直觉泵》77 个思考工具化为可路由、可调用的推理破局与论证审查工具箱 | 任意 `SKILL.md` 宿主 | [`skills/intuition-pumps/`](./skills/intuition-pumps/) |
| **UI Showreel Forge** | 用链式垫图法将 UI 截图转化为风格一致的垫图序列与图生视频导演脚本（Kling / Omni） | Claude Code · Codex | [`skills/ui-showreel-forge/`](./skills/ui-showreel-forge/) |
| **Notion Course Pack Init** | 将整本书、课程或论文集初始化为 8 页结构化 Notion 学习空间并持续跟踪真实进度 | Codex · Claude Code · ChatGPT | [`skills/notion-course-pack-init/`](./skills/notion-course-pack-init/) |
| **Stanford Vibe Coding Course** | Stanford CS146S（*The Modern Software Developer*）结构化课程导航与作业评审系统 | Claude Code · Codex | [`skills/stanford-vibe-coding-course/`](./skills/stanford-vibe-coding-course/) |
| **Pick Movie Theater** | 结合影片版本、位置、具体影厅参数（IMAX / 杜比 / CINITY / LED）与实时场次证据推荐影院与选座 | Claude Code · Codex | [`skills/pick-movie-theater/`](./skills/pick-movie-theater/) |
| **Serenity Thesis Tracker** | 将高质量信息源帖子结构化为可核验的论点台账、供应链关系与复盘记录 | PaiWork / Agent 宿主 | [`skills/serenity-thesis-tracker/`](./skills/serenity-thesis-tracker/) |

---

## 已迁至金融投研体系的技能（单一代码主源）

为避免同一技能在多个公开仓库双份漂移，以下 4 个金融投研技能已迁入金融主仓或独立仓，原目录仅留极简跳转页：

| 技能 | 唯一公开主源 | 本仓跳转路径 |
| :--- | :--- | :--- |
| **Technology Mapping** | [AlphaMao1/AlphaMao-technology-mapping](https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.zh-CN.md) | [`skills/technology-mapping/`](./skills/technology-mapping/) |
| **Progressive Investment Research** | [AlphaMao1/progressive-investment-research](https://github.com/AlphaMao1/progressive-investment-research/blob/main/README.zh-CN.md) | [`skills/progressive-investment-research/`](./skills/progressive-investment-research/) |
| **Market Sizing** | [investment-ai-lab/modules/market-sizing](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing) | [`skills/market-sizing/`](./skills/market-sizing/) |
| **Position Thesis Monitor** | [investment-ai-lab/modules/position-thesis-monitor](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor) | [`skills/position-thesis-monitor/`](./skills/position-thesis-monitor/) |

---

## 快速安装

### 方式 1：使用 `npx skills`（`skills.sh`）一键安装

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill creator-research-tracker
npx skills add AlphaMao1/AlphaMao_Skills --skill intuition-pumps
npx skills add AlphaMao1/AlphaMao_Skills --skill ui-showreel-forge
```

### 方式 2：克隆后复制到本地 Skills 目录

```bash
git clone https://github.com/AlphaMao1/AlphaMao_Skills.git
```

将所需的 `skills/<skill-name>` 复制到宿主技能目录（如 `.claude/skills/`、`.codex/skills/` 或 `.agents/skills/`）。

---

## 设计原则与常见问题

| 维度 | 普通提示词合集 | AlphaMao Skills (`SKILL.md`) |
| :--- | :--- | :--- |
| **执行形态** | 单段静态提示词 | 多阶段协议 + 确定性脚本、Schema、样例与校验门禁 |
| **确定性边界** | 由模型口算与猜测状态 | 程序处理解析、状态与校验，模型专注分析与判断 |
| **宿主兼容性** | 绑定单一聊天窗口 | 遵循开放 `SKILL.md` 标准，兼容 Claude Code / Codex / Antigravity / Cursor |

### 常见问题（FAQ）

- **支持哪些 AI Agent 工具？** 支持所有兼容 `SKILL.md` 的宿主（Claude Code、OpenAI Codex、Antigravity、Cursor 及 `npx skills` CLI）。
- **开源协议是什么？** 本仓库统一采用 [MIT License](LICENSE)。
- **投研与估值类工具在哪里？** 请移步金融作品集主仓 [AlphaMao1/investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md)。
