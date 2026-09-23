# Position Thesis Monitor · Jev 持仓论点监控

把新闻、电话会、年报和日线行情持续放回你的持有理由，识别新证据、价格压力与尚待解释的分歧。这是一个可供 Agent 加载的 Skill，也提供可独立运行的 Python 命令行工具。

它适合需要长期跟踪公司、希望把日常筛选与深入研究分开的使用者。你可以先只给出标的与来源，再逐步补充投资假设；也可以用模拟模式回放历史事件。

[小红书视频：我把 Jev 接进了持仓监控 Skill](https://xhslink.cn/o/1TlpO5emmFE)

## 它怎样工作

| 环节 | 负责什么 |
| --- | --- |
| 程序 | 保存资料来源与公开时间；计算收益、回撤、均线、量能等指标；执行明确的风险条件；维护证据、任务和提醒状态。 |
| Jev | 对资料判断适用范围、证据性质和方向；对行情判断变化类型及其与投资假设的关系，返回结构化结果与置信度。 |
| 宿主 Agent / GPT | 对值得深入的问题核对原始来源，解释资料与行情的分歧，提出有证据的研究结论与下一步观察点。 |

资料和行情是并列输入。两路判断按投资假设与信息公开时间汇合：普通变化保留记录，有关证据进入复核，重要分歧组成研究任务，明确的行情风险条件可以直接产生提醒。同一标的同一监控日的相关问题会合并处理。

**当前实现范围：**程序、Jev 调用、证据归并、研究任务和提醒状态均有代码；深入研究由运行 Skill 的宿主 Agent 按 [研究闭环](references/review.md) 领取并回填，不是一个随安装自动运行的独立 GPT 服务。定时调度、真实行情来源和通知渠道需要使用者自行配置与验证。

## 安装与准备

需要 Python 3.11+、TypeSafe Jev API 访问权限，以及能读取 `SKILL.md` 的 Agent（如果要使用交互式研究流程）。核心运行器只使用 Python 标准库。Jev 集成当前固定到 `jev-1.13.0`，模型升级需要检查问题与返回结构。

在支持 Agent Skills 的客户端中安装本目录：

```text
帮我安装这个 Skill：https://github.com/AlphaMao1/AlphaMao_Skills/tree/main/skills/position-thesis-monitor
```

也可以克隆仓库，直接从本目录使用命令行。把持久工作区放在源码仓库之外；其中会保存计划、原始资料、模型判断和 SQLite 状态。通过运行环境提供 `TYPESAFE_API_KEY`，或者在工作区的 `.secrets/typesafe.env` 中放一行 `TYPESAFE_API_KEY=...`。不要将工作区或密钥提交到 Git。

运行 `check` 可以确认密钥已配置；它不测试远端 API 连通性，也不显示密钥。

## 五分钟试跑：模拟的一天

下面的 `examples/` 只包含人工构造的示例数据，不代表真实证券行情。先进入本 Skill 目录，选一个**位于 Git 仓库之外**的私有目录作为工作区；将命令中的 `<workspace>` 替换成该目录。

```bash
python scripts/ptm.py --workspace <workspace> plan examples/plan.json
python scripts/ptm.py --workspace <workspace> check
python scripts/ptm.py --workspace <workspace> cycle DEMO examples/market-cycle.json --as-of 2026-01-02T23:00:00-05:00
python scripts/ptm.py --workspace <workspace> day DEMO --date 2026-01-02
```

`plan` 建立模拟的持有理由和来源范围。`cycle` 读取当天的一条模拟行情，程序先计算可用指标，再调用 Jev；首次调用需要有效的 API Key，可能产生服务费用。`day` 输出当天实际收到的信息、程序与 Jev 的判断、研究任务及提醒。历史不足时，20 日均线等指标会显示缺口，运行器不会编造价格序列。

你可以在 `examples/plan.json` 中替换标的、假设、反证条件和来源，在新的私有工作区建立自己的案例。真实资料需要保留原始来源与公开时间；真实运行还需配置来源采集、持久化、定时调度和通知。

## 常用命令

```text
plan    导入或修订监控计划
capture 从已登记来源保存原文与采集凭据
ingest  持久化一条证据
run     处理待判断的资料
cycle   合并资料、行情及来源状态，执行一个监控周期
status  查看当前状态
day     查看一天实际发生的处理过程
claim / complete / defer / resume 领取、回填或延后研究任务
```

命令参数与恢复方式见 [执行与状态](references/runtime.md)。建档见 [建档与监控计划](references/intake.md)，资料与行情怎样合并见 [统一证据流](references/unified-evidence.md)，回放见 [回放与验收](references/replay.md)。[SKILL.md](SKILL.md) 是 Agent 的任务入口。

## 重要边界

- Jev 的置信度描述某个分类判断，不是投资胜率。价格变化可能使经营假设需要复核，但不会直接生成新的收入或毛利率事实。
- 风险条件产生关注和研究任务；工具不会自动下单。
- `simulation` 与真实运行分开；示例、历史回放和待完成的 GPT 研究不等于已部署的持续监控。
- 公开资料有采集范围与时间边界。不同公司的来源与数据质量需分别配置，运行状态中应保留缺口。

## 开发与贡献

```bash
python -B -m unittest discover -s tests
```

测试使用模拟响应，不需要 Jev API Key。提交问题或改进时，请提供可公开的最小复现输入，移除持仓、账户信息、密钥、原文中不适合公开的内容及本地运行状态。涉及 Jev 问题或接口的修改，请先阅读 [Jev 问题设计](references/jev-design.md) 并核对 TypeSafe 当前文档。

本 Skill 的代码与文档按 [MIT License](LICENSE) 发布。Jev 是 TypeSafe 提供的独立服务，使用时遵循其访问与服务条款。
