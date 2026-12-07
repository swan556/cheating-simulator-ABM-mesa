"""Integration and property-based invariant tests for TownModel."""

from __future__ import annotations

import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from cheating_simulator.model import TownModel


def test_same_seed_reproduces_trajectory_and_metrics() -> None:
    left = TownModel(population=30, max_days=7, base_logit=-2.5, rng=42)
    right = TownModel(population=30, max_days=7, base_logit=-2.5, rng=42)
    while left.running and right.running:
        left.step()
        right.step()

    assert left.steps == right.steps == 7 * 24
    left_df = left.datacollector.get_model_vars_dataframe()
    right_df = right.datacollector.get_model_vars_dataframe()
    assert left_df.equals(right_df)

    for a, b in zip(left.town_agents, right.town_agents, strict=True):
        assert tuple(a.position) == tuple(b.position)
        assert (a.partner.unique_id if a.partner else None) == (
            b.partner.unique_id if b.partner else None
        )
        assert a.cheated_count == b.cheated_count
        assert a.known_cheaters == b.known_cheaters


def test_edge_case_populations_and_zero_horizon() -> None:
    empty = TownModel(population=0, max_days=2, rng=1)
    empty.step()
    df_empty = empty.datacollector.get_model_vars_dataframe()
    assert len(df_empty) >= 1
    assert df_empty["partnered_fraction"].iloc[-1] == 0.0
    assert df_empty["cumulative_cheater_fraction"].iloc[-1] == 0.0

    solo = TownModel(population=1, max_days=2, rng=1)
    while solo.running:
        solo.step()
    assert solo.town_agents[0].partner is None
    assert solo.town_agents[0].cheated_count == 0

    zero_days = TownModel(population=10, max_days=0, rng=1)
    assert not zero_days.running


def test_parameter_validation_errors() -> None:
    with pytest.raises(ValueError, match="population"):
        TownModel(population=-1)
    with pytest.raises(ValueError, match="width"):
        TownModel(width=0.0)
    with pytest.raises(ValueError, match="initial_partnered_fraction"):
        TownModel(initial_partnered_fraction=1.5)
    with pytest.raises(ValueError, match="non_cohabiting_fraction"):
        TownModel(non_cohabiting_fraction=-0.1)
    with pytest.raises(ValueError, match="speed"):
        TownModel(speed=-1.0)
    with pytest.raises(ValueError, match="probability"):
        TownModel(confide_prob=1.2)
    with pytest.raises(ValueError, match="re_pair_cooldown_hours"):
        TownModel(re_pair_cooldown_hours=-1)
    with pytest.raises(ValueError, match="max_days"):
        TownModel(max_days=-1)


@settings(max_examples=12, deadline=None)
@given(
    population=st.integers(0, 24),
    partnered_frac=st.floats(0.0, 1.0, allow_nan=False, allow_infinity=False),
    non_cohab=st.floats(0.0, 1.0, allow_nan=False, allow_infinity=False),
    ticks=st.integers(1, 30),
    seed=st.integers(0, 2**31 - 1),
)
def test_town_model_structural_invariants(
    population: int,
    partnered_frac: float,
    non_cohab: float,
    ticks: int,
    seed: int,
) -> None:
    model = TownModel(
        population=population,
        initial_partnered_fraction=partnered_frac,
        non_cohabiting_fraction=non_cohab,
        base_logit=-2.0,
        confide_prob=0.5,
        leak_prob=0.2,
        gossip_prob=0.5,
        max_days=5,
        rng=seed,
    )
    initial_friends = {a.unique_id: a.friends for a in model.town_agents}

    for _ in range(ticks):
        prev_counts = {a.unique_id: a.cheated_count for a in model.town_agents}
        model.step()
        for agent in model.town_agents:
            x, y = float(agent.position[0]), float(agent.position[1])
            assert 0.0 <= x < model.width
            assert 0.0 <= y < model.height
            assert agent.partner is not agent
            if agent.partner is not None:
                assert agent.partner.partner is agent
            # Friend graph remains static, symmetric, simple, and partner excluded from f_known
            assert agent.friends == initial_friends[agent.unique_id]
            assert agent.unique_id not in agent.friends
            assert 0.0 <= agent.snapshot_f_known <= 1.0
            assert 0.0 <= agent.snapshot_sep <= 1.0
            # Single-interaction lock: at most 1 cheating act per tick per agent
            delta_cheat = agent.cheated_count - prev_counts[agent.unique_id]
            assert delta_cheat in (0, 1)

    df = model.datacollector.get_model_vars_dataframe()
    assert len(df) >= 1
    for col in (
        "partnered_fraction",
        "cumulative_cheater_fraction",
        "mean_known_friend_cheating_fraction",
    ):
        vals = df[col].tolist()
        assert all(0.0 <= float(v) <= 1.0 for v in vals)
    assort = float(df["friend_cheating_assortativity"].iloc[-1])
    assert math.isfinite(assort) and -1.0 - 1e-9 <= assort <= 1.0 + 1e-9
