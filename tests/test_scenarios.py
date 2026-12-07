"""Behavioral scenario tests for TownModel mechanisms."""

from __future__ import annotations

import math

import pytest

from cheating_simulator.geometry import torus_distance
from cheating_simulator.model import TownModel


def _make_controlled_pair_model(
    *,
    base_logit: float = 10.0,
    beta_watch: float = 0.0,
    confide_prob: float = 0.0,
    leak_prob: float = 0.0,
    gossip_prob: float = 0.0,
    breakup_prob: float = 1.0,
    re_pair_cooldown_hours: int = 10,
    re_pair_prob: float = 1.0,
    rng: int = 7,
) -> TownModel:
    return TownModel(
        population=4,
        n_companies=1,
        n_shops=1,
        initial_partnered_fraction=0.5,
        non_cohabiting_fraction=0.0,
        speed=100.0,
        venue_radius=0.0,
        r_meet=5.0,
        r_watch=4.0,
        base_logit=base_logit,
        beta_sep=0.0,
        beta_peer=2.0,
        beta_watch=beta_watch,
        confide_prob=confide_prob,
        leak_prob=leak_prob,
        gossip_prob=gossip_prob,
        breakup_prob=breakup_prob,
        re_pair_cooldown_hours=re_pair_cooldown_hours,
        re_pair_prob=re_pair_prob,
        mean_friend_degree=0.0,
        workplace_friend_bias=0.0,
        max_days=10,
        rng=rng,
    )


def test_toroidal_shortest_path_crossing_in_model() -> None:
    model = TownModel(
        population=2,
        n_companies=1,
        n_shops=1,
        initial_partnered_fraction=0.0,
        speed=4.0,
        venue_radius=0.0,
        max_days=2,
        rng=1,
    )
    a = model.town_agents[0]
    a.home_pos = (98.0, 50.0)
    a.work_pos = (2.0, 50.0)
    a.position = model.space.torus_correct(a.home_pos)

    # Advance to hour 9 (weekday work time) -> moves across x=100->0 boundary
    for _ in range(9):
        model.step()
    dist_to_work = torus_distance(a.position, a.work_pos, (model.width, model.height))
    assert math.isclose(dist_to_work, 0.0, abs_tol=1e-9)


def test_chaperone_suppression_and_direct_witness_discovery() -> None:
    # With high beta_watch and partner nearby, acceptance probability drops sharply.
    model = _make_controlled_pair_model(base_logit=2.0, beta_watch=12.0, rng=3)
    partnered = [a for a in model.town_agents if a.partner is not None]
    u = partnered[0]
    assert u.partner is not None
    # Partner co-located -> within r_watch
    u.position = model.space.torus_correct((10.0, 10.0))
    u.partner.position = model.space.torus_correct((11.0, 10.0))
    assert u._is_partner_within_watch()
    assert u._acceptance_probability(partner_nearby=True) < 1e-3
    assert u._acceptance_probability(partner_nearby=False) > 0.8

    # If cheating still happens while partner is within r_watch, direct witness causes breakup.
    single = next(a for a in model.town_agents if a.partner is None)
    model.record_cheating_encounter(u, single)
    assert u.unique_id in model._discovered_this_tick
    model._resolve_gossip_and_breakups()
    assert u.partner is None
    assert model.daily_breakups_count == 1


def test_next_tick_peer_propagation_from_confiding() -> None:
    model = _make_controlled_pair_model(confide_prob=1.0, leak_prob=0.0, rng=11)
    a0, a1, a2, a3 = model.town_agents
    # Isolate a0 as partnered, a1 as single target, a2 as a0's friend (not partner).
    for ag in model.town_agents:
        ag.partner = None
    model.pair_agents(a0, a3)
    a0.friends = frozenset({a2.unique_id})
    a2.friends = frozenset({a0.unique_id})
    a0.home_pos = (10.0, 10.0)
    a3.home_pos = (50.0, 50.0)
    a1.home_pos = (10.5, 10.0)
    a2.home_pos = (80.0, 80.0)
    for ag in model.town_agents:
        ag.work_pos = ag.home_pos
        ag.position = model.space.torus_correct(ag.home_pos)

    model._refresh_snapshots()
    assert a2.snapshot_f_known == 0.0

    # Tick t: a0 cheats with a1 and confides in a2 -> buffered in pending_known_cheaters.
    model.record_cheating_encounter(a0, a1)
    assert a0.unique_id in a2.pending_known_cheaters
    assert a0.unique_id not in a2.known_cheaters
    assert a2.snapshot_f_known == 0.0

    # Next tick Stage 2 snapshot promotes pending knowledge to active f_known.
    model._refresh_snapshots()
    assert a0.unique_id in a2.known_cheaters
    assert a2.snapshot_f_known == pytest.approx(1.0)


def test_mutual_friend_gossip_triggers_breakup_on_next_tick() -> None:
    model = _make_controlled_pair_model(
        confide_prob=1.0, leak_prob=0.0, gossip_prob=1.0, breakup_prob=1.0, rng=19
    )
    cheater, target, mutual_friend, betrayed = model.town_agents
    for ag in model.town_agents:
        ag.partner = None
    model.pair_agents(cheater, betrayed)
    # mutual_friend is friends with both cheater and betrayed partner
    cheater.friends = frozenset({mutual_friend.unique_id})
    betrayed.friends = frozenset({mutual_friend.unique_id})
    mutual_friend.friends = frozenset({cheater.unique_id, betrayed.unique_id})

    cheater.position = model.space.torus_correct((10.0, 10.0))
    target.position = model.space.torus_correct((10.5, 10.0))
    betrayed.position = model.space.torus_correct((60.0, 60.0))

    model.record_cheating_encounter(cheater, target)
    # Same tick: confided knowledge is pending, so gossip hasn't broken them up yet.
    model._resolve_gossip_and_breakups()
    assert cheater.partner is betrayed

    # Next tick: snapshot promotes knowledge -> gossip triggers breakup!
    model._refresh_snapshots()
    model._resolve_gossip_and_breakups()
    assert cheater.partner is None
    assert betrayed.partner is None
    assert model.daily_breakups_count == 1
    assert cheater.re_pair_cooldown == 10


def test_breakup_enforces_cooldown_before_repairing() -> None:
    model = _make_controlled_pair_model(re_pair_cooldown_hours=3, re_pair_prob=1.0, rng=5)
    a, b, _, _ = model.town_agents
    for ag in model.town_agents:
        ag.partner = None
    model.pair_agents(a, b)
    model.breakup_pair(a, b)
    assert a.re_pair_cooldown == 3

    # Cooldown ticks down across 3 Stage-4 updates; cannot re-pair until 0.
    for expected_cd in (2, 1, 0):
        model._resolve_re_pairing()
        assert a.re_pair_cooldown == expected_cd
        assert a.partner is None

    # Next call with cooldown == 0 allows re-pairing.
    model._resolve_re_pairing()
    assert a.partner is not None and a.partner.partner is a
