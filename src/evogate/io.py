from __future__ import annotations

import json
from pathlib import Path

from .models import Genome, Task


def load_tasks(path: str | Path) -> list[Task]:
    source = Path(path)
    tasks = []
    for line_number, line in enumerate(
        source.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        try:
            tasks.append(Task.from_dict(json.loads(line)))
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid task at {source}:{line_number}: {exc}") from exc
    return tasks


def load_genome(path: str | Path) -> Genome:
    return Genome.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def save_genome(path: str | Path, genome: Genome) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(genome.to_dict(), indent=2, sort_keys=True), encoding="utf-8"
    )
