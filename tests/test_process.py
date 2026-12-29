import numpy as np
import pytest

from mmsim.process import EventClock, TrueValue, make_rngs


def path(seed):
    _, value_rng, _ = make_rngs(seed)
    value = TrueValue(100, 1.0, value_rng)
    return [value.advance(0.5) for _ in range(10)]


def test_same_seed_gives_same_path():
    assert path(1) == path(1)


def test_different_seeds_give_different_paths():
    assert path(1) != path(2)


def test_rngs_are_independent():
    clock_rng, value_rng, flow_rng = make_rngs(1)
    draws = {rng.standard_normal() for rng in (clock_rng, value_rng, flow_rng)}
    assert len(draws) == 3


def test_average_gap_is_one_over_rate():
    clock = EventClock(10, np.random.default_rng(0))
    gaps = [clock.next_gap() for _ in range(10_000)]
    assert min(gaps) > 0
    assert np.mean(gaps) == pytest.approx(0.1, rel=0.15)


def test_variance_grows_with_time():
    sigma, dt, steps = 2.0, 0.5, 10
    rng = np.random.default_rng(0)
    moves = []
    for _ in range(2_000):
        value = TrueValue(100, sigma, rng)
        for _ in range(steps):
            end = value.advance(dt)
        moves.append(end - 100)
    assert np.mean(moves) == pytest.approx(0, abs=0.5)
    assert np.var(moves) == pytest.approx(sigma**2 * dt * steps, rel=0.15)
