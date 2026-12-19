# Contract State Machine（复杂合同状态机审查）

**简体中文** | [English](README.en.md)

**别再让 AI 靠读文章凭感觉列合同风险——把复杂交易协议拆成可执行的状态机，暴力穷举所有可能的事件顺序，提前揪出合同中间的断链死胡同与对手单方锁死区，并把改稿补丁写回代码验证归零。**

![马斯克 440 亿美元收购推特合同状态机穷举与补丁归零回归演示](./assets/demo_fsm_audit.gif)

## 为什么做这个 Skill

当一笔并购协议、投融资 SPA/SHA、分期打款、共管户或回购对赌文件来回改过四五轮后，传统人工审稿和直接丢给 AI 读文本都会撞上两道硬墙：

1. **条款前后嵌套，光读下来就很费劲**——Word 增删痕、批注、交叉引用、前言或签署页里的个人直签绑责很容易被肉眼扫漏；
2. **靠人脑根本模拟不完所有组合路径**——人只能检查自己想得到的情况，而真正的交易事故往往出在两三个条件撞在一起的死角：比如第一笔钱打出去了、后面某一步没执行好，结果合同里既没有办法继续往下推进，也没有办法单方把钱退回来。

**Contract State Machine** 把形式化验证思路做成了一个轻量、零外部依赖的开源 Skill：先用脚本做确定性静态清洗与核对，再把合同核心条款拆成节点、开关与控制主体交给 Python 引擎穷举全路径，自动标出**结构断链死锁**和**对手单方锁死区**，最后把改稿方案写回模型重跑，用确定性回归证明风险真的降为零。

## 真实公开案例：马斯克 440 亿美元收购推特合并协议

仅输入 **2022 年 4 月 25 日 SEC 公开披露的签约版原合同**（不给任何 5–10 月的事后新闻或起诉书），站在买方立场执行盲测：

- **1 分钟可复现状态机**：运行 [`examples/twitter_musk_2022/fsm_spec.json`](./examples/twitter_musk_2022/fsm_spec.json) 可直接复现 **`239` 个可达状态、`130` 条终局路径**（仅 `32` 条正常交割，`88` 个状态主动权锁在卖方手里，`40` 条路径彻底失控），施加改稿补丁后锁死态与失控路径全部归 **`0`**。
- **完整零剧透盲测实跑报告**：直接查看 [`examples/twitter_musk_2022/sample_blind_report.md`](./examples/twitter_musk_2022/sample_blind_report.md)——在独立干净上下文下直接跑出的完整中文交付报告，精准挖出前言直签刺穿壳公司、10 亿美元分手费开关单边归卖方、第 7.2 条重大不利变化超高门槛、第 6.8 条禁贬损反杀第 8.1 条并形成 6 处双方互违断链死锁、特拉华 vs 纽约双法院撕裂、特斯拉 20% 质押率补仓挤压，甚至顺手抓出原版 SEC 协议里真实的失效条款引用 `Section 5.12`。

```bash
# 1 秒复现马斯克收购推特全生命周期状态机、护栏单点变异自检与补丁回归（仅需 Python 3.10+ 标准库）
python scripts/verify_contract_fsm.py --spec examples/twitter_musk_2022/fsm_spec.json --mutate-guards

# 导出剥离自然语言标签的纯逻辑 JSON，用于无上下文盲回译对账
python scripts/verify_contract_fsm.py --spec examples/twitter_musk_2022/fsm_spec.json --strip-for-backtranslation --no-patch

# 验证样例盲测报告通过人话交付门禁
python scripts/lint_report.py --report examples/twitter_musk_2022/sample_blind_report.md
```

## 快速安装

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill contract-state-machine
```

使用示例：

> *“用 contract-state-machine 站在投资方立场审查这份增资协议和股东协议。先清洗 Word 修订痕迹与批注，穷举所有打款与退出路径，找出卡在中间的断链死锁，并给出最小改稿补丁做回归验证。”*

---

## For AI Agents & Developers

- **四层确定性流水线（`L1 -> L4`）**：
  - `scripts/extract_and_lint.py` — L1 静态清洗与校验（支持 `.docx` 去除 `<w:del>`、保留 `<w:ins>`、抽取 `<w:comment>`，兼容 `.htm/.txt/.md`；校验条款编号、断裂引用、金额/比例/日期锚点、空白占位符与前言/签署页个人直签范围）。
  - `references/modeling_checklist.md` — L2 八阶段全生命周期抽取清单，强制拆分交割条件 / 解约权 / 违约救济，并单列人工商业决策区。
  - `scripts/verify_contract_fsm.py` — L3 声明式 JSON 状态机校验引擎（零 `eval()` 安全求值、有界 BFS、全终局分布表、结构性断链死锁检测、反向不动点对手锁死区吸引子、0 命中死分支与规则触发/拦截覆盖统计、`--mutate-guards` 护栏单点变异空洞性自检、`--strip-for-backtranslation` 去标签盲回译导出，以及 `--patch` 回归对比）。
  - `scripts/lint_report.py` — L4 人话交付门禁，自动拦截裸露规则编号、`snake_case`/全大写枚举、未展开英文缩写、未翻译生涩黑话及主观心理揣测。
- **零第三方依赖 + 单元测试**：纯 Python 3.10+ 标准库，在 Skill 根目录运行 `python -m unittest discover -s tests -v` 即可全量自检。
- **完整协议**：详见 [`SKILL.md`](./SKILL.md) 与 [`examples/twitter_musk_2022/README.md`](./examples/twitter_musk_2022/README.md)。

---

*隶属 [AlphaMao_Skills](https://github.com/AlphaMao1/AlphaMao_Skills) · 更多项目见 [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE)。*
