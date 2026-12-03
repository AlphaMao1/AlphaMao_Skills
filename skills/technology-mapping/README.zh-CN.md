# Technology Mapping（硬科技技术源流图谱）

[English](README.md) | **简体中文**

**看懂硬科技赛道的真实脉络——把零散论文、母体实验室与创业公司串成一张可核验的技术源流图谱与 16:9 汇报泳道图。**

> **源码主仓说明**：完整 `SKILL.md`、OpenAlex/Wikidata 查询脚本、双模态渲染器与公开案例统一维护于独立仓库 **[AlphaMao1/AlphaMao-technology-mapping →](https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.zh-CN.md)** *(60★)*。
>
> **[在线交互案例：Robot Atlas 机器人图谱 →](https://alphamao1.github.io/robot-atlas/)** — 收录 153 家公司、27 个技术主题与 350 条核验关联。

<p>
  <a href="https://github.com/AlphaMao1/AlphaMao-technology-mapping/blob/main/README.zh-CN.md"><img src="https://raw.githubusercontent.com/AlphaMao1/AlphaMao-technology-mapping/main/examples/exhibit_02_tech_mapping.png" alt="磁约束核聚变技术源流图谱示例" width="100%"></a>
</p>

## 为什么做这个 Skill

看未来科技和硬科技项目（核聚变、机器人、脑机接口、类脑芯片、量子计算等），**团队往往是最核心的判断**——一个团队过去真正做过什么，很大程度上决定了他们怎么选技术路线，也决定了公司未来站在产业链的什么位置。

只看融资新闻只能拿到一张扁平名单。**Technology Mapping** 同时做正向与逆向溯源（从奠基论文/实验室追到商业化公司，也从创业团队反查导师与大科学装置），把原本两三天的人工翻查压缩成半天可复核图谱，查不到出处就诚实标为待核验孤立节点，绝不脑补连线。

## 你会得到什么

- **双向硬科技溯源**——同时覆盖学术师承、国家实验室/大科学装置溢出与产学研连续创业。
- **一眼看清路线分化与团队匹配度**——把论文、实验室、关键人物与公司放进同一张图里判断谁最适合做这条路线。
- **一份数据，两种输出形态**——一键生成适合深研的全景研究图（Research Atlas）和适合投委会的 **16:9 汇报泳道图**。

## 快速安装

直接安装到 Claude Code、Codex、Cursor 或 Kiro：

```bash
npx skills add AlphaMao1/AlphaMao-technology-mapping
```

使用示例：

> *“帮我梳理磁约束核聚变赛道的技术源流与商业化图谱，涵盖核心母体实验室、主要技术路线分化以及中美代表团队。”*

---

## For AI Agents & Developers

- **独立源码仓库**：[`AlphaMao1/AlphaMao-technology-mapping`](https://github.com/AlphaMao1/AlphaMao-technology-mapping)
- **内置工具**：`scripts/academic_lookup.py`（OpenAlex + Wikidata P184，免付费 API Key）、`scripts/render_techmap.py`（Graphviz 全景图）、`scripts/render_techmap_slide.py`（16:9 汇报泳道图），附核聚变、脑机接口、类脑计算公开样例。

---

*隶属 [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md) 与 [AlphaMao_Skills](../../README.zh-CN.md) · [MIT License](../../LICENSE)。*
