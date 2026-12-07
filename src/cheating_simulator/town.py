"""Town venues and weekly movement schedules."""

from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random
from typing import Literal

from cheating_simulator.geometry import wrap_coord

VenueKind = Literal["company", "shop"]


@dataclass(frozen=True, slots=True)
class Venue:
    """Immutable spatial anchor for a workplace or shop/market."""

    venue_id: int
    kind: VenueKind
    position: tuple[float, float]
    radius: float


@dataclass(frozen=True, slots=True)
class TownLayout:
    """Immutable collection of town workplaces and shops/markets."""

    width: float
    height: float
    companies: tuple[Venue, ...]
    shops: tuple[Venue, ...]


def generate_town_layout(
    *,
    width: float,
    height: float,
    n_companies: int,
    n_shops: int,
    venue_radius: float,
    rng: Random,
) -> TownLayout:
    """Create a seeded town layout of workplaces and shops."""
    if width <= 0.0 or height <= 0.0:
        raise ValueError("width and height must be positive")
    if n_companies < 1:
        raise ValueError("n_companies must be at least 1")
    if n_shops < 1:
        raise ValueError("n_shops must be at least 1")
    if venue_radius < 0.0:
        raise ValueError("venue_radius must be non-negative")

    companies = tuple(
        Venue(
            venue_id=idx,
            kind="company",
            position=(rng.uniform(0.0, width), rng.uniform(0.0, height)),
            radius=venue_radius,
        )
        for idx in range(n_companies)
    )
    shops = tuple(
        Venue(
            venue_id=idx,
            kind="shop",
            position=(rng.uniform(0.0, width), rng.uniform(0.0, height)),
            radius=venue_radius,
        )
        for idx in range(n_shops)
    )
    return TownLayout(width=width, height=height, companies=companies, shops=shops)


def sample_disk_point(
    center: tuple[float, float],
    radius: float,
    size: tuple[float, float],
    rng: Random,
) -> tuple[float, float]:
    """Sample a uniform point inside a disk of ``radius`` around ``center``, wrapped on torus."""
    w, h = size
    if radius == 0.0:
        return (wrap_coord(center[0], w), wrap_coord(center[1], h))
    angle = rng.uniform(0.0, 2.0 * math.pi)
    dist = radius * math.sqrt(rng.random())
    return (
        wrap_coord(center[0] + dist * math.cos(angle), w),
        wrap_coord(center[1] + dist * math.sin(angle), h),
    )


def scheduled_anchor(
    tick: int,
    *,
    home_pos: tuple[float, float],
    work_pos: tuple[float, float],
    work_radius: float,
    favorite_shops: tuple[Venue, ...],
    rng: Random,
    weekday_shop_prob: float = 0.25,
    weekend_shop_prob: float = 0.45,
) -> tuple[tuple[float, float], float]:
    """Select the scheduled venue center and jitter radius for the current hourly tick.

    Weekly cycle (168 hours): days 0..4 are weekdays, days 5..6 are weekend.
    - Weekdays 09..16: workplace.
    - Weekdays 17..19: favorite shop with ``weekday_shop_prob``, else home.
    - Weekends 11..19: favorite shop with ``weekend_shop_prob``, else home.
    - Otherwise: home (small domestic jitter so cohabiting couples stay within watch radius).
    """
    hour_of_week = tick % 168
    day_of_week = hour_of_week // 24
    hour_of_day = hour_of_week % 24

    if day_of_week < 5:
        if 9 <= hour_of_day <= 16:
            return work_pos, work_radius
        if 17 <= hour_of_day <= 19 and favorite_shops and rng.random() < weekday_shop_prob:
            shop = rng.choice(favorite_shops)
            return shop.position, shop.radius
        return home_pos, min(0.4, work_radius)

    if 11 <= hour_of_day <= 19 and favorite_shops and rng.random() < weekend_shop_prob:
        shop = rng.choice(favorite_shops)
        return shop.position, shop.radius
    return home_pos, min(0.4, work_radius)
