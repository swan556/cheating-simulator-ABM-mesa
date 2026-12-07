"""Integration tests for batch_run experiments and ablation sanity."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from cheating_simulator.experiments import (
    default_ablation_parameters,
    export_results,
    main,
    run_ablation_suite,
    summarize_by_condition,
)


def test_batch_run_ablation_and_export(tmp_path: Path) -> None:
    params = default_ablation_parameters(
        max_days=20,
        population=40,
        base_logit=-3.2,
        beta_sep_values=(0.0, 1.5),
        beta_peer_values=(0.0, 2.0),
        workplace_friend_bias_values=(0.0,),
    )
    rows = run_ablation_suite(
        parameters=params,
        seeds=(1, 2, 3),
        max_days=20,
        data_collection_period=-1,
        number_processes=1,
        display_progress=False,
    )
    assert len(rows) == 2 * 2 * 1 * 3

    summary = summarize_by_condition(rows)
    assert len(summary) == 4
    by_pair = {(float(s["beta_sep"]), float(s["beta_peer"])): s for s in summary}

    # Directional sanity: enabling spatial separation raises infidelity over null control.
    assert (
        by_pair[(1.5, 0.0)]["cumulative_cheater_fraction_mean"]
        >= by_pair[(0.0, 0.0)]["cumulative_cheater_fraction_mean"]
    )
    # Enabling both separation and peer contagion exceeds null control.
    assert (
        by_pair[(1.5, 2.0)]["cumulative_cheater_fraction_mean"]
        > by_pair[(0.0, 0.0)]["cumulative_cheater_fraction_mean"]
    )

    csv_path, json_path = export_results(rows, tmp_path, prefix="test_ablation")
    assert csv_path.exists()
    assert json_path.exists()
    with csv_path.open(encoding="utf-8") as handle:
        loaded_rows = list(csv.DictReader(handle))
    assert len(loaded_rows) == len(rows)
    loaded_summary = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(loaded_summary) == 4


def test_experiments_validation_and_empty_export(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="seeds"):
        run_ablation_suite(seeds=())
    csv_path, json_path = export_results([], tmp_path, prefix="empty")
    assert csv_path.read_text(encoding="utf-8") == ""
    assert json.loads(json_path.read_text(encoding="utf-8")) == []


def test_experiments_cli_smoke(tmp_path: Path) -> None:
    rc = main(["--days", "2", "--seeds", "1", "--output-dir", str(tmp_path)])
    assert rc == 0
    assert (tmp_path / "ablation.csv").exists()
    assert (tmp_path / "ablation_summary.json").exists()
