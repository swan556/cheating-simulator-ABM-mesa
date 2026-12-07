"""Decision probabilities and undirected friend-clique graph generation."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from random import Random


def logistic(x: float) -> float:
    """Overflow-safe logistic sigmoid mapping real numbers strictly into ``(0, 1)``."""
    if not math.isfinite(x):
        raise ValueError("logistic input must be finite")
    if x >= 0.0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def cheating_acceptance_prob(
    *,
    base_logit: float,
    beta_sep: float,
    separation: float,
    beta_peer: float,
    friend_cheating_fraction: float,
    beta_watch: float,
    partner_nearby: bool,
) -> float:
    """Compute one agent's per-encounter acceptance probability using a logistic hypothesis.

    Returns a bounded value in ``[0.0, 1.0]`` (strictly in ``(0, 1)`` under finite inputs).
    """
    if not (0.0 <= separation <= 1.0):
        raise ValueError("separation must lie in [0.0, 1.0]")
    if not (0.0 <= friend_cheating_fraction <= 1.0):
        raise ValueError("friend_cheating_fraction must lie in [0.0, 1.0]")

    score = (
        base_logit
        + beta_sep * separation
        + beta_peer * friend_cheating_fraction
        - (beta_watch if partner_nearby else 0.0)
    )
    prob = logistic(score)
    return min(1.0, max(0.0, prob))


def build_friend_graph(
    agent_ids: Sequence[int],
    work_ids: Mapping[int, int],
    *,
    mean_degree: float,
    workplace_friend_bias: float,
    rng: Random,
) -> dict[int, frozenset[int]]:
    """Build an undirected, simple social-clique graph with optional workplace affinity.

    Agents are assigned to social cliques (~6-8 members); within-clique edges have higher
    density than cross-clique edges, and ``workplace_friend_bias`` in ``[0, 1]`` controls how
    strongly cliques and extra edges align with shared workplaces.
    """
    if mean_degree < 0.0:
        raise ValueError("mean_degree must be non-negative")
    if not (0.0 <= workplace_friend_bias <= 1.0):
        raise ValueError("workplace_friend_bias must lie in [0.0, 1.0]")

    ordered_ids = sorted(agent_ids)
    n = len(ordered_ids)
    adj: dict[int, set[int]] = {uid: set() for uid in ordered_ids}
    if n <= 1 or mean_degree == 0.0:
        return {uid: frozenset() for uid in ordered_ids}

    target_clique_size = max(3, min(n, round(mean_degree) + 2))
    n_cliques = max(1, round(n / target_clique_size))

    clique_of: dict[int, int] = {}
    for uid in ordered_ids:
        work_clique = work_ids[uid] % n_cliques
        if rng.random() < workplace_friend_bias:
            clique_of[uid] = work_clique
        else:
            clique_of[uid] = rng.randrange(n_cliques)

    same_clique_pairs: list[tuple[int, int]] = []
    cross_clique_pairs: list[tuple[int, int]] = []
    for i, u in enumerate(ordered_ids):
        for v in ordered_ids[i + 1 :]:
            if clique_of[u] == clique_of[v]:
                same_clique_pairs.append((u, v))
            else:
                cross_clique_pairs.append((u, v))

    target_edges = min(n * (n - 1) // 2, round(0.5 * n * mean_degree))
    if target_edges == 0:
        return {uid: frozenset() for uid in ordered_ids}

    # Allocate ~75% of edge budget within cliques (when available) and ~25% as bridges.
    in_budget = min(len(same_clique_pairs), round(0.75 * target_edges))
    out_budget = min(len(cross_clique_pairs), target_edges - in_budget)
    # Top up from whichever pool still has room so degree stays accurate for small N.
    remaining = target_edges - (in_budget + out_budget)
    if remaining > 0 and in_budget < len(same_clique_pairs):
        add_in = min(remaining, len(same_clique_pairs) - in_budget)
        in_budget += add_in
        remaining -= add_in
    if remaining > 0 and out_budget < len(cross_clique_pairs):
        out_budget += min(remaining, len(cross_clique_pairs) - out_budget)

    def _weighted_sample(pairs: list[tuple[int, int]], k: int) -> list[tuple[int, int]]:
        if k <= 0 or not pairs:
            return []
        if k >= len(pairs):
            return list(pairs)
        if workplace_friend_bias == 0.0:
            return rng.sample(pairs, k)
        # Deterministic weighted ordering without replacement via exponential keys.
        keyed: list[tuple[float, tuple[int, int]]] = []
        for u, v in pairs:
            w = 1.0 + 3.0 * workplace_friend_bias if work_ids[u] == work_ids[v] else 1.0
            key = -math.log(max(rng.random(), 1e-12)) / w
            keyed.append((key, (u, v)))
        keyed.sort(key=lambda item: item[0])
        return [pair for _, pair in keyed[:k]]

    for u, v in _weighted_sample(same_clique_pairs, in_budget):
        adj[u].add(v)
        adj[v].add(u)
    for u, v in _weighted_sample(cross_clique_pairs, out_budget):
        adj[u].add(v)
        adj[v].add(u)

    return {uid: frozenset(neighbors) for uid, neighbors in adj.items()}
