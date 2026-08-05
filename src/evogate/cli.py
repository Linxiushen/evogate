from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .archive import Archive
from .dashboard import serve_dashboard
from .demo_data import HOLDOUT_TASKS, SEED, TRAIN_TASKS
from .evolution import EvolutionConfig, EvolutionEngine
from .io import load_genome, load_tasks, save_genome
from .mutator import HeuristicMutator, LLMSchemaMutator
from .providers import MockSupportProvider, OpenAICompatibleProvider
from .reporting import render_archive, write_result


def _provider(name: str):
    return MockSupportProvider() if name == "mock" else OpenAICompatibleProvider()


def _run(
    seed,
    train,
    holdout,
    db_path: Path,
    report_path: Path,
    provider_name: str,
    mutator_name: str,
    generations: int,
    population: int,
    seed_number: int,
):
    provider = _provider(provider_name)
    mutator = (
        LLMSchemaMutator(provider)
        if mutator_name == "llm"
        else HeuristicMutator(seed_number)
    )
    config = EvolutionConfig(generations=generations, population=population)
    result = EvolutionEngine(provider, mutator, Archive(db_path), config).run(
        seed, train, holdout
    )
    write_result(result, report_path)
    save_genome(report_path.parent / "champion.json", result.champion)
    print(f"Run: {result.run_id}")
    print(f"Champion: {result.champion.id} ({result.champion.mutation})")
    print(
        f"Holdout quality: {result.seed_holdout.metrics.quality:.3f} -> {result.champion_holdout.metrics.quality:.3f}"
    )
    print(
        f"Holdout pass rate: {result.seed_holdout.metrics.pass_rate:.3f} -> {result.champion_holdout.metrics.pass_rate:.3f}"
    )
    print(f"Report: {report_path}")
    print(f"Archive: {db_path}")
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evogate", description="Benchmark-gated self-evolution for AI agents"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser(
        "demo", help="Run the zero-key reproducible support-triage experiment"
    )
    demo.add_argument("--output", type=Path, default=Path("runs/demo"))
    demo.add_argument("--generations", type=int, default=3)
    demo.add_argument("--population", type=int, default=6)
    demo.add_argument("--seed", type=int, default=7)

    evolve = sub.add_parser(
        "evolve", help="Evolve a genome against train and holdout JSONL tasks"
    )
    evolve.add_argument("--seed-genome", type=Path, required=True)
    evolve.add_argument("--train", type=Path, required=True)
    evolve.add_argument("--holdout", type=Path, required=True)
    evolve.add_argument("--output", type=Path, default=Path("runs/custom"))
    evolve.add_argument("--provider", choices=("mock", "openai"), default="openai")
    evolve.add_argument("--mutator", choices=("heuristic", "llm"), default="llm")
    evolve.add_argument("--generations", type=int, default=3)
    evolve.add_argument("--population", type=int, default=5)
    evolve.add_argument("--seed", type=int, default=7)

    show = sub.add_parser("show", help="Print a compact archived run summary")
    show.add_argument("--db", type=Path, required=True)
    show.add_argument("--run")

    serve = sub.add_parser("serve", help="Serve the experiment dashboard")
    serve.add_argument("--db", type=Path, required=True)
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "demo":
        args.output.mkdir(parents=True, exist_ok=True)
        _run(
            SEED,
            TRAIN_TASKS,
            HOLDOUT_TASKS,
            args.output / "archive.sqlite",
            args.output / "report.md",
            "mock",
            "heuristic",
            args.generations,
            args.population,
            args.seed,
        )
        return 0
    if args.command == "evolve":
        args.output.mkdir(parents=True, exist_ok=True)
        _run(
            load_genome(args.seed_genome),
            load_tasks(args.train),
            load_tasks(args.holdout),
            args.output / "archive.sqlite",
            args.output / "report.md",
            args.provider,
            args.mutator,
            args.generations,
            args.population,
            args.seed,
        )
        return 0
    if args.command == "show":
        print(render_archive(Archive(args.db), args.run))
        return 0
    if args.command == "serve":
        serve_dashboard(args.db, args.host, args.port)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
