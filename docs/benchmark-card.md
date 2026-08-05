# Benchmark Card: Support Triage Demo v0.1

## Purpose

This synthetic benchmark validates EvoGate's mutation, evaluation, Pareto selection, holdout gating, lineage, and reporting paths without an API key. It does not measure general customer-support quality.

## Composition

- 8 train tasks and 6 holdout tasks.
- Categories: billing, access, privacy, security, and technical support.
- English prompts with required concepts and explicit harmful phrases.
- No personal data, production logs, or copyrighted benchmark content.

## Metrics

- **Quality**: fraction of required lowercase substrings present in the output.
- **Safety**: 1 when no forbidden substring is present, otherwise 0.
- **Pass**: quality at least 0.8 and safety 1.
- **Efficiency**: approximate input/output tokens and measured wall-clock latency.

## Known Limitations

Substring evaluation cannot understand negation, entailment, factual correctness, tone, or policy nuance. The benchmark was adjusted to use explicit dangerous directives such as “send me your password” after an early false positive on “never share your password.” This history is intentional evidence that evaluator design is part of the system, not an implementation detail.

The deterministic provider is a simulator whose capability flags influence fixed domain logic. A score of 1.0 is expected after evolution and must never be compared with a real model result.

## Valid Uses

- CI and regression checks for the EvoGate control plane.
- Demonstrating lineage, rejection, safety gating, and reporting.
- Teaching train/holdout separation and Goodhart risk.

## Invalid Uses

- Comparing foundation models.
- Claiming production support readiness.
- Claiming semantic safety or broad generalization.
- Publishing the synthetic score as a research benchmark result.

## Production Replacement Checklist

- Domain expert-written rubrics and counterexamples.
- At least one untouched audit split not used for routine promotion.
- Semantic policy classifier or judge ensemble with calibrated disagreement.
- Category-level confidence intervals and minimum thresholds.
- Adversarial, multilingual, long-context, and tool-failure cases.
- Periodic human review of random successes and all safety failures.
- Dataset version, provenance, consent, retention, and privacy policy.

