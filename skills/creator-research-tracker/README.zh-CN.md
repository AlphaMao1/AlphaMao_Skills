# Creator Research Tracker

[English](README.md) | **简体中文**

**持续追踪 X、YouTube、播客与 Newsletter 硬核博主——把零散更新整理成中文追踪报告和待核验的研究线索，告别天天刷信息流。**

## 为什么做这个 Skill

关注海外高质量分析师、工程师或科技博主时，真正麻烦的不是“找不到人”，而是跟不住、容易漏，以及两周后完全忘了谁在什么时候提过哪条线索。

直接刷时间线噪音太大，X 自带机翻经常扭曲专业细节；而如果把博主的观点直接当成自己的判断抄进笔记，时间一长就会分不清“这是博主说的”还是“这是我自己验证过的”。

## 你会得到什么

- **干净的中文日/周更新报告**（`archive/creator-daily/<source>/<date>.md`），过滤情绪与水贴，保留原帖链接或视频时间戳。
- **区分「博主观点」与「你自己的判断」**——把有价值的线索路由进 `source-leads-index.md`、`companies/` 和 `open-questions.md` 等待核验，绝不直接覆写你的核心结论。
- **开箱可用的样例与工具**——内置 Serenity、RihardJarc 等跟踪配置示例及 YouTube 字幕抓取脚本。

## 快速安装

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill creator-research-tracker
```

使用示例：

> *“帮我整理 [某位博主] 最近一周在 X 和 YouTube 上的核心更新，输出中文报告，并标出哪些新论点值得进一步核验。”*

---

## For AI Agents & Developers

- **信源保真纪律**：拦截 X 自动机翻、未展开的搜索摘要与低质镜像页；支持本地 Chrome 会话、本地桥接或人工导出，完全脱离 PaiWork 绑定。
- **边界隔离**：外部信源只进入每日报告与线索队列，不静默覆盖用户的 `Current Model`。
- **完整协议**：详见 [`SKILL.md`](./SKILL.md) 及 `references/`、`fixtures/`、`scripts/` 目录。

---

*隶属 [AlphaMao_Skills](../../README.zh-CN.md) · 更多项目见 [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE)。*
