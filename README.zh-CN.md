<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner_light.png">
  <img alt="AlphaMao Skills" src="./assets/banner_light.png" width="100%">
</picture>

[English](README.md) | **简体中文**

面向 Claude Code、Codex、Antigravity 与开放 Agent 宿主的生产级 `SKILL.md` 工作流合集——覆盖信息源增量研究、结构化思维工具、UI 演示视频生产与可持续学习空间。

**核心设计原则（Design Guardrails）**
- **工程协议而非零散提示词**：每个 Skill 明确适用与不适用边界、按需渐进加载参考卡片，并定义可复核的交付结构。
- **确定性计算边界**：解析、状态校验、字幕抓取与结构化脚手架交由本地脚本确定性执行，模型专注分析与判断。
- **单一代码主源**：泛用与跨领域技能留在本仓；核心金融投研系统统一归集在 **[investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md)** 及对应独立仓库（本仓 `skills/` 保留跳转页防止老链接断链）。

---

### 工作流版图

```mermaid
flowchart LR
    subgraph RT["1. 信息追踪与思维工具"]
      CRT["creator-research-tracker<br/>博主更新增量研究台账"]
      IP["intuition-pumps<br/>《直觉泵》77 个思考工具"]
      STT["serenity-thesis-tracker<br/>PaiWork 论点与供应链台账"]
    end
    subgraph SK["2. 知识与课程学习系统"]
      NCP["notion-course-pack-init<br/>8 页 Notion 持久学习工作区"]
      SVC["stanford-vibe-coding-course<br/>Stanford CS146S 学习系统"]
    end
    subgraph MU["3. 视觉生产与生活决策"]
      USF["ui-showreel-forge<br/>链式垫图 UI 演示视频导演"]
      PMT["pick-movie-theater<br/>影院与具体影厅证据选座"]
    end
    FIN["investment-ai-lab<br/>金融投研作品集主仓 ->"]

    RT -. "金融投研工作流" .-> FIN
```

---

### 一、现役技能清单（`skills/`）

| 技能 | 解决的实际问题 | 防幻觉 / 确定性机制 | 文档与目录 |
| :--- | :--- | :--- | :--- |
| **Creator Research Tracker** | 将 X/Twitter、YouTube、Newsletter 与播客博主的持续更新沉淀为可审计研究工作区增量 | 拦截 X 自动翻译与搜索摘要；区分博主观点与自有 `Current Model`；内置 YouTube 字幕抓取脚本 | [`skills/creator-research-tracker/`](./skills/creator-research-tracker/README.zh-CN.md) |
| **Intuition Pumps（直觉泵）** | 将丹尼特《直觉泵》77 个思考工具化为可路由、可调用的推理破局与论证审查工具箱 | 先识问题形状再推 1+4 工具，选定后才按需读取单卡；输出可检查的反例、边界与机制拆解 | [`skills/intuition-pumps/`](./skills/intuition-pumps/README.zh-CN.md) |
| **UI Showreel Forge** | 解决静态 UI 截图转 AI 演示视频时跨帧画风、材质与透视漂移问题 | 链式垫图法（上一帧作下一帧物理参考）+ 建立帧/效果帧配对，编译为 Kling/Omni 可用导演脚本 | [`skills/ui-showreel-forge/`](./skills/ui-showreel-forge/README.zh-CN.md) |
| **Notion Course Pack Init** | 解决“让 AI 教一本书”跨对话失忆、进度与笔记割裂问题 | 通读材料后拆分 8 页结构化 Notion 工作区，写入后回读校验，附验证脚本与 CI 检查 | [`skills/notion-course-pack-init/`](./skills/notion-course-pack-init/README.zh-CN.md) |
| **Stanford Vibe Coding Course** | 将 Stanford CS146S（*The Modern Software Developer*）变为可持续追踪的课程学习系统 | 课程路由、间隔复习、Obsidian Markdown/Canvas 笔记与结构化作业评审模板 | [`skills/stanford-vibe-coding-course/`](./skills/stanford-vibe-coding-course/README.zh-CN.md) |
| **Pick Movie Theater** | 按影片版本、位置、具体影厅硬件（IMAX / 杜比 / CINITY / LED）与实时场次推荐影院和选座 | 影片×影院×具体厅号×场次四对象独立核验；零登录/验证码绕过；含单元测试 | [`skills/pick-movie-theater/`](./skills/pick-movie-theater/README.zh-CN.md) |
| **Serenity Thesis Tracker** | 将 Serenity 的 X 帖子整理成论点台账、供应链图与日/周报（PaiWork 适配版） | 拆解原子化可验证 Claim 并维护持久公司文件；本地非 PaiWork 通用版见 `creator-research-tracker` | [`skills/serenity-thesis-tracker/`](./skills/serenity-thesis-tracker/README.zh-CN.md) |

