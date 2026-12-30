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


def profit(result):
    return result.cash[-1] + result.positions[-1] * result.values[-1]


def test_no_bot_by_default():
    result = run(1, duration=50)
    assert result.positions == result.cash == []
    assert all(t.maker_owner != "bot" for t in result.trades)


def test_bot_records_match_its_trades():
    result = run(1, duration=100, half_spread=1)
    assert len(result.positions) == len(result.cash) == len(result.times)
    fills = [t for t in result.trades if t.maker_owner == "bot"]
    assert len(fills) > 50
    # the bot takes the opposite side to whoever traded with it
    assert result.positions[-1] == sum(-t.taker_side * t.qty for t in fills)
    assert result.cash[-1] == sum(t.taker_side * t.qty * t.price for t in fills)


def test_bot_stays_within_position_limit():
    result = run(1, half_spread=1, max_position=3)
    assert max(result.positions) == 3
    assert min(result.positions) == -3


def test_bot_does_not_change_the_value_path():
    assert run(1, duration=50).values == run(1, duration=50, half_spread=1).values


def test_fixed_spread_bot_makes_money_on_average():
    assert np.mean([profit(run(s, half_spread=1)) for s in range(5)]) > 0


def test_skew_keeps_position_closer_to_zero():
    for seed in range(5):
        fixed = run(seed, half_spread=1)
        skewed = run(seed, half_spread=1, skew=0.1)
        assert np.std(skewed.positions) < np.std(fixed.positions) / 2


def test_avellaneda_stoikov_runs_and_controls_position():
    for seed in range(3):
        fixed = run(seed, half_spread=1)
        result = run(seed, gamma=0.001, k=1.44)
        assert any(t.maker_owner == "bot" for t in result.trades)
        assert np.std(result.positions) < np.std(fixed.positions)


def test_widening_earns_more_on_average():
    normal = [profit(run(s, half_spread=1, skew=0.1)) for s in range(5)]
    widened = [profit(run(s, half_spread=1, skew=0.1, widen=True)) for s in range(5)]
    assert np.mean(widened) > np.mean(normal)
