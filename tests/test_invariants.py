import numpy as np
import pytest

from mmsim.book import OrderBook
from mmsim.types import Order, Side

N_OPERATIONS = 10_000


def check_invariants(book):
    bid, ask = book.best_bid(), book.best_ask()
    if bid is not None and ask is not None:
        assert bid < ask

    found = {}
    for side, levels in book._levels.items():
        for price, level in levels.items():
            assert level, f"empty level left at {price}"
            for order_id, order in level.items():
                assert (order.id, order.side, order.price) == (order_id, side, price)
                assert order.qty > 0
                found[order_id] = (side, price)
    assert found == book._index


def resting_qty(book):
    return sum(
        order.qty
        for levels in book._levels.values()
        for level in levels.values()
        for order in level.values()
    )


@pytest.mark.parametrize("seed", range(3))
def test_random_operations_preserve_invariants(seed):
    rng = np.random.default_rng(seed)
    book = OrderBook()
    counts = {"limit": 0, "market": 0, "cancel": 0, "trade": 0}

    for step in range(N_OPERATIONS):
        operation = str(rng.choice(["limit", "market", "cancel"], p=[0.6, 0.2, 0.2]))
        side = Side.BUY if rng.random() < 0.5 else Side.SELL
        qty = int(rng.integers(1, 11))
        before = resting_qty(book)

        if operation == "limit":
            price = int(rng.integers(90, 111))
            trades = book.submit_limit(Order(step, "a", side, price, qty), step)
            traded = sum(t.qty for t in trades)
            # each fill takes qty off both orders
            assert resting_qty(book) == before + qty - 2 * traded
        elif operation == "market":
            trades = book.submit_market("b", side, qty, step)
            traded = sum(t.qty for t in trades)
            assert traded <= qty
            assert resting_qty(book) == before - traded
        else:
            trades = []
            # sometimes try an id that was never used
            live = list(book._index)
            order_id = int(rng.choice(live)) if live and rng.random() < 0.9 else -1
            assert book.cancel(order_id) is (order_id != -1)

        counts[operation] += 1
        counts["trade"] += len(trades)
        check_invariants(book)

    assert all(count > 500 for count in counts.values()), counts
