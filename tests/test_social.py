"""Unit and property tests for logistic probabilities and friend-graph construction."""

from __future__ import annotations

from random import Random

import pytest
from hypothesis import given
from hypothesis import strategies as st

from cheating_simulator.social import build_friend_graph, cheating_acceptance_prob, logistic


@given(x=st.floats(-1000.0, 1000.0, allow_nan=False, allow_infinity=False))
def test_logistic_is_bounded_and_overflow_safe(x: float) -> None:
    val = logistic(x)
    assert 0.0 <= val <= 1.0


def test_cheating_acceptance_prob_monotonicity() -> None:
    low = cheating_acceptance_prob(
        base_logit=-6.0,
        beta_sep=1.5,
        separation=0.0,
        beta_peer=1.5,
        friend_cheating_fraction=0.0,
        beta_watch=3.0,
        partner_nearby=False,
    )
    high_sep = cheating_acceptance_prob(
        base_logit=-6.0,
        beta_sep=1.5,
        separation=1.0,
        beta_peer=1.5,
        friend_cheating_fraction=0.0,
        beta_watch=3.0,
        partner_nearby=False,
    )
    high_peer = cheating_acceptance_prob(
        base_logit=-6.0,
        beta_sep=1.5,
        separation=0.0,
        beta_peer=1.5,
        friend_cheating_fraction=1.0,
        beta_watch=3.0,
        partner_nearby=False,
    )
    watched = cheating_acceptance_prob(
        base_logit=-6.0,
        beta_sep=1.5,
        separation=0.0,
        beta_peer=1.5,
        friend_cheating_fraction=0.0,
        beta_watch=3.0,
        partner_nearby=True,
    )
    assert 0.0 < watched < low < high_sep < 1.0
    assert low < high_peer < 1.0


@given(
    n=st.integers(0, 40),
    mean_degree=st.floats(0.0, 10.0, allow_nan=False, allow_infinity=False),
    bias=st.floats(0.0, 1.0, allow_nan=False, allow_infinity=False),
    seed=st.integers(0, 2**32 - 1),
)
def test_friend_graph_is_simple_symmetric_and_deterministic(
    n: int, mean_degree: float, bias: float, seed: int
) -> None:
    ids = list(range(1, n + 1))
    work_ids = {uid: uid % 4 for uid in ids}
    g1 = build_friend_graph(
        ids, work_ids, mean_degree=mean_degree, workplace_friend_bias=bias, rng=Random(seed)
    )
    g2 = build_friend_graph(
        ids, work_ids, mean_degree=mean_degree, workplace_friend_bias=bias, rng=Random(seed)
    )
    assert g1 == g2
    assert set(g1.keys()) == set(ids)
    for u, nbrs in g1.items():
        assert u not in nbrs
        for v in nbrs:
            assert u in g1[v]


def test_friend_graph_workplace_bias_increases_coworker_friends() -> None:
    ids = list(range(1, 101))
    work_ids = {uid: (uid - 1) % 4 for uid in ids}
    g_unbiased = build_friend_graph(
        ids, work_ids, mean_degree=6.0, workplace_friend_bias=0.0, rng=Random(42)
    )
    g_biased = build_friend_graph(
        ids, work_ids, mean_degree=6.0, workplace_friend_bias=0.9, rng=Random(42)
    )

    def same_work_fraction(graph: dict[int, frozenset[int]]) -> float:
        edges = [(u, v) for u, nbrs in graph.items() for v in nbrs if u < v]
        return sum(1 for u, v in edges if work_ids[u] == work_ids[v]) / len(edges)

    assert same_work_fraction(g_biased) > same_work_fraction(g_unbiased)


def test_social_validation_errors() -> None:
    with pytest.raises(ValueError, match="finite"):
        logistic(float("inf"))
    with pytest.raises(ValueError, match="separation"):
        cheating_acceptance_prob(
            base_logit=-5.0,
            beta_sep=1.0,
            separation=1.2,
            beta_peer=1.0,
            friend_cheating_fraction=0.0,
            beta_watch=1.0,
            partner_nearby=False,
        )
    with pytest.raises(ValueError, match="friend_cheating_fraction"):
        cheating_acceptance_prob(
            base_logit=-5.0,
            beta_sep=1.0,
            separation=0.5,
            beta_peer=1.0,
            friend_cheating_fraction=-0.1,
            beta_watch=1.0,
            partner_nearby=False,
        )
    with pytest.raises(ValueError, match="mean_degree"):
        build_friend_graph(
            [1, 2], {1: 0, 2: 0}, mean_degree=-1.0, workplace_friend_bias=0.0, rng=Random(0)
        )
    with pytest.raises(ValueError, match="workplace_friend_bias"):
        build_friend_graph(
            [1, 2], {1: 0, 2: 0}, mean_degree=1.0, workplace_friend_bias=1.5, rng=Random(0)
        )
    assert build_friend_graph(
        [1, 2], {1: 0, 2: 0}, mean_degree=0.1, workplace_friend_bias=0.0, rng=Random(0)
    ) == {
        1: frozenset(),
        2: frozenset(),
    }
