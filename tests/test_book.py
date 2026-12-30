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


def test_cancelling_only_order_at_best_moves_best(book):
    book.add_resting(buy(1, 99))
    book.add_resting(buy(2, 98))
    assert book.cancel(1) is True
    assert book.best_bid() == 98


def test_cancel_keeps_other_orders_at_same_price(book):
    book.add_resting(buy(1, 99))
    book.add_resting(buy(2, 99))
    book.cancel(1)
    assert book.best_bid() == 99


def test_cancel_unknown_or_already_cancelled_id(book):
    book.add_resting(buy(1, 99))
    assert book.cancel(42) is False
    assert book.cancel(1) is True
    assert book.cancel(1) is False


def test_duplicate_id_is_rejected(book):
    book.add_resting(buy(1, 99))
    with pytest.raises(ValueError):
        book.add_resting(buy(1, 98))


def test_best_excluding_skips_the_owners_orders(book):
    book.add_resting(sell(1, 101, owner="bot"))
    book.add_resting(sell(2, 103, owner="bot"))
    book.add_resting(sell(3, 103, owner="noise"))
    book.add_resting(sell(4, 104, owner="noise"))
    book.add_resting(buy(5, 97, owner="noise"))
    book.add_resting(buy(6, 95, owner="noise"))
    book.add_resting(buy(7, 99, owner="bot"))
    assert book.best_excluding(Side.SELL, "bot") == 103
    assert book.best_excluding(Side.BUY, "bot") == 97


def test_best_excluding_with_nobody_else(book):
    assert book.best_excluding(Side.BUY, "bot") is None
    book.add_resting(buy(1, 99, owner="bot"))
    assert book.best_excluding(Side.BUY, "bot") is None
