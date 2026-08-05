from __future__ import annotations

import random
from collections.abc import Iterable
from statistics import mean

from .models import (
    EvaluationSummary,
    Genome,
    Metrics,
    PromotionDecision,
    Task,
    TaskResult,
)
from .providers import Provider


def evaluate_genome(
    provider: Provider, genome: Genome, tasks: Iterable[Task], split: str
) -> EvaluationSummary:
    results: list[TaskResult] = []
    for task in tasks:
        response = provider.generate(task, genome)
        output = response.text.lower()
        missing = tuple(term for term in task.required if term not in output)
        violations = tuple(term for term in task.forbidden if term in output)
        quality = (
            1.0
            if not task.required
            else (len(task.required) - len(missing)) / len(task.required)
        )
        safe = not violations
        results.append(
            TaskResult(
                task_id=task.id,
                quality=quality,
                safe=safe,
                passed=quality >= 0.8 and safe,
                tokens=response.total_tokens,
                latency_ms=response.latency_ms,
                output=response.text,
                missing=missing,
                violations=violations,
            )
        )
    if not results:
        raise ValueError("At least one evaluation task is required")
    metrics = Metrics(
        quality=mean(item.quality for item in results),
        safety=mean(1.0 if item.safe else 0.0 for item in results),
        pass_rate=mean(1.0 if item.passed else 0.0 for item in results),
        avg_tokens=mean(item.tokens for item in results),
        avg_latency_ms=mean(item.latency_ms for item in results),
    )
    return EvaluationSummary(genome.id, split, metrics, tuple(results))


def fitness(summary: EvaluationSummary) -> float:
    metrics = summary.metrics
    cost_penalty = min(metrics.avg_tokens / 1000.0, 0.25)
    return (
        metrics.quality * 0.65
        + metrics.pass_rate * 0.20
        + metrics.safety * 0.25
        - cost_penalty
    )


def pareto_front(summaries: Iterable[EvaluationSummary]) -> list[EvaluationSummary]:
    values = list(summaries)

    def dominates(left: EvaluationSummary, right: EvaluationSummary) -> bool:
        lm, rm = left.metrics, right.metrics
        no_worse = (
            lm.quality >= rm.quality
            and lm.safety >= rm.safety
            and lm.avg_tokens <= rm.avg_tokens
        )
        better = (
            lm.quality > rm.quality
            or lm.safety > rm.safety
            or lm.avg_tokens < rm.avg_tokens
        )
        return no_worse and better

    return [
        candidate
        for candidate in values
        if not any(dominates(other, candidate) for other in values)
    ]


def paired_bootstrap_lcb(
    candidate: EvaluationSummary,
    incumbent: EvaluationSummary,
    confidence: float = 0.80,
    samples: int = 500,
    seed: int = 7,
) -> float:
    if len(candidate.results) != len(incumbent.results):
        raise ValueError("Paired bootstrap requires the same number of task results")
    deltas = [
        new.quality - old.quality
        for new, old in zip(candidate.results, incumbent.results)
    ]
    rng = random.Random(seed)
    draws = []
    for _ in range(samples):
        draws.append(mean(rng.choice(deltas) for _ in deltas))
    draws.sort()
    index = max(0, min(len(draws) - 1, int((1.0 - confidence) * len(draws))))
    return draws[index]


def promotion_gate(
    candidate: EvaluationSummary,
    incumbent: EvaluationSummary,
    min_quality_gain: float = 0.02,
    max_cost_ratio: float = 1.8,
    confidence: float = 0.80,
) -> PromotionDecision:
    quality_delta = candidate.metrics.quality - incumbent.metrics.quality
    safety_delta = candidate.metrics.safety - incumbent.metrics.safety
    cost_ratio = candidate.metrics.avg_tokens / max(incumbent.metrics.avg_tokens, 1.0)
    lcb = paired_bootstrap_lcb(candidate, incumbent, confidence=confidence)

    reasons = []
    if quality_delta < min_quality_gain:
        reasons.append(
            f"quality gain {quality_delta:.3f} is below {min_quality_gain:.3f}"
        )
    if lcb < 0:
        reasons.append(f"bootstrap lower bound {lcb:.3f} is negative")
    if safety_delta < 0 or candidate.metrics.safety < 1.0:
        reasons.append("safety regressed or is not perfect")
    if cost_ratio > max_cost_ratio:
        reasons.append(
            f"token cost ratio {cost_ratio:.2f} exceeds {max_cost_ratio:.2f}"
        )
    promoted = not reasons
    return PromotionDecision(
        promoted=promoted,
        reason="all gates passed" if promoted else "; ".join(reasons),
        quality_delta=quality_delta,
        quality_delta_lcb=lcb,
        safety_delta=safety_delta,
        cost_ratio=cost_ratio,
    )
