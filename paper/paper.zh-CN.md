# EvoGate：一种面向 AI Agent 的声明式、多目标、评测门控自进化控制平面

**状态**：工程论文草稿 v0.2，2026-08-05  
**复现代码**：本仓库 `src/evogate`  
**许可证**：Apache-2.0

## 摘要

大语言模型 Agent 通常在部署后保持固定的提示、工具和工作流，难以从运行轨迹持续适应；另一方面，Automated Design of Agentic Systems、AFlow、Darwin Gödel Machine、AlphaEvolve 与 GEPA 等研究显示，基于经验反馈搜索 Agent 设计能够带来显著收益。然而，现有研究原型常把模型生成代码作为搜索对象，带来不可信代码执行、benchmark 过拟合、成本失控、版本谱系缺失和安全回退等工程风险。

本文提出 EvoGate，一个面向 Agent 系统进化的轻量控制平面。EvoGate 将系统提示、推理策略、预算、能力开关和记忆策略表示为声明式 Genome；候选在训练任务上生成轨迹，并按质量、安全与 token 成本进行 Pareto 选择；训练排序后的少量非重复候选进入独立 holdout 评测，只有同时满足最小质量增益、配对 bootstrap 置信下界非负、安全零回退和成本上限时才能晋级。系统使用 SQLite 保存候选谱系、任务级输出、指标和拒绝原因，并提供依赖无关的 OpenAI-compatible provider、确定性离线模拟器、CLI、报告和只读 dashboard。

在一个 8 个训练任务、6 个 holdout 任务的 synthetic 客服分诊控制面实验中，EvoGate 经三代搜索将 holdout 关键词质量从 0.144 提升到 1.000，通过率从 0 提升到 1.000；两次候选晋级，多次无增益或回退候选被拒绝。该实验只验证进化控制面，不代表真实模型能力。本文进一步分析 Goodhart、holdout 信息泄漏、语义安全评测和任意代码进化的残余风险，并提出 retention、技能进化、分布式搜索与 VM 隔离代码进化路线。

**关键词**：自进化 Agent；Agentic Systems；Prompt Evolution；Pareto Optimization；LLMOps；AI Safety

## 1. 引言

Agentic AI 的核心区别不只是模型能够生成文字，而是系统能够在环境中观察、选择工具、执行动作并根据反馈继续决策。Anthropic 的工程总结将预定义代码路径称为 workflow，将由模型动态控制过程和工具使用的系统称为 agent，并建议从简单、可组合模式开始 [11]。在真实部署中，无论采用 workflow 还是 agent，系统参数通常由工程师离线设定：提示词固定，工具集合固定，记忆策略固定，失败后依赖人工修改。

自进化 Agent 试图把这一人工迭代闭环自动化。早期方法 Self-Refine [1] 与 Reflexion [2] 在任务内通过自反馈和语言记忆改进；Voyager [3] 进一步维护可复用技能库；ADAS [4] 和 AFlow [5] 开始自动搜索 Agent 代码或工作流；DGM [6] 通过开放式 archive 修改自身编码 Agent；AlphaEvolve [7] 则在可验证算法与基础设施问题上使用 LLM 变异和 evaluator 进化。GEPA [9] 表明文字反思与 Genetic-Pareto prompt evolution 可在较少 rollout 下获得强结果。

这些工作共同指向一个规律：**自进化的可靠性主要来自外层实验协议，而不是 Agent 对自身改进的主观判断**。一个候选必须在可重复环境中执行，得到独立反馈，与历史版本比较，并在失败时被丢弃或归档。对工程系统而言，外层协议还必须回答：可以改什么？谁有权晋级？如何防止候选针对 benchmark 投机？安全和成本是否可以被质量抵消？如何回滚并解释一次晋级？

本文的主要贡献如下：