---

### 二、已迁至金融投研体系的技能（单一代码主源）

为避免同一技能在多个公开仓库双份漂移，以下 4 个金融投研技能已迁入金融主仓或独立仓，原目录保留极简跳转页：

| 技能 | 唯一公开主源 | 本仓跳转路径 |
| :--- | :--- | :--- |
| **Technology Mapping** | [AlphaMao1/AlphaMao-technology-mapping](https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.zh-CN.md) *(60★)* | [`skills/technology-mapping/`](./skills/technology-mapping/) |
| **Progressive Investment Research** | [AlphaMao1/progressive-investment-research](https://github.com/AlphaMao1/progressive-investment-research/blob/main/README.zh-CN.md) *(10★)* | [`skills/progressive-investment-research/`](./skills/progressive-investment-research/) |
| **Market Sizing** | [investment-ai-lab/modules/market-sizing](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing) | [`skills/market-sizing/`](./skills/market-sizing/) |
| **Position Thesis Monitor** | [investment-ai-lab/modules/position-thesis-monitor](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor) | [`skills/position-thesis-monitor/`](./skills/position-thesis-monitor/) |

---

### 快速安装

```bash
# 通过 skills.sh CLI 一键安装单个 Skill
npx skills add AlphaMao1/AlphaMao_Skills --skill creator-research-tracker
npx skills add AlphaMao1/AlphaMao_Skills --skill intuition-pumps
npx skills add AlphaMao1/AlphaMao_Skills --skill ui-showreel-forge

# 或克隆后将 skills/<name> 复制至 .claude/skills/ 或 .codex/skills/
git clone https://github.com/AlphaMao1/AlphaMao_Skills.git
```

---

### 对比与常见问题

| 维度 | 普通提示词合集 | AlphaMao Skills (`SKILL.md`) |
| :--- | :--- | :--- |
| **执行形态** | 单段静态提示词 | 多阶段协议 + 参考卡片、Schema、样例与校验脚本 |
| **确定性边界** | 由模型口算与猜测状态 | 本地脚本负责抓取/校验/脚手架，模型专注分析与判断 |
| **宿主兼容性** | 绑定单一聊天窗口 | 遵循开放 `SKILL.md` 标准，兼容 Claude Code / Codex / Antigravity / Cursor |

**常见问题（FAQ）**
- **支持哪些 AI Agent 宿主？** 支持所有兼容 `SKILL.md` 的宿主（Claude Code、OpenAI Codex、Antigravity、Cursor 及 `npx skills` CLI）。
- **开源协议是什么？** 本仓库统一采用 [MIT License](LICENSE)。
- **投研与估值类系统在哪里？** 请访问金融作品集主仓 [AlphaMao1/investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md)。

---

*更多开源 Agent 工作流与金融投研系统见 [github.com/AlphaMao1](https://github.com/AlphaMao1) · [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md) · 本仓采用 [MIT License](LICENSE) 开源。*
