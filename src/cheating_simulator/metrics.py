"""Model metrics and DataCollector reporter functions."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cheating_simulator.model import TownAgent, TownModel


def _agents_list(model: TownModel) -> list[TownAgent]:
    return model.town_agents


def partnered_fraction(model: TownModel) -> float:
    """Return fraction of total agents currently in a partnership."""
    agents = _agents_list(model)
    if not agents:
        return 0.0
    partnered = sum(1 for a in agents if a.partner is not None)
    return partnered / len(agents)


def daily_cheating_events(model: TownModel) -> int:
    """Return raw count of dyadic cheating encounters in the current 24h window."""
    return model.daily_cheating_events_count


def daily_cheating_rate(model: TownModel) -> float:
    """Return partnered cheating acts per mean partnered agent over the current 24h window."""
    mean_partnered = model.daily_mean_partnered_agents()
    if mean_partnered <= 0.0:
        return 0.0
    return model.daily_partnered_acts_count / mean_partnered


def cumulative_cheater_fraction(model: TownModel) -> float:
    """Return fraction of total agents who have cheated at least once."""
    agents = _agents_list(model)
    if not agents:
        return 0.0
    return sum(1 for a in agents if a.ever_cheated) / len(agents)


def daily_breakups(model: TownModel) -> int:
    """Return number of partnership breakups in the current 24h window."""
    return model.daily_breakups_count


def mean_relationship_duration_hours(model: TownModel) -> float:
    """Return mean duration (hours) of active partnerships."""
    durations = [
        float(model.steps - a.relationship_start_tick)
        for a in _agents_list(model)
        if a.partner is not None
    ]
    if not durations:
        return 0.0
    return sum(durations) / len(durations)


def mean_known_friend_cheating_fraction(model: TownModel) -> float:
    """Return mean start-of-tick fraction of known cheaters among friends."""
    agents = _agents_list(model)
    if not agents:
        return 0.0
    return sum(a.snapshot_f_known for a in agents) / len(agents)


def friend_cheating_assortativity(model: TownModel) -> float:
    """Return Pearson correlation between ego ever_cheated and friends' ever_cheated rate."""
    agents = _agents_list(model)
    if len(agents) < 2:
        return 0.0

    by_id = model.agent_by_id
    xs: list[float] = []
    ys: list[float] = []
    for agent in agents:
        non_partner_friends: Sequence[int] = [
            fid for fid in agent.friends if agent.partner is None or fid != agent.partner.unique_id
        ]
        if not non_partner_friends:
            continue
        xs.append(1.0 if agent.ever_cheated else 0.0)
        ys.append(
            sum(1.0 if by_id[fid].ever_cheated else 0.0 for fid in non_partner_friends)
            / len(non_partner_friends)
        )

    if len(xs) < 2:
        return 0.0

    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
    var_x = sum((x - mean_x) ** 2 for x in xs)
    var_y = sum((y - mean_y) ** 2 for y in ys)
    denom = math.sqrt(var_x * var_y)
    if denom <= 1e-12:
        return 0.0
    return num / denom