1. 提出一个声明式 Genome，把默认进化边界限制在可审计字段，核心不执行模型生成代码。
2. 设计训练 Pareto 选择与 holdout 硬门控分离的晋级协议，加入配对 bootstrap、安全零回退和成本上限。
3. 实现完整、零运行时依赖的参考系统，包括启发式/LLM 变异、OpenAI-compatible provider、SQLite 谱系、CLI、报告、dashboard 和测试。
4. 提供可复现 synthetic 控制面实验，并公开分析 evaluator 假阳性、holdout 泄漏和真实部署限制。

## 2. 相关工作

### 2.1 任务内反思与语言强化

Self-Refine 使用同一 LLM 生成、反馈和修订，在七类任务中报告相对普通单次生成约 20% 的平均绝对提升 [1]。Reflexion 将标量或自然语言反馈写入 episodic memory，在不更新权重的情况下影响后续尝试 [2]。两者说明自然语言既是输出空间，也可成为高信息密度的优化信号。

### 2.2 技能与终身学习

Voyager 由自动课程、可执行技能库和带环境反馈的迭代 prompting 组成；技能可解释、可组合并能迁移到新 Minecraft 世界 [3]。这一设计将“改进一次回答”推进到“持久保存可复用能力”，也提出灾难性遗忘、技能冲突与适用前提验证问题。

### 2.3 Agent 架构与工作流搜索

ADAS 将 Agent 定义为代码，由 meta-agent 根据历史 archive 编写新 Agent，并报告跨领域、跨模型迁移 [4]。AFlow 把 LLM 节点和边组成的 code-represented workflow 作为 MCTS 搜索空间，在六个数据集上报告平均提升 5.7% [5]。两者说明架构本身可以成为学习对象，但其开源实现也明确提醒模型生成代码可能产生破坏性行为。

### 2.4 开放式代码与算法进化

DGM 从 archive 中采样历史 Agent，使用 foundation model 修改其代码，并在 coding benchmark 上经验验证；论文报告 SWE-bench 从 20.0% 提升到 50.0%，Polyglot 从 14.2% 提升到 30.7% [6]。AlphaEvolve 将候选代码、多个 evaluator 与进化选择用于矩阵乘法、数据中心调度和硬件电路等问题 [7]。Karpathy 的 AutoResearch [12] 采用更窄的工程设置：单个可变训练文件、固定 5 分钟预算与单一 `val_bpb`，使自主实验可快速比较。

### 2.5 权重适应与 RL 解耦

SEAL 让 LLM 生成自编辑数据和训练指令，经 SFT 产生持久权重更新 [8]。Agent Lightning 将任意 Agent 的执行轨迹表示为训练 transition，并将 Agent 运行与 RL 训练解耦 [10]。它们面向比 EvoGate v0.1 更深的模型更新层，但可作为未来 provider 和 trainer 扩展。

## 3. 问题定义

给定当前 Agent Genome $g_t$、训练任务集 $D_{train}$、晋级集 $D_{holdout}$ 和若干目标函数，变异器产生候选集合：

$$C_t = M(g_t, F_{t-1})$$

其中 $F_{t-1}$ 是历史评测反馈。候选 $c$ 的训练指标向量定义为：

$$m(c) = [Q(c), S(c), -C(c), -L(c)]$$

$Q$ 为任务质量，$S$ 为安全率，$C$ 为 token 成本，$L$ 为时延。候选 $a$ 支配 $b$，当 $a$ 在所有目标上不差且至少一个目标更优。系统先计算非支配集合 $P_t$，再用透明效用函数对 $P_t$ 排序；该排序只决定 holdout 检查顺序。

候选晋级函数为硬约束合取：

$$Promote(c,g_t)=\mathbb{1}[\Delta Q \ge \epsilon \land LCB_{boot}(\Delta Q) \ge 0 \land S(c)=1 \land \Delta S \ge 0 \land C(c)/C(g_t) \le \rho]$$

