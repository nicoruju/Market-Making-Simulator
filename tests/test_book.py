import pytest

from mmsim.book import OrderBook
from mmsim.types import Order, Side


def buy(id, price, qty=1, owner="alice"):
    return Order(id, owner, Side.BUY, price, qty)


def sell(id, price, qty=1, owner="bob"):
    return Order(id, owner, Side.SELL, price, qty)


@pytest.fixture
def book():
    return OrderBook()


def test_empty_book_has_no_prices(book):
    assert book.best_bid() is None
    assert book.best_ask() is None
    assert book.mid() is None


def test_best_prices_and_mid(book):
    for order in (buy(1, 98), buy(2, 99), buy(3, 97), sell(4, 103), sell(5, 102)):
        book.add_resting(order)
    assert book.best_bid() == 99
    assert book.best_ask() == 102
    assert book.mid() == 100.5


def test_one_sided_book_has_no_mid(book):
    book.add_resting(buy(1, 99))
    assert book.mid() is None


def test_add_resting_rejects_crossing_order(book):
    book.add_resting(sell(1, 100))
    with pytest.raises(ValueError):
        book.add_resting(buy(2, 100))
