# Position Thesis Monitor（持仓论点监控）

[English](README.md) | **简体中文**

**把新闻、电话会、财报和日线行情持续放回你的原始买入逻辑里检验——在日常波动与噪音中守住真正该关注的证据变化与反证信号。**

> **源码主仓说明**：为避免多仓维护重复代码，完整 `SKILL.md`、Python 命令行工具（`scripts/ptm.py`）与测试套件统一维护于 **[investment-ai-lab/modules/position-thesis-monitor →](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor)**。下面可直接一键安装。

## 为什么做这个 Skill

持有一只股票超过半年后，每天的涨跌与满屏资讯很容易把最初的买入逻辑冲淡：要么基本面已经证伪却在不断找新理由自我安慰，要么被毫不相干的短期噪音吓得草率卖出。

**Position Thesis Monitor** 把“日常筛选”与“深入研究”分开：把公告、纪要、新闻和日线行情并列汇入同一时间轴，严格对照你写下的持有假设和风险阈值做筛查，只把真正有分歧或触及核心论点的变化推成待办研究任务。

## 你会得到什么

- **资料流与行情流统一对齐**——一眼发现“股价剧烈异动但缺乏基本面支撑”或“基本面出新证据但市场尚未定价”的关键分歧。
- **程序算指标，AI 判相关性，人掌握决策**——程序负责存证、收益/回撤/均线/量能计算与明确风险条件；AI 负责判断证据性质、方向及与买入逻辑的关系；需要深挖的议题交由宿主 Agent 核对原出处。
- **支持历史回放与模拟试跑**——无需一上来接全套实时推送，可先用样例或历史事件走通一整套监控与复盘流程。

## 快速安装

直接安装到 Claude Code、Codex、Cursor 或 Kiro：

```bash
npx skills add AlphaMao1/investment-ai-lab --skill position-thesis-monitor
```

使用示例：

> *“帮我为 [目标标的] 建立一份持仓监控计划，录入我的核心买入假设、反证条件与主要信源，并对本周新公告与行情变动跑一次复核。”*

---

## For AI Agents & Developers

- **唯一源码主源**：[`AlphaMao1/investment-ai-lab/modules/position-thesis-monitor`](https://github.com/AlphaMao1/investment-ai-lab/tree/main/modules/position-thesis-monitor)
- **运行栈**：Python 3.11+ 标准库命令行（`scripts/ptm.py` 支持 `plan` / `capture` / `ingest` / `run` / `cycle` / `status` / `day` / `claim` / `complete`）+ TypeSafe Jev 分类 + 宿主 Agent 深入研究闭环。只产出提醒与研究任务，绝不自动下单。

---

*隶属 [investment-ai-lab](https://github.com/AlphaMao1/investment-ai-lab/blob/main/README.zh-CN.md) 与 [AlphaMao_Skills](../../README.zh-CN.md) · [MIT License](../../LICENSE)。*
