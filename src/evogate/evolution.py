from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Protocol
from uuid import uuid4

from .archive import Archive
from .evaluator import evaluate_genome, fitness, pareto_front, promotion_gate
from .models import EvaluationSummary, Genome, PromotionDecision, Task
from .providers import Provider


class Mutator(Protocol):
    def mutate(
        self,
        parent: Genome,
        count: int,
        generation: int,
        feedback: EvaluationSummary | None = None,
    ) -> list[Genome]: ...


@dataclass(frozen=True)
class EvolutionConfig:
    generations: int = 3
    population: int = 5
    min_quality_gain: float = 0.02
    max_cost_ratio: float = 2.5
    bootstrap_confidence: float = 0.80
    holdout_top_k: int = 3


@dataclass(frozen=True)
class GenerationOutcome:
    generation: int
    candidate_id: str
    train: EvaluationSummary
    holdout: EvaluationSummary
    decision: PromotionDecision


@dataclass(frozen=True)
class EvolutionResult:
    run_id: str
    seed: Genome
    champion: Genome
    seed_holdout: EvaluationSummary
    champion_holdout: EvaluationSummary
    generations: tuple[GenerationOutcome, ...]


class EvolutionEngine:
    def __init__(
        self,
        provider: Provider,
        mutator: Mutator,
        archive: Archive,
        config: EvolutionConfig | None = None,
    ) -> None:
        self.provider = provider
        self.mutator = mutator
        self.archive = archive
        self.config = config or EvolutionConfig()

    def run(
        self, seed: Genome, train_tasks: list[Task], holdout_tasks: list[Task]
    ) -> EvolutionResult:
        if not train_tasks or not holdout_tasks:
            raise ValueError("Evolution requires non-empty train and holdout task sets")
        run_id = uuid4().hex[:10]
        self.archive.start_run(run_id, asdict(self.config))
        self.archive.record_genome(run_id, seed)

        incumbent = seed
        seed_train = evaluate_genome(self.provider, seed, train_tasks, "train")
        incumbent_train = seed_train
        incumbent_holdout = evaluate_genome(
            self.provider, seed, holdout_tasks, "holdout"
        )
        seed_holdout = incumbent_holdout
        self.archive.record_evaluation(run_id, seed_train)
        self.archive.record_evaluation(run_id, incumbent_holdout)
        outcomes: list[GenerationOutcome] = []

        try:
            for generation in range(1, self.config.generations + 1):
                candidates = self.mutator.mutate(
                    incumbent,
                    self.config.population,
                    generation,
                    feedback=incumbent_train,
                )
                if not candidates:
                    break
                train_summaries = []
                by_id: dict[str, Genome] = {}
                for candidate in candidates:
                    by_id[candidate.id] = candidate
                    self.archive.record_genome(run_id, candidate)
                    summary = evaluate_genome(
                        self.provider, candidate, train_tasks, "train"
                    )
                    self.archive.record_evaluation(run_id, summary)
                    train_summaries.append(summary)

                frontier = pareto_front(train_summaries)
                ranked = []
                seen_metric_profiles = set()
                for summary in sorted(frontier, key=fitness, reverse=True):
                    metrics = summary.metrics
                    profile = (
                        round(metrics.quality, 6),
                        round(metrics.safety, 6),
                        round(metrics.pass_rate, 6),
                        round(metrics.avg_tokens, 3),
                    )
                    if profile in seen_metric_profiles:
                        continue
                    seen_metric_profiles.add(profile)
                    ranked.append(summary)
                    if len(ranked) >= self.config.holdout_top_k:
                        break
                for train_champion in ranked:
                    candidate = by_id[train_champion.genome_id]
                    candidate_holdout = evaluate_genome(
                        self.provider, candidate, holdout_tasks, "holdout"
                    )
                    self.archive.record_evaluation(run_id, candidate_holdout)
                    decision = promotion_gate(
                        candidate_holdout,
                        incumbent_holdout,
                        min_quality_gain=self.config.min_quality_gain,
                        max_cost_ratio=self.config.max_cost_ratio,
                        confidence=self.config.bootstrap_confidence,
                    )
                    self.archive.record_promotion(
                        run_id, generation, incumbent.id, candidate.id, decision
                    )
                    outcomes.append(
                        GenerationOutcome(
                            generation,
                            candidate.id,
                            train_champion,
                            candidate_holdout,
                            decision,
                        )
                    )
                    if decision.promoted:
                        incumbent = candidate
                        incumbent_train = train_champion
                        incumbent_holdout = candidate_holdout
                        break

            self.archive.finish_run(run_id, incumbent.id)
        except Exception:
            self.archive.finish_run(run_id, incumbent.id, status="failed")
            raise

        return EvolutionResult(
            run_id, seed, incumbent, seed_holdout, incumbent_holdout, tuple(outcomes)
        )
