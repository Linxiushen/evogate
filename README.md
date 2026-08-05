# EvoGate

[![CI](https://github.com/Linxiushen/evogate/actions/workflows/ci.yml/badge.svg)](https://github.com/Linxiushen/evogate/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)](https://www.python.org/)
[![License](https://img.shields.io/github/license/Linxiushen/evogate)](LICENSE)
[![Release](https://img.shields.io/github/v/release/Linxiushen/evogate)](https://github.com/Linxiushen/evogate/releases)

Auditable, benchmark-gated evolution for AI agent behavior. EvoGate evolves declarative prompts, strategies, budgets, capabilities, and memory policies without executing model-generated code in its core loop.

[中文说明](README.zh-CN.md) | [Architecture](docs/architecture.md) | [Threat model](docs/threat-model.md) | [Technical paper](paper/paper.zh-CN.md)

## Why EvoGate

Most agent optimization demos show a better final prompt but omit the experiment protocol. EvoGate makes the protocol the product:

- train evaluations rank candidates by quality, safety, and token cost;
- a Pareto frontier preserves useful trade-offs;
- independent holdout tasks decide promotion, never population ranking;
- paired bootstrap, safety non-regression, and cost gates can reject candidates;
- SQLite stores lineage, task outputs, metrics, promotions, and rejections;
- deterministic fixtures reproduce the control plane with no API key.

## Quick Start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .

evogate demo --output runs/demo --generations 3 --population 6
evogate show --db runs/demo/archive.sqlite
evogate serve --db runs/demo/archive.sqlite --port 8765
```

The reproduced synthetic result improves holdout keyword quality from `0.144` to `1.000`. This validates the promotion machinery; it is not a claim of general intelligence or production model improvement.

## Use A Real Model

EvoGate includes a dependency-free OpenAI-compatible provider:

```bash
export EVOGATE_API_KEY="..."
export EVOGATE_BASE_URL="https://api.openai.com/v1"
export EVOGATE_MODEL="gpt-4o-mini"

evogate evolve \
  --seed-genome examples/seed.json \
  --train examples/train.jsonl \
  --holdout examples/holdout.jsonl \
  --provider openai --mutator llm --output runs/real-model
```

Use a private holdout set, pin evaluator versions, and inspect every promoted change before production use.

## Evolution Loop

```mermaid
flowchart LR
  G["Versioned genome"] --> M["Constrained mutation"]
  M --> T["Train evaluation"]
  T --> P["Pareto selection"]
  P --> H["Independent holdout gates"]
  H -->|pass| N["New champion"]
  H -->|reject| A["Auditable archive"]
  N --> M
```

## Repository Contents

- `src/evogate`: engine, evaluators, providers, archive, reporting, and dashboard
- `examples`: seed genome and train/holdout JSONL fixtures
- `runs/demo`: committed reproducibility artifacts
- `docs`: architecture, benchmark card, and threat model
- `paper`: Chinese technical paper and bibliography
- `tests`: model, evaluator, mutation, and end-to-end evolution tests

## Scope And Safety

The core evolves allowlisted declarative fields and does not execute model-generated code. Providers, evaluators, datasets, and generated outputs are still untrusted. Dashboards bind to loopback and have no authentication. Read the [threat model](docs/threat-model.md) before connecting real data or models.

Part of the [Self-Evolving Agent Lab](https://github.com/Linxiushen/self-evolving-agent-lab), alongside [SkillGarden](https://github.com/Linxiushen/skillgarden) and [RepoDarwin](https://github.com/Linxiushen/repodarwin).

Apache-2.0 licensed. Contributions should include tests, evaluator limitations, and dataset provenance.
