<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner_light.png">
  <img alt="AlphaMao Skills" src="./assets/banner_light.png" width="100%">
</picture>

[English](README.md) | **简体中文**

**从真实日常工作流里长出来的开源 AI Agent Skills——把宠物照片变成真 3D 立体全息闪卡与电子卡册、把复杂合同拆成状态机穷举死锁与锁死区、持续追踪优质博主不漏信号、用直觉泵拆解卡壳难题、把一本书/一门课变成不会断片的持久学习空间、把静态 UI 截图做成画风统一的演示视频，甚至帮你挑对电影院和影厅。**

> 找基本面投研与建模工具？请直接看 **[research-studio](https://github.com/AlphaMao1/research-studio/blob/main/README.zh-CN.md)**（[在线沙箱](https://research-studio-856206696998.us-central1.run.app)）、**[AlphaMao-technology-mapping](https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.zh-CN.md)**，以及金融总入口 **[investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md)**。

---

## 挑选适合你的 Skill

| Skill | 什么时候用它 | 文档与目录 |
| :--- | :--- | :--- |
| **Pet 3D Holo Card（宠物真 3D 立体全息闪卡）** | 用 1–2 张宠物实拍照片，结合 Nano Banana 3 的语义分层、多帧一致性与 1:1 法线贴图能力，制作 4×MSAA WebGL2 真 3D 宝可梦级全息闪卡（支持双态 5 帧变脸破窗 & 实时手电筒法线扫光）与 3D 皮革翻页卡册（[在线试玩](https://alphamao1.github.io/AlphaMao_Skills/)）。 | [`skills/pet-3d-holo-card/`](./skills/pet-3d-holo-card/README.zh-CN.md) |
| **Contract State Machine（复杂合同状态机审查）** | 并购、投融资 SPA/SHA、分期打款与共管回购协议来回改了几轮，靠人脑已经模拟不完所有路径——自动清洗 Word 修订痕与批注，用零依赖 Python 状态机穷举全路径、标出断链死胡同与对手锁死区，并把改稿补丁写回代码回归验证（内置马斯克 440 亿美元收购推特可复现盲测案例）。 | [`skills/contract-state-machine/`](./skills/contract-state-machine/README.zh-CN.md) |
| **Creator Research Tracker** | 你在 X、YouTube、播客或 Newsletter 上长期关注几位硬核博主——把他们的持续更新自动整理成中文追踪报告与待核验研究线索，告别刷信息流。 | [`skills/creator-research-tracker/`](./skills/creator-research-tracker/README.zh-CN.md) |
| **Intuition Pumps（直觉泵）** | 思考卡壳、被似是而非的论证绕晕，或 AI 一直在浅层打转——从丹尼特《直觉泵》77 个思考工具里匹配最对症的工具直接破局。 | [`skills/intuition-pumps/`](./skills/intuition-pumps/README.zh-CN.md) |
| **UI Showreel Forge** | 用静态 UI 截图让 AI 生成产品宣传片时，画面经常切一镜就变色变形——通过链式垫图锁定视觉一致性，输出可直接喂给可灵/Omni 的导演脚本。 | [`skills/ui-showreel-forge/`](./skills/ui-showreel-forge/README.zh-CN.md) |
| **Notion Course Pack Init** | 让 AI 教你读一本书或学一门课，一换新对话就失忆——把整本书、论文集或课程文稿拆成 8 页 Notion 持久学习工作区，跨周跨月接着学。 | [`skills/notion-course-pack-init/`](./skills/notion-course-pack-init/README.zh-CN.md) |
| **Stanford Vibe Coding Course** | 自学斯坦福 CS146S（*The Modern Software Developer*）——提供按周推进的学习路线、间隔复习、Obsidian 笔记模板与结构化作业点评。 | [`skills/stanford-vibe-coding-course/`](./skills/stanford-vibe-coding-course/README.zh-CN.md) |
| **Pick Movie Theater** | 纠结一部电影到底值不值得跑远看 IMAX、杜比影院、CINITY 还是 LED——同时核验影片真实制式、具体影厅硬件与实时场次，给出推荐影院和选座区。 | [`skills/pick-movie-theater/`](./skills/pick-movie-theater/README.zh-CN.md) |
| **Serenity Thesis Tracker** | 在 PaiWork 环境下长期追踪 `@aleabitoreddit`（Serenity）——把零散推文拆成可核验论点、公司档案与供应链关联的日/周报。 | [`skills/serenity-thesis-tracker/`](./skills/serenity-thesis-tracker/README.zh-CN.md) |

## 快速安装

支持 Claude Code、Codex、Cursor、Kiro 等任意兼容 `SKILL.md` 的 Agent：

```bash
# 通过 skills.sh 一键安装单个 Skill
npx skills add AlphaMao1/AlphaMao_Skills --skill pet-3d-holo-card
npx skills add AlphaMao1/AlphaMao_Skills --skill contract-state-machine
npx skills add AlphaMao1/AlphaMao_Skills --skill creator-research-tracker
npx skills add AlphaMao1/AlphaMao_Skills --skill intuition-pumps
npx skills add AlphaMao1/AlphaMao_Skills --skill ui-showreel-forge

# 或克隆后把 skills/<name> 放进 Agent 的 skills 目录
git clone https://github.com/AlphaMao1/AlphaMao_Skills.git
```

---

## 金融投研类 Skills（独立维护源码）

为避免同一技能多仓拷贝代码导致漂移，以下 4 个投研 Skill 的源码统一维护在独立仓或 `investment-ai-lab`；但本仓对应目录均保留**完整介绍与一键安装命令**，点进去即可直接了解并安装：

| Skill | 完整介绍与安装 | 源码主仓 |
| :--- | :--- | :--- |
| **Technology Mapping** | [`skills/technology-mapping/`](./skills/technology-mapping/README.zh-CN.md) | [AlphaMao1/AlphaMao-technology-mapping](https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.zh-CN.md) *(60★)* |
| **Progressive Investment Research** | [`skills/progressive-investment-research/`](./skills/progressive-investment-research/README.zh-CN.md) | [AlphaMao1/progressive-investment-research](https://github.com/AlphaMao1/progressive-investment-research/blob/main/README.zh-CN.md) *(10★)* |
| **Market Sizing** | [`skills/market-sizing/`](./skills/market-sizing/README.zh-CN.md) | [investment-ai-lab/modules/market-sizing](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing) |
| **Position Thesis Monitor** | [`skills/position-thesis-monitor/`](./skills/position-thesis-monitor/README.zh-CN.md) | [investment-ai-lab/modules/position-thesis-monitor](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor) |

---

## For AI Agents & Developers

### 工作流版图

```mermaid
flowchart LR
    subgraph RT["1. 信息追踪与思维工具"]
      CRT["creator-research-tracker<br/>博主更新增量追踪"]
      IP["intuition-pumps<br/>《直觉泵》77 个思考工具"]
      STT["serenity-thesis-tracker<br/>PaiWork 论点与公司台账"]
    end
    subgraph SK["2. 学习与知识系统"]
      NCP["notion-course-pack-init<br/>8 页 Notion 持久学习区"]
      SVC["stanford-vibe-coding-course<br/>Stanford CS146S 学习系统"]
    end
    subgraph MU["3. 视觉生产与决策审查工具"]
      P3D["pet-3d-holo-card<br/>宠物真 3D 立体全息闪卡与电子卡册"]
      CSM["contract-state-machine<br/>复杂合同状态机死锁与锁死审查"]
      USF["ui-showreel-forge<br/>链式垫图 UI 演示视频"]
      PMT["pick-movie-theater<br/>影院、影厅与选座决策"]
    end
    FIN["investment-ai-lab<br/>金融投研工具总入口 ->"]

    RT -. "金融投研工作流" .-> FIN
```

### 工程实现原则

- **完整工作流而非零散提示词**：每个 Skill 定义清晰的适用边界、按需加载的参考卡片（渐进式披露）与结构化交付物。
- **脚本做机械活，模型做判断**：字幕抓取、制式核验、Notion 回读校验与单元测试均由本地脚本完成，减少模型幻觉。
- **开放 `SKILL.md` 标准**：兼容 Claude Code、OpenAI Codex、Cursor、Kiro 等主流 Agent 宿主。

### 常见问题（FAQ）

- **支持哪些 AI Agent？** 所有兼容开放 `SKILL.md` 规范的宿主（Claude Code、OpenAI Codex、Cursor、Kiro 及 `npx skills` CLI）。
- **可以免费商用或二次修改吗？** 可以，统一采用 [MIT License](LICENSE) 开源。
- **投研工作台、反向估值和市场测算在哪里？** 见 [AlphaMao1/research-studio](https://github.com/AlphaMao1/research-studio/blob/main/README.zh-CN.md) 与 [AlphaMao1/investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md)。

---

*更多开源项目见 [github.com/AlphaMao1](https://github.com/AlphaMao1) · [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md) · [MIT License](LICENSE)。*
