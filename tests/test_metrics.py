import pytest

from mmsim.metrics import measure
from mmsim.simulation import Result, run
from mmsim.types import Side, Trade


def test_small_example_by_hand():
    # buys at 99 when the value is 100, holds while it rises to 103,
    # then sells at 104
    result = Result(
        times=[1.0, 2.0, 4.0],
        values=[100, 103, 103],
        mids=[100, 103, 103],
        trades=[
            Trade(1.0, 99, 1, 0, "bot", "noise", Side.SELL),
            Trade(2.0, 50, 1, 1, "noise", "noise", Side.BUY),  # not the bot's
            Trade(4.0, 104, 1, 2, "bot", "noise", Side.BUY),
        ],
        positions=[1, 1, 0],
        cash=[-99, -99, 5],
    )
    metrics = measure(result)
    assert metrics.pnl == 5
    assert metrics.spread_pnl == 2
    assert metrics.inventory_pnl == 3
    assert metrics.max_position == 1
    assert metrics.fill_rate == 0.5


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("half_spread", [1, 3])
def test_spread_and_inventory_add_up_to_pnl(seed, half_spread):
    metrics = measure(run(seed, duration=100, half_spread=half_spread))
    assert metrics.spread_pnl + metrics.inventory_pnl == pytest.approx(metrics.pnl)


def test_max_position_counts_short_positions():
    result = Result(times=[1.0, 2.0], values=[100, 100], positions=[-4, 2], cash=[0, 0])
    assert measure(result).max_position == 4
