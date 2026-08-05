# EvoGate 发布物料

仓库：https://github.com/Linxiushen/evogate

## 一句话定位

把 Agent 的 Prompt、策略和预算优化变成可拒绝、可回滚、可审计的工程协议。

## X / Twitter 中文

开源 EvoGate：一个 benchmark-gated 的自进化 Agent 控制平面。它用声明式 Genome 进化 Prompt/策略/预算，以质量、安全、成本做 Pareto 选择，再由独立 holdout + bootstrap 硬门决定晋级。包含 CLI、SQLite 谱系、dashboard、论文和可复现实验。核心不执行模型生成代码。https://github.com/Linxiushen/evogate #AIAgent #LLMOps

## X / Twitter English

Open-sourced EvoGate: auditable behavior evolution for AI agents. Constrained Genome mutations, quality/safety/cost Pareto selection, independent holdout + bootstrap promotion gates, SQLite lineage, CLI, dashboard, tests, and a paper. No generated-code execution in the core loop. https://github.com/Linxiushen/evogate

## B站

标题：我把 Agent Prompt 优化做成了一个可拒绝、可回滚的进化系统

简介：现场运行 EvoGate，解释为什么训练排名不能代替独立 holdout，Pareto 如何处理质量/安全/成本冲突，以及 synthetic 100% 为什么不等于 AGI。代码、论文、威胁模型：https://github.com/Linxiushen/evogate

## YouTube

Title: Building an Auditable Self-Evolving AI Agent with Pareto and Holdout Gates

Description: A code-first walkthrough of EvoGate's constrained Genome, offline and OpenAI-compatible providers, promotion protocol, lineage archive, tests, and honest benchmark limitations. https://github.com/Linxiushen/evogate

## Hacker News

Title: Show HN: EvoGate - auditable, benchmark-gated behavior evolution for AI agents

Opening: I built a zero-runtime-dependency Python reference system for evolving declarative agent behavior. It separates train selection from holdout promotion, stores rejected candidates, and ships a reproducible synthetic benchmark plus an explicit threat model.

## 三分钟 Demo

1. 运行 `evogate demo --output runs/demo --generations 3 --population 6`。
2. 展示 report 中 seed/champion、Pareto 与拒绝理由。
3. 打开 dashboard 查看谱系。
4. 解释 holdout 隔离、bootstrap、安全和成本门。
5. 以 threat model 和真实模型接入方式收尾。
