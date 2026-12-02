# UI Showreel Forge

[English](README.md) | **简体中文**

**把静态 UI 截图做成画风统一的产品宣传视频——解决可灵（Kling）/ Omni 图生视频跨镜头变色、变形与透视漂移问题。**

## 为什么做这个 Skill

试过把产品截图直接丢给 AI 视频模型做宣传片的人都踩过同一个坑：第一镜挺惊艳，切到第二镜设备边框、环境光和界面配色就悄悄变了，到第三镜已经完全不像同一个产品。

**UI Showreel Forge** 用一套**链式垫图（Chained Keyframe）**导演工作流解决跨镜漂移：让上一帧成为下一帧的物理视觉参考，先把干净的画面载体定稳，再叠加运镜与特效，最终编译成可直接粘贴给可灵 / Omni 使用的分镜导演脚本。

## 你会得到什么

- **完整产品 Showreel 分镜规划**——直接从你的原始 UI 截图规划节奏与镜头衔接。
- **跨镜头稳定的关键帧提示词**——牢牢锁住设备外形、材质、布光与透视关系，不再让模型每切一镜就自由发挥。
- **开箱即用的视频模型导演脚本**——输出带运镜方式、时长节奏与转场提示的结构化脚本，适配可灵 / Omni 图生视频工作流。

## 快速安装

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill ui-showreel-forge
```

使用示例：

> *“这是我产品的 4 张界面截图，帮我策划一条 20 秒的产品演示 Showreel，用链式垫图法生成连贯关键帧和可灵导演脚本。”*

---

## For AI Agents & Developers

- **链式垫图与建立帧/效果帧配对**：先锁定 UI 载体一致性，再逐镜串联运镜与视觉转场。
- **完整协议**：详见 [`SKILL.md`](./SKILL.md) 与 `references/` 目录。

---

*隶属 [AlphaMao_Skills](../../README.zh-CN.md) · 更多项目见 [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE)。*
