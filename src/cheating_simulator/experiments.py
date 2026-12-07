"""Reproducible batch ablation runner built on Mesa 3.5.4 ``mesa.batch_run``."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from mesa import batch_run

from cheating_simulator.model import TownModel


def default_ablation_parameters(
    *,
    max_days: int = 180,
    population: int = 100,
    base_logit: float = -4.2,
    beta_sep_values: Sequence[float] = (0.0, 1.2),
    beta_peer_values: Sequence[float] = (0.0, 1.5),
    workplace_friend_bias_values: Sequence[float] = (0.0, 0.5),
) -> dict[str, Any]:
    """Return the standard 2x2x2 ablation parameter grid for ``mesa.batch_run``."""
    return {
        "population": population,
        "base_logit": base_logit,
        "beta_sep": list(beta_sep_values),
        "beta_peer": list(beta_peer_values),
        "workplace_friend_bias": list(workplace_friend_bias_values),
        "max_days": max_days,
    }


def run_ablation_suite(
    *,
    parameters: Mapping[str, Any] | None = None,
    seeds: Iterable[int] = tuple(range(10)),
    max_days: int = 180,
    data_collection_period: int = -1,
    number_processes: int | None = 1,
    display_progress: bool = False,
) -> list[dict[str, Any]]:
    """Run controlled parameter sweeps with explicit ``rng`` seeds (never ``iterations``)."""
    params = (
        dict(parameters)
        if parameters is not None
        else default_ablation_parameters(max_days=max_days)
    )
    seed_list = list(seeds)
    if not seed_list:
        raise ValueError("seeds must be non-empty")

    return batch_run(
        TownModel,
        parameters=params,
        number_processes=number_processes,
        data_collection_period=data_collection_period,
        max_steps=max_days * 24,
        display_progress=display_progress,
        rng=seed_list,
    )


def summarize_by_condition(
    rows: Sequence[Mapping[str, Any]],
    *,
    group_keys: Sequence[str] = ("beta_sep", "beta_peer", "workplace_friend_bias"),
    metric_keys: Sequence[str] = (
        "cumulative_cheater_fraction",
        "partnered_fraction",
        "daily_cheating_rate",
        "friend_cheating_assortativity",
        "mean_known_friend_cheating_fraction",
    ),
) -> list[dict[str, Any]]:
    """Aggregate mean and sample std across seeds for each parameter condition."""
    grouped: dict[tuple[Any, ...], list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        key = tuple(row.get(k) for k in group_keys)
        grouped[key].append(row)

    summaries: list[dict[str, Any]] = []
    for key in sorted(grouped.keys(), key=lambda item: tuple(str(x) for x in item)):
        items = grouped[key]
        entry: dict[str, Any] = {k: v for k, v in zip(group_keys, key, strict=True)}
        entry["n_rows"] = len(items)
        for metric in metric_keys:
            vals = [float(item[metric]) for item in items if metric in item]
            if not vals:
                continue
            mean_val = sum(vals) / len(vals)
            var_val = (
                sum((v - mean_val) ** 2 for v in vals) / (len(vals) - 1) if len(vals) > 1 else 0.0
            )
            entry[f"{metric}_mean"] = mean_val
            entry[f"{metric}_std"] = math.sqrt(var_val)
        summaries.append(entry)
    return summaries


def export_results(
    rows: Sequence[Mapping[str, Any]],
    output_dir: Path,
    *,
    prefix: str = "ablation",
) -> tuple[Path, Path]:
    """Export raw batch rows to CSV and condition summary to JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / f"{prefix}.csv"
    summary_path = output_dir / f"{prefix}_summary.json"

    if rows:
        fieldnames = list(rows[0].keys())
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    else:
        csv_path.write_text("", encoding="utf-8")

    summary = summarize_by_condition(rows)
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return csv_path, summary_path


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for running reproducible ablation experiments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=180, help="Simulated days per run")
    parser.add_argument("--seeds", type=int, default=10, help="Number of sequential seeds (0..k-1)")
    parser.add_argument(
        "--processes",
        type=int,
        default=1,
        help="Worker processes for mesa.batch_run (default: 1)",
    )
    parser.add_argument(
        "--daily",
        action="store_true",
        help="Collect daily snapshots (data_collection_period=1) instead of final step only",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs"),
        help="Directory for exported CSV and summary JSON",
    )
    args = parser.parse_args(argv)

    rows = run_ablation_suite(
        seeds=range(args.seeds),
        max_days=args.days,
        data_collection_period=1 if args.daily else -1,
        number_processes=args.processes,
        display_progress=True,
    )
    csv_path, summary_path = export_results(rows, args.output_dir)
    print(f"Exported {len(rows)} rows to {csv_path} and summary to {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
