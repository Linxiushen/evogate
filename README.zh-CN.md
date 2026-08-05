# EvoGate

[English](README.md) | [架构](docs/architecture.md) | [威胁模型](docs/threat-model.md) | [技术论文](paper/paper.zh-CN.md)

EvoGate 是一个可审计、由 benchmark 门控的 Agent 行为进化控制平面。它进化的是声明式 Genome，包括 system prompt、推理策略、预算、能力开关和记忆策略；核心循环不执行模型生成代码。

## 它解决什么问题

很多 Agent 优化项目只展示最后一个更好的 Prompt，却没有回答候选为什么能晋级。EvoGate 将实验协议做成可运行系统：

- 训练集按质量、安全和 token 成本评测候选；
- Pareto 前沿保留不同取舍，而不是只看单一总分；
- 独立 holdout 只负责晋级，不能参与种群排序；
- 配对 bootstrap、安全不退化和成本上限构成硬门；
- SQLite 保存候选谱系、任务输出、指标、晋级与拒绝理由；
- 确定性示例无需 API Key，可完整复现控制面。

## 运行

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .

evogate demo --output runs/demo --generations 3 --population 6
evogate show --db runs/demo/archive.sqlite
evogate serve --db runs/demo/archive.sqlite --port 8765
```

示例将 synthetic holdout 关键词质量从 `0.144` 提升到 `1.000`。这个结果证明晋级协议能够工作，不代表模型获得通用智能。

## 接入真实模型

```bash
set EVOGATE_API_KEY=your-key
set EVOGATE_BASE_URL=https://api.openai.com/v1
set EVOGATE_MODEL=gpt-4o-mini

evogate evolve --seed-genome examples/seed.json --train examples/train.jsonl \
  --holdout examples/holdout.jsonl --provider openai --mutator llm \
  --output runs/real-model
```

真实实验应使用私有 holdout、固定 evaluator 版本，并在上线前人工审查每次晋级。Provider、Evaluator、数据集和输出仍应视为不可信输入。

本项目属于 [Self-Evolving Agent Lab](https://github.com/Linxiushen/self-evolving-agent-lab) 系列；另外两个独立项目是 [SkillGarden](https://github.com/Linxiushen/skillgarden) 与 [RepoDarwin](https://github.com/Linxiushen/repodarwin)。
