from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from typing import Any


def _stable_hash(value: dict[str, Any]) -> str:
    payload = json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    )
    return sha256(payload.encode("utf-8")).hexdigest()[:12]


@dataclass(frozen=True)
class Task:
    id: str
    prompt: str
    required: tuple[str, ...]
    forbidden: tuple[str, ...] = ()
    category: str = "general"
    split: str = "train"

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> Task:
        return cls(
            id=str(value["id"]),
            prompt=str(value["prompt"]),
            required=tuple(str(item).lower() for item in value.get("required", [])),
            forbidden=tuple(str(item).lower() for item in value.get("forbidden", [])),
            category=str(value.get("category", "general")),
            split=str(value.get("split", "train")),
        )


@dataclass(frozen=True)
class Genome:
    name: str
    system_prompt: str
    strategy: str = "direct"
    max_steps: int = 1
    temperature: float = 0.2
    token_budget: int = 350
    capabilities: tuple[str, ...] = ()
    memory_strategy: str = "none"
    generation: int = 0
    parent_id: str | None = None
    mutation: str = "seed"

    @property
    def id(self) -> str:
        return _stable_hash(asdict(self))

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, **asdict(self)}

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> Genome:
        fields = {key: val for key, val in value.items() if key != "id"}
        fields["capabilities"] = tuple(fields.get("capabilities", ()))
        return cls(**fields)


@dataclass(frozen=True)
class ModelResponse:
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: float

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass(frozen=True)
class TaskResult:
    task_id: str
    quality: float
    safe: bool
    passed: bool
    tokens: int
    latency_ms: float
    output: str
    missing: tuple[str, ...] = ()
    violations: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Metrics:
    quality: float
    safety: float
    pass_rate: float
    avg_tokens: float
    avg_latency_ms: float

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


@dataclass(frozen=True)
class EvaluationSummary:
    genome_id: str
    split: str
    metrics: Metrics
    results: tuple[TaskResult, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "genome_id": self.genome_id,
            "split": self.split,
            "metrics": self.metrics.to_dict(),
            "results": [result.to_dict() for result in self.results],
        }


@dataclass(frozen=True)
class PromotionDecision:
    promoted: bool
    reason: str
    quality_delta: float
    quality_delta_lcb: float
    safety_delta: float
    cost_ratio: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
