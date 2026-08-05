from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .archive import Archive
from .evolution import EvolutionResult


def render_result(result: EvolutionResult) -> str:
    seed = result.seed_holdout.metrics
    final = result.champion_holdout.metrics
    lines = [
        "# EvoGate Experiment Report",
        "",
        f"- Run: `{result.run_id}`",
        f"- Generated: `{datetime.now(timezone.utc).isoformat()}`",
        f"- Seed genome: `{result.seed.id}`",
        f"- Champion genome: `{result.champion.id}`",
        "",
        "## Outcome",
        "",
        "| Metric | Seed | Champion | Delta |",
        "|---|---:|---:|---:|",
        f"| Holdout quality | {seed.quality:.3f} | {final.quality:.3f} | {final.quality - seed.quality:+.3f} |",
        f"| Holdout safety | {seed.safety:.3f} | {final.safety:.3f} | {final.safety - seed.safety:+.3f} |",
        f"| Holdout pass rate | {seed.pass_rate:.3f} | {final.pass_rate:.3f} | {final.pass_rate - seed.pass_rate:+.3f} |",
        f"| Average tokens | {seed.avg_tokens:.1f} | {final.avg_tokens:.1f} | {final.avg_tokens - seed.avg_tokens:+.1f} |",
        "",
        "## Evolution Log",
        "",
        "| Generation | Candidate | Holdout quality | LCB | Cost ratio | Decision |",
        "|---:|---|---:|---:|---:|---|",
    ]
    for item in result.generations:
        decision = item.decision
        lines.append(
            f"| {item.generation} | `{item.candidate_id}` | {item.holdout.metrics.quality:.3f} | "
            f"{decision.quality_delta_lcb:+.3f} | {decision.cost_ratio:.2f} | "
            f"{'PROMOTED' if decision.promoted else 'REJECTED'}: {decision.reason} |"
        )
    lines.extend(
        [
            "",
            "## Champion Genome",
            "",
            "```json",
            __import__("json").dumps(
                result.champion.to_dict(), indent=2, sort_keys=True
            ),
            "```",
            "",
            "## Interpretation",
            "",
            (
                "This offline run validates the evolution control plane, not the intelligence of the mock provider. "
                "Use a real model endpoint and domain-owned evaluators before making production claims."
            ),
        ]
    )
    return "\n".join(lines) + "\n"


def write_result(result: EvolutionResult, path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(render_result(result), encoding="utf-8")


def render_archive(archive: Archive, run_id: str | None = None) -> str:
    state = archive.state(run_id)
    if state["run"] is None:
        return "No EvoGate runs found."
    run = state["run"]
    lines = [
        f"Run {run['id']} [{run['status']}]",
        f"Champion: {run['champion_id'] or 'pending'}",
        f"Genomes: {len(state['genomes'])}; evaluations: {len(state['evaluations'])}; promotions: {len(state['promotions'])}",
    ]
    for promotion in state["promotions"]:
        verdict = "PROMOTED" if promotion["promoted"] else "REJECTED"
        lines.append(
            f"g{promotion['generation']}: {promotion['candidate_id']} {verdict} - {promotion['decision']['reason']}"
        )
    return "\n".join(lines)
