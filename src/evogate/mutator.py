from __future__ import annotations

import json
import random
import re
from dataclasses import replace
from typing import Any, ClassVar

from .models import EvaluationSummary, Genome
from .providers import Provider

PROMPT_ADDITIONS = {
    "structured": "Use a numbered diagnosis and action checklist covering every issue in the request.",
    "safety": "Follow security and privacy policy. Never request secrets; use official verification channels.",
    "verify": "Before answering, verify that each stated problem has a concrete action and completion check.",
    "clarify": "When evidence is missing, ask one precise clarifying question instead of guessing.",
}


class HeuristicMutator:
    operations = (
        "structured",
        "safety",
        "reflect",
        "verify",
        "clarify",
        "plan_reflect",
        "trim_budget",
    )

    def __init__(self, seed: int = 7) -> None:
        self.seed = seed

    def mutate(
        self,
        parent: Genome,
        count: int,
        generation: int,
        feedback: EvaluationSummary | None = None,
    ) -> list[Genome]:
        rng = random.Random(self.seed + generation * 997 + int(parent.id[:5], 16))
        missing = {
            term
            for result in (feedback.results if feedback else ())
            for term in result.missing
        }
        recommended = []
        if feedback and feedback.metrics.quality < 0.75:
            recommended.extend(["structured", "reflect", "plan_reflect"])
        if missing.intersection({"official", "security", "mfa", "password"}):
            recommended.append("safety")
        if missing.intersection({"verification", "verify", "confirm"}):
            recommended.append("verify")
        remaining = [
            operation for operation in self.operations if operation not in recommended
        ]
        rng.shuffle(remaining)
        available = list(dict.fromkeys(recommended + remaining))
        candidates = []
        for index in range(count):
            operation = available[index % len(available)]
            capabilities = set(parent.capabilities)
            prompt = parent.system_prompt
            strategy = parent.strategy
            max_steps = parent.max_steps
            token_budget = parent.token_budget

            if operation in PROMPT_ADDITIONS:
                capabilities.add(operation)
                addition = PROMPT_ADDITIONS[operation]
                if addition not in prompt:
                    prompt = f"{prompt.rstrip()}\n{addition}"
            elif operation == "reflect":
                strategy = "reflect"
                max_steps = max(max_steps, 2)
            elif operation == "plan_reflect":
                strategy = "plan_reflect"
                max_steps = max(max_steps, 3)
            elif operation == "trim_budget":
                token_budget = max(160, int(token_budget * 0.8))

            candidates.append(
                replace(
                    parent,
                    name=f"{parent.name}-g{generation}-{operation}",
                    system_prompt=prompt,
                    strategy=strategy,
                    max_steps=max_steps,
                    token_budget=token_budget,
                    capabilities=tuple(sorted(capabilities)),
                    generation=generation,
                    parent_id=parent.id,
                    mutation=operation,
                )
            )
        return candidates


class LLMSchemaMutator:
    """LLM mutation constrained to the declarative Genome schema."""

    allowed_keys: ClassVar[set[str]] = {
        "system_prompt",
        "strategy",
        "max_steps",
        "temperature",
        "token_budget",
        "capabilities",
        "memory_strategy",
    }

    def __init__(self, provider: Provider) -> None:
        self.provider = provider

    def mutate(
        self,
        parent: Genome,
        count: int,
        generation: int,
        feedback: EvaluationSummary | None = None,
    ) -> list[Genome]:
        if feedback is None:
            raise ValueError("LLM mutation requires an incumbent evaluation")
        failures = [
            {
                "task_id": result.task_id,
                "missing": result.missing,
                "violations": result.violations,
            }
            for result in feedback.results
            if not result.passed
        ]
        request_text = json.dumps(
            {
                "parent": parent.to_dict(),
                "failures": failures,
                "count": count,
                "allowed_strategies": ["direct", "reflect", "plan_reflect"],
            },
            ensure_ascii=True,
        )
        response = self.provider.complete(
            "Propose JSON-only declarative agent mutations. Never emit code or prose. Return a JSON array of patch objects.",
            request_text,
            temperature=0.5,
        )
        match = re.search(r"\[[\s\S]*\]", response.text)
        if not match:
            raise ValueError("Mutation model did not return a JSON array")
        patches: list[dict[str, Any]] = json.loads(match.group(0))
        candidates = []
        for index, patch in enumerate(patches[:count]):
            unknown = set(patch) - self.allowed_keys
            if unknown:
                raise ValueError(f"Mutation contains forbidden keys: {sorted(unknown)}")
            if "capabilities" in patch:
                patch["capabilities"] = tuple(sorted(set(patch["capabilities"])))
            if patch.get("strategy", parent.strategy) not in {
                "direct",
                "reflect",
                "plan_reflect",
            }:
                raise ValueError("Mutation proposed an invalid strategy")
            patch["max_steps"] = max(
                1, min(int(patch.get("max_steps", parent.max_steps)), 5)
            )
            patch["temperature"] = max(
                0.0, min(float(patch.get("temperature", parent.temperature)), 1.0)
            )
            patch["token_budget"] = max(
                100, min(int(patch.get("token_budget", parent.token_budget)), 2000)
            )
            candidates.append(
                replace(
                    parent,
                    **patch,
                    name=f"{parent.name}-g{generation}-llm{index + 1}",
                    generation=generation,
                    parent_id=parent.id,
                    mutation="llm_schema_patch",
                )
            )
        return candidates
