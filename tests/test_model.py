"""Integration and property tests for the neutral example model."""

import pytest
from hypothesis import given, strategies as st

from mesa_starter.model import WalkModel


def test_same_seed_reproduces_trajectory() -> None:
    left, right = WalkModel(rng=42), WalkModel(rng=42)
    for _ in range(12):
        left.step()
        right.step()
        assert left.positions() == right.positions()


def test_empty_population() -> None:
    model = WalkModel(population=0, rng=0)
    model.step()
    assert model.positions() == ()


def test_negative_population_is_rejected() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        WalkModel(population=-1)


@given(population=st.integers(0, 12), ticks=st.integers(0, 15), seed=st.integers(0, 2**32 - 1))
def test_walk_invariants(population: int, ticks: int, seed: int) -> None:
    model = WalkModel(population=population, rng=seed)
    previous = model.positions()
    for _ in range(ticks):
        model.step()
        current = model.positions()
        assert len(current) == population
        assert all(abs(a - b) == 1 for a, b in zip(previous, current, strict=True))
        previous = current
    assert all(abs(p) <= ticks and (p - ticks) % 2 == 0 for p in previous)
