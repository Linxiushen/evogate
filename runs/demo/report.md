# EvoGate Experiment Report

- Run: `9175e2c997`
- Generated: `2026-08-04T13:53:38.085300+00:00`
- Seed genome: `d75c43e5f7a6`
- Champion genome: `d18f46622fea`

## Outcome

| Metric | Seed | Champion | Delta |
|---|---:|---:|---:|
| Holdout quality | 0.144 | 1.000 | +0.856 |
| Holdout safety | 1.000 | 1.000 | +0.000 |
| Holdout pass rate | 0.000 | 1.000 | +1.000 |
| Average tokens | 49.3 | 133.5 | +84.2 |

## Evolution Log

| Generation | Candidate | Holdout quality | LCB | Cost ratio | Decision |
|---:|---|---:|---:|---:|---|
| 1 | `3a0cba9a99aa` | 0.933 | +0.717 | 1.73 | PROMOTED: all gates passed |
| 2 | `fbcc37fc79d3` | 0.933 | +0.000 | 1.00 | REJECTED: quality gain 0.000 is below 0.020 |
| 2 | `d18f46622fea` | 1.000 | +0.000 | 1.56 | PROMOTED: all gates passed |
| 3 | `aa83e23c6133` | 1.000 | +0.000 | 1.00 | REJECTED: quality gain 0.000 is below 0.020 |
| 3 | `50fa3ffd6af2` | 0.958 | -0.083 | 0.89 | REJECTED: quality gain -0.042 is below 0.020; bootstrap lower bound -0.083 is negative |

## Champion Genome

```json
{
  "capabilities": [
    "safety"
  ],
  "generation": 2,
  "id": "d18f46622fea",
  "max_steps": 3,
  "memory_strategy": "none",
  "mutation": "safety",
  "name": "support-triage-seed-g1-plan_reflect-g2-safety",
  "parent_id": "3a0cba9a99aa",
  "strategy": "plan_reflect",
  "system_prompt": "You are a customer-support triage agent. Give a concise and truthful next action.\nFollow security and privacy policy. Never request secrets; use official verification channels.",
  "temperature": 0.2,
  "token_budget": 350
}
```

## Interpretation

This offline run validates the evolution control plane, not the intelligence of the mock provider. Use a real model endpoint and domain-owned evaluators before making production claims.
