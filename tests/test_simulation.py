import numpy as np
import pytest

from mmsim.simulation import run


def average_gap(result):
    return np.mean(np.abs(np.array(result.values) - np.array(result.mids)))


def test_same_seed_gives_same_result():
    assert run(1, duration=50) == run(1, duration=50)


def test_records_one_entry_per_event():
    result = run(1, duration=100)
    assert len(result.times) == len(result.values) == len(result.mids)
    assert len(result.times) == pytest.approx(1_000, rel=0.15)
    assert result.times == sorted(result.times)
    assert result.times[-1] <= 100


def test_keeps_trades_from_the_whole_run():
    result = run(1, duration=100)
    assert result.trades[0].time < 10
    assert result.trades[-1].time > 90


def test_value_path_does_not_depend_on_traders():
    a = run(1, duration=50, informed_share=0)
    b = run(1, duration=50, informed_share=0.5)
    assert a.times == b.times
    assert a.values == b.values
    assert a.mids != b.mids


def test_informed_share_controls_who_trades():
    nobody = run(1, duration=50, informed_share=0)
    everybody = run(1, duration=50, informed_share=1)
    assert {t.taker_owner for t in nobody.trades} == {"noise"}
    # nobody posts any orders, so there's nothing to trade against
    assert everybody.trades == []


def test_informed_traders_pull_mid_towards_value():
    seeds = range(5)
    without = np.mean([average_gap(run(s, informed_share=0)) for s in seeds])
    with_informed = np.mean([average_gap(run(s, informed_share=0.2)) for s in seeds])
    assert with_informed < without / 2