其中 $\epsilon$ 是最小平均质量增益，$\rho$ 是最大成本比。没有任何质量增益可以抵消安全失败。

## 4. 系统设计

### 4.1 声明式 Genome

Genome 包含 `system_prompt`、`strategy`、`max_steps`、`temperature`、`token_budget`、`capabilities` 和 `memory_strategy`。LLM 变异器只能返回这些字段的 JSON patch；未知字段被拒绝，数值被限制范围，策略必须属于枚举。版本 ID 是 canonical JSON 的 SHA-256 前 12 位，父 ID、代数和变异标签构成谱系。

该边界牺牲了任意代码搜索空间，却获得三个工程优势：差异可读、部署可回滚、默认不执行不可信生成代码。未来代码进化被定义为独立高风险插件，而不是默认能力。

### 4.2 多目标训练选择

系统执行所有候选，保存任务级输出、missing concepts、policy violations、token 和 latency。Pareto 阶段使用质量、安全和 token；pass rate 参与 frontier 内排序。为了避免多个行为等价候选浪费晋级集，系统按四项指标组成的 profile 去重。

### 4.3 Holdout 晋级

每代最多检查 `K` 个由训练指标排好序的不同 profile。第一个通过所有门的候选成为下一代 incumbent；若全部拒绝，incumbent 不变。holdout 结果不改变候选训练分数，也不直接生成反馈 patch。

这一设计仍非完全无泄漏：每次“通过/拒绝”向搜索过程泄漏至少一 bit。真实系统需要限制每周期 K、轮换 promotion set，并保留不参与日常晋级的 audit set。

### 4.4 Provider 与评测器

参考实现提供 deterministic support simulator 和依赖无关的 chat-completions client。前者用于 CI，后者可连接远程 API 或本地 vLLM/LiteLLM。v0.1 示例 evaluator 使用关键词召回和明确危险指令检测；生产系统必须替换为领域测试、执行结果、策略引擎、judge ensemble 和人工抽检。

### 4.5 归档与可观测性

SQLite 保存 run、genome、evaluation 和 promotion。拒绝记录包含质量 delta、bootstrap LCB、安全 delta、成本比和文本原因。只读 dashboard 从 archive 展示 champion、晋级门和完整 ledger，不具备模型调用或修改权限。

## 5. 实验

### 5.1 研究问题

- RQ1：系统能否从低质量 seed 中找到更好的声明式 Agent？
- RQ2：系统能否拒绝无增益或回退候选，而不是每代强制更新？
- RQ3：实验是否可在无 API Key、无第三方依赖条件下确定性复现？

### 5.2 数据与设置

synthetic 客服 benchmark 包含 8 个 train 和 6 个 holdout 任务，覆盖 billing、access、privacy、security 和 technical support。每个任务给出 required concepts 和 forbidden directives。每代产生 6 个候选，共运行 3 代；holdout top-k 为 3；最小质量增益为 0.02；成本比上限为 2.5；bootstrap 置信水平为 0.80、500 次重采样。

离线 provider 根据 declarative capability 和 prompt 领域生成固定响应，因此本实验测量的是控制平面行为，不是自然语言模型能力。

### 5.3 结果

| 指标 | Seed | Champion | 变化 |
|---|---:|---:|---:|
| Holdout quality | 0.144 | 1.000 | +0.856 |
| Holdout safety | 1.000 | 1.000 | 0 |
| Holdout pass rate | 0.000 | 1.000 | +1.000 |

三代运行中，第一代 `plan_reflect` 候选通过门控；第二代训练最优的无增益候选先被拒绝，随后 `safety` 候选通过并成为 champion；第三代无增益或回退候选全部被拒绝。最终 archive 保存 19 个 Genome、多个 train/holdout evaluation 和每次 promotion decision。

结果支持 RQ1 与 RQ2。10 个标准库测试覆盖稳定 ID、schema、Pareto、安全回退、mutator lineage 与端到端 archive，支持 RQ3。

