"""Unit and property tests for 2D toroidal geometry and town schedules."""

from __future__ import annotations

import math
from random import Random

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from cheating_simulator.geometry import (
    step_toward_torus,
    torus_delta,
    torus_distance,
    wrap_point,
)
from cheating_simulator.town import generate_town_layout, sample_disk_point, scheduled_anchor

SIZE = (100.0, 100.0)


def test_torus_delta_takes_shortest_wrapped_path() -> None:
    delta = torus_delta((95.0, 50.0), (5.0, 50.0), SIZE)
    np.testing.assert_allclose(delta, (10.0, 0.0))
    assert torus_distance((95.0, 50.0), (5.0, 50.0), SIZE) == pytest.approx(10.0)


def test_step_toward_torus_crosses_boundary_without_overshoot() -> None:
    nxt = step_toward_torus((96.0, 10.0), (4.0, 10.0), max_step=6.0, size=SIZE)
    np.testing.assert_allclose(nxt, (2.0, 10.0))
    arrived = step_toward_torus((96.0, 10.0), (4.0, 10.0), max_step=20.0, size=SIZE)
    np.testing.assert_allclose(arrived, (4.0, 10.0))


@given(
    x1=st.floats(0.0, 99.999, allow_nan=False, allow_infinity=False),
    y1=st.floats(0.0, 99.999, allow_nan=False, allow_infinity=False),
    x2=st.floats(0.0, 99.999, allow_nan=False, allow_infinity=False),
    y2=st.floats(0.0, 99.999, allow_nan=False, allow_infinity=False),
    step=st.floats(0.0, 200.0, allow_nan=False, allow_infinity=False),
)
def test_torus_geometry_invariants(x1: float, y1: float, x2: float, y2: float, step: float) -> None:
    p1 = (x1, y1)
    p2 = (x2, y2)
    d12 = torus_distance(p1, p2, SIZE)
    d21 = torus_distance(p2, p1, SIZE)
    assert d12 == pytest.approx(d21, abs=1e-9)
    assert 0.0 <= d12 <= math.hypot(50.0, 50.0) + 1e-9

    nxt = step_toward_torus(p1, p2, step, SIZE)
    assert 0.0 <= float(nxt[0]) < 100.0
    assert 0.0 <= float(nxt[1]) < 100.0
    rem = torus_distance(nxt, p2, SIZE)
    assert rem <= d12 + 1e-9


def test_geometry_validation_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="size"):
        wrap_point((1.0, 2.0), (0.0, 100.0))
    with pytest.raises(ValueError, match="size"):
        wrap_point((1.0, 2.0), np.array([100.0]))
    with pytest.raises(ValueError, match="size"):
        wrap_point((1.0, 2.0), 100.0)
    with pytest.raises(ValueError, match="size"):
        wrap_point((1.0, 2.0), (100.0,))
    with pytest.raises(ValueError, match="finite 2D"):
        wrap_point((1.0, 2.0, 3.0), SIZE)
    with pytest.raises(ValueError, match="finite 2D"):
        wrap_point(np.array([1.0, 2.0, 3.0]), SIZE)
    with pytest.raises(ValueError, match="finite 2D"):
        wrap_point(1.0, SIZE)
    with pytest.raises(ValueError, match="finite 2D"):
        wrap_point((float("nan"), 2.0), SIZE)
    with pytest.raises(ValueError, match="2D coordinates"):
        torus_delta((1.0, 2.0, 3.0), (1.0, 2.0), SIZE)
    with pytest.raises(ValueError, match="max_step"):
        step_toward_torus((1.0, 2.0), (3.0, 4.0), -1.0, SIZE)
    # Also cover negative toroidal wrapping (dst < src by < half width/height)
    np.testing.assert_allclose(torus_delta((5.0, 5.0), (95.0, 95.0), SIZE), (-10.0, -10.0))
    with pytest.raises(ValueError, match="width"):
        generate_town_layout(
            width=0.0, height=100.0, n_companies=4, n_shops=5, venue_radius=1.5, rng=Random(1)
        )
    with pytest.raises(ValueError, match="n_companies"):
        generate_town_layout(
            width=100.0, height=100.0, n_companies=0, n_shops=5, venue_radius=1.5, rng=Random(1)
        )
    with pytest.raises(ValueError, match="n_shops"):
        generate_town_layout(
            width=100.0, height=100.0, n_companies=4, n_shops=0, venue_radius=1.5, rng=Random(1)
        )
    with pytest.raises(ValueError, match="venue_radius"):
        generate_town_layout(
            width=100.0, height=100.0, n_companies=4, n_shops=5, venue_radius=-0.1, rng=Random(1)
        )


