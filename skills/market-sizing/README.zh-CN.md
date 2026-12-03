# Market Sizing（市场规模测算）

[English](README.md) | **简体中文**

**建立一份公式联动、假设可追溯、随时可调参数的 Excel TAM/SAM/SOM 市场规模模型——拒绝拍脑袋写死数字，拒绝伪精确。**

> **源码主仓说明**：为避免多仓库维护重复脚本，完整 `SKILL.md`、Excel 生成器与公式校验脚本统一维护于 **[investment-ai-lab/modules/market-sizing →](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing)**。下面直接提供一键安装命令，无需多次跳转。

<p>
  <a href="https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing"><img src="https://raw.githubusercontent.com/AlphaMao1/investment-ai-lab/main/showcase/exhibit_04_market_sizing.png" alt="Market Sizing Excel 核心结论页示例" width="100%"></a>
</p>

## 为什么做这个 Skill

做投资估 TAM、做产品看市场空间、做战略看增长天花板，市场规模估算本身的核心逻辑并不复杂——就是费米（Fermi）层层拆解。真正让人头疼的是三件事：

1. 数据散落在财报、白皮书、统计局和行业报告里，东拼西凑耗时耗力；
2. 算完第一版想改个渗透率或客单价假设，公式容易断链、到处留着写死的常数；
3. 汇报时别人追问一句「这个 20% 怎么来的」，你得把整个推演从头捋一遍。

**Market Sizing** 的目标不是制造“算得很精准”的幻觉——市场规模本来就是量级判断。它解决的是**完整度与可复盘性**：先锁死市场边界，再交付一套全公式驱动的 Excel 模型和配套说明文档，改任何假设全表联动刷新。

## 你会得到什么

- **先锁清五维市场边界，再动笔算账**——先明确产品范围、地理口径、买单主体、时间周期与计量单位，不把两套不同口径混进一个数。
- **首页即「核心结论」的全公式 Excel**——打开 Sheet 1 一眼看清逐年 TAM/SAM/SOM 与子市场构成，所有核心结果由 Excel 公式承载，改参数实时重算。
- **每条数据有出处、每个假设有逻辑**——自动沉淀 `source card` 与 `assumption ledger`，拒绝出现没有上下文的“裸比例”（如直接拍一个 `5%` 渗透率）。
- **主模型 + 交叉验证 + 确定性情景测试**——支持自下而上、自上而下、替代法、价值链法与价值基础法；用交叉验证发现口径差异，用清晰的悲观/基准/乐观情景和敏感性分析替代黑盒蒙特卡洛。

## 快速安装

直接安装到 Claude Code、Codex、Cursor 或 Kiro：

```bash
npx skills add AlphaMao1/investment-ai-lab --skill market-sizing
```

使用示例：

> *“帮我建立中国商业猫粮市场 2025–2030 年的 TAM/SAM/SOM Excel 模型，采用养猫数量 × 年消费自下而上测算，并用宠物市场总盘做自上而下交叉验证，给出完整数据出处和敏感性情景。”*

---

## For AI Agents & Developers

- **唯一源码主源**：[`AlphaMao1/investment-ai-lab/modules/market-sizing`](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/market-sizing)
- **内置脚本与参考**：`scripts/report_generator.py`（全公式 Excel 生成器）、`scripts/workbook_qa.py`（断链与硬编码常数质检）、`references/`（五类费米拆解模式与常见行业模板）。

---

*隶属 [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md) 与 [AlphaMao_Skills](../../README.zh-CN.md) · [MIT License](../../LICENSE)。*
