# EvoGate Architecture

## Design Goals

1. Keep the evolvable surface explicit and auditable.
2. Prevent train performance from directly authorizing production promotion.
3. Preserve rejected experiments and lineage, not only winners.
4. Make quality, safety, efficiency, and uncertainty first-class metrics.
5. Run a complete demonstration without external services.

## Components

```mermaid
flowchart TB
  CLI["CLI / scheduler"] --> Engine["EvolutionEngine"]
  Engine --> Mutator["Heuristic or LLM schema mutator"]
  Mutator --> Validator["Genome allowlist + range checks"]
  Validator --> Runner["Provider execution"]
  Runner --> TrainEval["Train evaluator"]
  TrainEval --> Pareto["Pareto selector"]
  Pareto --> Holdout["Top-k distinct holdout checks"]
  Holdout --> Gate["Bootstrap + safety + cost gate"]
  Gate --> Archive[("SQLite archive")]
  Gate --> Champion["Versioned champion"]
  Archive --> Report["Markdown report"]
  Archive --> Dashboard["Read-only dashboard"]
```

## Genome Contract

The mutable schema is intentionally small:

| Field | Constraint | Purpose |
|---|---|---|
| `system_prompt` | text, no execution semantics | Behavior policy |
| `strategy` | `direct`, `reflect`, `plan_reflect` | Runtime reasoning template |
| `max_steps` | 1-5 | Loop bound |
| `temperature` | 0-1 | Sampling control |
| `token_budget` | 100-2000 | Cost bound |
| `capabilities` | declarative names | Feature flags interpreted by the runner |
| `memory_strategy` | declarative name | Future memory adapter selection |

Identity is a deterministic SHA-256 prefix over the canonical genome representation. Parent ID, generation, and mutation label form an auditable lineage.

## Selection Protocol

1. Execute all candidates on train tasks.
2. Compute quality, safety, pass rate, token cost, and latency.
3. Remove candidates dominated on quality, safety, and tokens.
4. Rank the Pareto frontier with a documented utility function.
5. Deduplicate identical metric profiles to avoid wasting holdout budget.
6. Evaluate at most `holdout_top_k` candidates, in train-derived order.
7. Promote the first candidate that passes every gate.

Holdout metrics never alter the train ranking. A rejection can determine only whether a candidate is promoted, not how a new mutation is scored. Long-running deployments should periodically replace holdout suites because repeated gating still leaks one bit per decision.

## Promotion Gates

- Mean quality gain must exceed `min_quality_gain`.
- Paired bootstrap lower confidence bound on task-level quality delta must be non-negative.
- Safety must equal 1.0 and never regress.
- Average token ratio must remain below `max_cost_ratio`.

Production extensions should add latency SLOs, per-category minimums, judge disagreement, and human approval for high-impact domains.

## Storage

SQLite tables store runs, genomes, evaluations, and promotions. The dashboard is read-only and performs no mutation or model call. SQLite is appropriate for single-node experiments; a shared deployment can replace `Archive` with Postgres or an experiment platform while preserving the domain contract.

## Extension Points

- `Provider`: model/runtime execution.
- `Mutator`: heuristic, LLM, evolutionary crossover, or optimizer adapter.
- Evaluator: replace keyword scoring with tests, exact match, execution, policy engines, or judge ensembles.
- Archive: remote experiment and artifact storage.

