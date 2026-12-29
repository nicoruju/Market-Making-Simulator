from itertools import count

import numpy as np
import pytest

from mmsim.book import OrderBook
from mmsim.traders import InformedTrader, NoiseTrader
from mmsim.types import Order, Side


@pytest.fixture
def book():
    # bid 99, ask 101
    book = OrderBook()
    book.submit_limit(Order(1, "maker", Side.BUY, 99, 5))
    book.submit_limit(Order(2, "maker", Side.SELL, 101, 5))
    return book


@pytest.mark.parametrize("value, side, price", [(105, Side.BUY, 101), (95, Side.SELL, 99)])
def test_informed_trades_when_price_is_wrong(book, value, side, price):
    [trade] = InformedTrader().act(book, value, 0.0)
    assert (trade.taker_side, trade.price, trade.qty) == (side, price, 1)
    assert trade.taker_owner == "informed"


@pytest.mark.parametrize("value", [99, 100, 101])
def test_informed_waits_inside_the_spread(book, value):
    assert InformedTrader().act(book, value, 0.0) == []


def test_informed_handles_empty_book():
    assert InformedTrader().act(OrderBook(), 100, 0.0) == []


def test_noise_limit_orders_stay_near_the_mid():
    trader = NoiseTrader(np.random.default_rng(0), count())
    prices = {Side.BUY: set(), Side.SELL: set()}
    for _ in range(2_000):
        # new book each time so nothing gets filled
        book = OrderBook()
        trader.act(book, 100, 0.0)
        if book.best_bid() is not None:
            prices[Side.BUY].add(book.best_bid())
        if book.best_ask() is not None:
            prices[Side.SELL].add(book.best_ask())
    assert prices[Side.BUY] == {95, 96, 97, 98, 99}
    assert prices[Side.SELL] == {101, 102, 103, 104, 105}


def test_noise_action_mix(monkeypatch):
    book = OrderBook()
    calls = {"submit_limit": 0, "submit_market": 0, "cancel": 0}
    for name in calls:
        original = getattr(book, name)

        def counted(*args, name=name, original=original):
            calls[name] += 1
            return original(*args)

        monkeypatch.setattr(book, name, counted)

    trader = NoiseTrader(np.random.default_rng(0), count())
    for _ in range(4_000):
        trader.act(book, 100, 0.0)
    assert calls["submit_limit"] == pytest.approx(2_000, rel=0.1)
    assert calls["submit_market"] == pytest.approx(1_000, rel=0.1)
    assert calls["cancel"] == pytest.approx(1_000, rel=0.1)