def test_town_schedule_evening_weekend_and_zero_radius() -> None:
    layout = generate_town_layout(
        width=100.0, height=100.0, n_companies=4, n_shops=5, venue_radius=1.5, rng=Random(7)
    )
    home = (10.0, 10.0)
    work = layout.companies[0].position
    shops = layout.shops[:2]
    shop_positions = {s.position for s in shops}

    # Weekday evening (hour 18) with prob=1.0 visits favorite shop; prob=0.0 stays home
    anchor_shop, _ = scheduled_anchor(
        18,
        home_pos=home,
        work_pos=work,
        work_radius=1.5,
        favorite_shops=shops,
        rng=Random(1),
        weekday_shop_prob=1.0,
    )
    assert anchor_shop in shop_positions
    anchor_stay, _ = scheduled_anchor(
        18,
        home_pos=home,
        work_pos=work,
        work_radius=1.5,
        favorite_shops=shops,
        rng=Random(1),
        weekday_shop_prob=0.0,
    )
    assert anchor_stay == home

    # Weekend daytime (day 5, hour 13 -> tick 120 + 13 = 133)
    anchor_wknd_shop, _ = scheduled_anchor(
        133,
        home_pos=home,
        work_pos=work,
        work_radius=1.5,
        favorite_shops=shops,
        rng=Random(1),
        weekend_shop_prob=1.0,
    )
    assert anchor_wknd_shop in shop_positions
    anchor_wknd_home, _ = scheduled_anchor(
        122,
        home_pos=home,
        work_pos=work,
        work_radius=1.5,
        favorite_shops=shops,
        rng=Random(1),
        weekend_shop_prob=1.0,
    )
    assert anchor_wknd_home == home
    assert sample_disk_point((100.5, 5.0), 0.0, SIZE, Random(1)) == (0.5, 5.0)


def test_town_layout_and_schedule_determinism() -> None:
    layout_a = generate_town_layout(
        width=100.0, height=100.0, n_companies=4, n_shops=5, venue_radius=1.5, rng=Random(7)
    )
    layout_b = generate_town_layout(
        width=100.0, height=100.0, n_companies=4, n_shops=5, venue_radius=1.5, rng=Random(7)
    )
    assert layout_a == layout_b
    assert len(layout_a.companies) == 4
    assert len(layout_a.shops) == 5

    home = (10.0, 10.0)
    work = layout_a.companies[0].position
    shops = layout_a.shops[:2]
    # Weekday 10:00 -> work anchor
    anchor_work, rad_work = scheduled_anchor(
        10, home_pos=home, work_pos=work, work_radius=1.5, favorite_shops=shops, rng=Random(1)
    )
    assert anchor_work == work
    assert rad_work == 1.5
    # Weekday 03:00 -> home anchor
    anchor_home, _ = scheduled_anchor(
        3, home_pos=home, work_pos=work, work_radius=1.5, favorite_shops=shops, rng=Random(1)
    )
    assert anchor_home == home
    # Sample disk stays inside bounds and within radius
    pt = sample_disk_point((99.5, 99.5), 1.5, SIZE, Random(5))
    assert 0.0 <= pt[0] < 100.0 and 0.0 <= pt[1] < 100.0
    assert torus_distance((99.5, 99.5), pt, SIZE) <= 1.5 + 1e-9
