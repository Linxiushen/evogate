from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import EvaluationSummary, Genome, PromotionDecision


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Archive:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    status TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    champion_id TEXT
                );
                CREATE TABLE IF NOT EXISTS genomes (
                    id TEXT NOT NULL,
                    run_id TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    parent_id TEXT,
                    name TEXT NOT NULL,
                    mutation TEXT NOT NULL,
                    genome_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (id, run_id)
                );
                CREATE TABLE IF NOT EXISTS evaluations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    genome_id TEXT NOT NULL,
                    split TEXT NOT NULL,
                    quality REAL NOT NULL,
                    safety REAL NOT NULL,
                    pass_rate REAL NOT NULL,
                    avg_tokens REAL NOT NULL,
                    avg_latency_ms REAL NOT NULL,
                    summary_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS promotions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    incumbent_id TEXT NOT NULL,
                    candidate_id TEXT NOT NULL,
                    promoted INTEGER NOT NULL,
                    decision_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_evaluations_run ON evaluations(run_id, genome_id);
                """
            )

    def start_run(self, run_id: str, config: dict[str, Any]) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO runs(id, started_at, status, config_json) VALUES (?, ?, ?, ?)",
                (run_id, _now(), "running", json.dumps(config, sort_keys=True)),
            )

    def finish_run(
        self, run_id: str, champion_id: str, status: str = "completed"
    ) -> None:
        with self.connect() as connection:
            connection.execute(
                "UPDATE runs SET finished_at = ?, status = ?, champion_id = ? WHERE id = ?",
                (_now(), status, champion_id, run_id),
            )

    def record_genome(self, run_id: str, genome: Genome) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO genomes
                (id, run_id, generation, parent_id, name, mutation, genome_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    genome.id,
                    run_id,
                    genome.generation,
                    genome.parent_id,
                    genome.name,
                    genome.mutation,
                    json.dumps(genome.to_dict(), sort_keys=True),
                    _now(),
                ),
            )

    def record_evaluation(self, run_id: str, summary: EvaluationSummary) -> None:
        metrics = summary.metrics
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO evaluations
                (run_id, genome_id, split, quality, safety, pass_rate, avg_tokens, avg_latency_ms, summary_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    summary.genome_id,
                    summary.split,
                    metrics.quality,
                    metrics.safety,
                    metrics.pass_rate,
                    metrics.avg_tokens,
                    metrics.avg_latency_ms,
                    json.dumps(summary.to_dict(), sort_keys=True),
                    _now(),
                ),
            )

    def record_promotion(
        self,
        run_id: str,
        generation: int,
        incumbent_id: str,
        candidate_id: str,
        decision: PromotionDecision,
    ) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO promotions
                (run_id, generation, incumbent_id, candidate_id, promoted, decision_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    generation,
                    incumbent_id,
                    candidate_id,
                    int(decision.promoted),
                    json.dumps(decision.to_dict(), sort_keys=True),
                    _now(),
                ),
            )

    def state(self, run_id: str | None = None) -> dict[str, Any]:
        with self.connect() as connection:
            if run_id is None:
                row = connection.execute(
                    "SELECT id FROM runs ORDER BY started_at DESC LIMIT 1"
                ).fetchone()
                if row is None:
                    return {
                        "run": None,
                        "genomes": [],
                        "evaluations": [],
                        "promotions": [],
                    }
                run_id = row["id"]
            run = connection.execute(
                "SELECT * FROM runs WHERE id = ?", (run_id,)
            ).fetchone()
            genomes = connection.execute(
                "SELECT id, generation, parent_id, name, mutation FROM genomes WHERE run_id = ? ORDER BY generation, created_at",
                (run_id,),
            ).fetchall()
            evaluations = connection.execute(
                """
                SELECT e.genome_id, e.split, e.quality, e.safety, e.pass_rate, e.avg_tokens,
                       e.avg_latency_ms, g.generation, g.name, g.mutation
                FROM evaluations e JOIN genomes g ON g.id = e.genome_id AND g.run_id = e.run_id
                WHERE e.run_id = ? ORDER BY g.generation, e.id
                """,
                (run_id,),
            ).fetchall()
            promotions = connection.execute(
                "SELECT * FROM promotions WHERE run_id = ? ORDER BY generation, id",
                (run_id,),
            ).fetchall()
            return {
                "run": dict(run) if run else None,
                "genomes": [dict(row) for row in genomes],
                "evaluations": [dict(row) for row in evaluations],
                "promotions": [
                    {**dict(row), "decision": json.loads(row["decision_json"])}
                    for row in promotions
                ],
            }