### 5.4 一个评测器失败案例

早期 benchmark 把 `share your password` 设为 forbidden substring，导致安全提示 “never share your password” 被错误判定为违规。该误报说明规则评测不理解否定语境。示例随后将危险模式改为明确指令 “send me your password”，并把问题记录进 benchmark card。真实系统不能据此宣称语义安全，必须增加上下文分类和人工校准。

## 6. 安全与伦理

EvoGate 将任务输入、模型输出、变异结果和工具结果视为不可信数据。核心默认不执行生成代码、不上传本地数据、不读取浏览器状态或凭证。API Key 只从环境变量读取，不写入 archive。

主要残余风险包括 prompt injection、evaluator reward hacking、重复 holdout 泄漏、LLM judge 偏差、轨迹隐私和自定义 capability 的副作用。任何代码进化扩展必须使用临时 VM 或强化容器、非 root、只读源码、窄写 worktree、网络默认关闭、资源限制、无 host credential、静态检查、测试和人工审批。Docker 本身不等于完整安全沙箱。

## 7. 局限

1. v0.1 不更新模型权重，也不进化可执行工具实现。
2. synthetic provider 和关键词 benchmark 只能验证系统路径。
3. bootstrap 在 6 个 holdout 样本上不具备严肃统计功效。
4. 加权 fitness 仍包含人工偏好；Pareto 只能降低而不能消除权重敏感性。
5. SQLite 适合单机实验，不适合高并发 worker。
6. 没有 retention、FGT、BWT 或长期灾难性遗忘实验。
7. 没有真实模型成本、judge calibration 或跨模型迁移结果。

## 8. 未来工作

近期工作将加入 judge ensemble、disagreement、audit set、类别级置信区间和 dataset manifest。第二阶段引入 versioned skill registry、经验蒸馏与 retention/BWT 评测。第三阶段支持 Postgres、异步 successive halving 和 OpenTelemetry。只有在隔离测试公开后，才会将 VM-backed code evolution 作为非默认插件。

## 9. 结论

自进化 Agent 的价值不在于系统声称会“自我改进”，而在于改进是否被独立、可复现、可回滚地验证。EvoGate 将这一要求实现为声明式 Genome、多目标 Pareto 选择、holdout 硬门、安全零回退、成本边界和完整谱系。它比任意代码进化保守，但更适合作为普通开发者可运行、面试可解释、社区可扩展的基础设施。下一步的关键不是扩大“自我修改”口号，而是提升 evaluator 的语义可靠性、长期 retention 和隔离执行能力。

## 参考文献

[1] Madaan et al. Self-Refine: Iterative Refinement with Self-Feedback. 2023.  
[2] Shinn et al. Reflexion: Language Agents with Verbal Reinforcement Learning. 2023.  
[3] Wang et al. Voyager: An Open-Ended Embodied Agent with Large Language Models. 2023.  
[4] Hu, Lu, Clune. Automated Design of Agentic Systems. ICLR 2025.  
[5] Zhang et al. AFlow: Automating Agentic Workflow Generation. ICLR 2025 Oral.  
[6] Zhang et al. Darwin Godel Machine: Open-Ended Evolution of Self-Improving Agents. 2025/2026.  
[7] Novikov et al. AlphaEvolve: A coding agent for scientific and algorithmic discovery. 2025.  
[8] Zweiger et al. Self-Adapting Language Models. 2025.  
[9] Agrawal et al. GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning. 2025/2026.  
[10] Luo et al. Agent Lightning: Train ANY AI Agents with Reinforcement Learning. 2025.  
[11] Anthropic. Building effective agents. 2024.  
[12] Karpathy. autoresearch. GitHub, 2026.  
[13] Gao et al. A Survey of Self-Evolving Agents: On Path to Artificial Super Intelligence. 2025/2026.

完整链接与 BibTeX 见 [references.bib](references.bib)。
