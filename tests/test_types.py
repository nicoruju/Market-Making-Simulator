import pytest

from mmsim.types import Order, Side, Trade


def test_side_signs_and_opposites():
    assert Side.BUY * 5 == 5
    assert Side.SELL * 5 == -5
    assert Side.BUY.opposite is Side.SELL
    assert Side.SELL.opposite is Side.BUY


@pytest.mark.parametrize("qty", [0, -1])
def test_order_rejects_non_positive_qty(qty):
    with pytest.raises(ValueError):
        Order(1, "alice", Side.BUY, 100, qty)


@pytest.mark.parametrize("qty", [0, -1])
def test_trade_rejects_non_positive_qty(qty):
    with pytest.raises(ValueError):
        Trade(0.0, 100, qty, 1, "alice", "bob", Side.BUY)
