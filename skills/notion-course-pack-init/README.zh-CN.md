# Notion Course Pack Init

[English](README.md) | **简体中文**

**告别“让 AI 教一本书，换个对话就失忆”——把任意书籍、课程、论文集或文稿初始化成 8 页结构化 Notion 持久学习空间，跨周跨月接着学。**

## 为什么做这个 Skill

让 AI 当私教带你读一本书或学一门课，第一晚体验往往很好，但到了第三天一开新对话，进度断了、笔记散了、哪些概念真懂哪些还模糊全忘了，AI 只能靠猜接着讲。

**Notion Course Pack Init** 先通读你的真实学习材料，再在 Notion 里建好一套完整的 8 页学习工作区，让后续每一轮学习都能从上次停下的地方精准接续。

## 你会得到什么

- **一套分工清晰的 8 页 Notion 学习空间**——把课程首页、课程地图、学习画像与进度、资料覆盖度、每次学习记录与笔记收件箱拆得明明白白。
- **基于真实材料规划，不凭空编大纲**——先通读你提供的书籍、论文或字幕文稿，再校准学习路线。
- **建完回读校验再交接**——自动回读刚创建的 Notion 页面，确认结构与页面关联完整无误后再进入日常教学循环。

## 快速安装

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill notion-course-pack-init
```

使用示例：

> *“把这几份课程讲义和 PDF 初始化成一套 Notion Course Pack，方便我接下来每周学两次、持续追踪掌握进度。”*

---

## For AI Agents & Developers

- **8 页职责分离**：Course Home、Runtime Snapshot、Course Map、State & Profile、Sources & Coverage、Sessions、Notes Inbox、Maintenance。
- **回读校验门禁**：写入后自动回读 Notion 页面并通过 `scripts/` 校验结构完整性。
- **完整协议**：详见 [`SKILL.md`](./SKILL.md) 及 `references/`、`assets/`、`scripts/` 目录。

---

*隶属 [AlphaMao_Skills](../../README.zh-CN.md) · 更多项目见 [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE)。*
