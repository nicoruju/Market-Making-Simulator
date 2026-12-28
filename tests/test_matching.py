import pytest

from mmsim.book import OrderBook
from mmsim.types import Order, Side, Trade


def fills(trades):
    return [(t.maker_order_id, t.price, t.qty) for t in trades]


@pytest.fixture
def book():
    # asks: 5 @ 101 (id 1), 5 @ 101 (id 2), 5 @ 102 (id 3)
    book = OrderBook()
    for id, price in ((1, 101), (2, 101), (3, 102)):
        book.submit_limit(Order(id, "maker", Side.SELL, price, 5))
    return book


def test_trade_records_both_parties(book):
    assert book.submit_market("taker", Side.BUY, 2, time=1.5) == [
        Trade(1.5, 101, 2, 1, "maker", "taker", Side.BUY)
    ]


def test_partial_fill_keeps_queue_priority(book):
    book.submit_market("taker", Side.BUY, 2)
    assert fills(book.submit_market("taker", Side.BUY, 4)) == [(1, 101, 3), (2, 101, 1)]


def test_market_order_sweeps_levels(book):
    trades = book.submit_market("taker", Side.BUY, 12)
    assert fills(trades) == [(1, 101, 5), (2, 101, 5), (3, 102, 2)]
    assert book.best_ask() == 102


def test_market_order_remainder_is_dropped(book):
    assert sum(t.qty for t in book.submit_market("taker", Side.BUY, 100)) == 15
    assert book.best_ask() is None
    assert book.best_bid() is None


def test_market_order_into_empty_book():
    assert OrderBook().submit_market("taker", Side.BUY, 1) == []


def test_market_order_rejects_non_positive_qty(book):
    with pytest.raises(ValueError):
        book.submit_market("taker", Side.BUY, 0)


def test_crossing_limit_rests_remainder(book):
    trades = book.submit_limit(Order(4, "taker", Side.BUY, 101, 12))
    assert fills(trades) == [(1, 101, 5), (2, 101, 5)]
    assert (book.best_bid(), book.best_ask()) == (101, 102)
    # 2 left over
    assert fills(book.submit_market("seller", Side.SELL, 10)) == [(4, 101, 2)]


def test_limit_trades_at_resting_price(book):
    trades = book.submit_limit(Order(4, "taker", Side.BUY, 110, 1))
    assert fills(trades) == [(1, 101, 1)]
    assert book.best_bid() is None


def test_non_crossing_limit_rests(book):
    assert book.submit_limit(Order(4, "taker", Side.BUY, 100, 1)) == []
    assert book.best_bid() == 100


def test_sell_side_hits_highest_bid_first():
    book = OrderBook()
    book.submit_limit(Order(1, "maker", Side.BUY, 98, 5))
    book.submit_limit(Order(2, "maker", Side.BUY, 99, 5))
    trades = book.submit_limit(Order(3, "taker", Side.SELL, 98, 7))
    assert fills(trades) == [(2, 99, 5), (1, 98, 2)]


def test_filled_order_cannot_be_cancelled(book):
    book.submit_market("taker", Side.BUY, 5)
    assert book.cancel(1) is False
