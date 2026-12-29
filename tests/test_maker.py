from itertools import count

import pytest

from mmsim.book import OrderBook
from mmsim.maker import MarketMaker
from mmsim.types import Order, Side


@pytest.fixture
def book():
    return OrderBook()


@pytest.fixture
def bot():
    return MarketMaker(half_spread=1, max_position=10, ids=count(100))


@pytest.mark.parametrize(
    "position, expected",
    [
        (0, {Side.BUY: 99, Side.SELL: 101}),
        (9, {Side.BUY: 99, Side.SELL: 101}),
        (10, {Side.SELL: 101}),
        (-9, {Side.BUY: 99, Side.SELL: 101}),
        (-10, {Side.BUY: 99}),
    ],
)
def test_quotes_stop_at_position_limit(bot, position, expected):
    bot.position = position
    assert bot.quotes(100) == expected


def test_quotes_round_away_from_mid(bot):
    assert bot.quotes(100.5) == {Side.BUY: 99, Side.SELL: 102}


def test_update_posts_both_sides(book, bot):
    bot.update(book, 100, 0.0)
    assert (book.best_bid(), book.best_ask()) == (99, 101)


def test_update_replaces_old_quotes(book, bot):
    bot.update(book, 100, 0.0)
    bot.update(book, 103, 1.0)
    assert (book.best_bid(), book.best_ask()) == (102, 104)
    # the old ones should be gone, so one trade empties each side
    book.submit_market("noise", Side.BUY, 1)
    book.submit_market("noise", Side.SELL, 1)
    assert (book.best_bid(), book.best_ask()) == (None, None)


def test_unchanged_quotes_keep_their_place_in_the_queue(book, bot):
    bot.update(book, 100, 0.0)
    book.submit_limit(Order(1, "noise", Side.SELL, 101, 1))
    bot.update(book, 100, 1.0)
    [trade] = book.submit_market("noise", Side.BUY, 1)
    assert trade.maker_owner == "bot"


def test_round_trip_earns_the_spread(book, bot):
    bot.update(book, 100, 0.0)
    bot.on_trades(book.submit_market("noise", Side.SELL, 1))
    assert (bot.position, bot.cash) == (1, -99)
    bot.on_trades(book.submit_market("noise", Side.BUY, 1))
    assert (bot.position, bot.cash) == (0, 2)


def test_filled_side_is_posted_again(book, bot):
    bot.update(book, 100, 0.0)
    bot.on_trades(book.submit_market("noise", Side.BUY, 1))
    assert book.best_ask() is None
    bot.update(book, 100, 1.0)
    assert (book.best_bid(), book.best_ask()) == (99, 101)


def test_ignores_other_peoples_trades(book, bot):
    book.submit_limit(Order(1, "noise", Side.SELL, 100, 1))
    bot.on_trades(book.submit_market("informed", Side.BUY, 1))
    assert (bot.position, bot.cash) == (0, 0)


def test_buy_steps_below_a_cheap_seller(book, bot):
    book.submit_limit(Order(1, "noise", Side.SELL, 98, 1))
    bot.update(book, 100, 0.0)
    assert (book.best_bid(), book.best_ask()) == (97, 98)


def test_sell_steps_above_a_high_buyer(book, bot):
    book.submit_limit(Order(1, "noise", Side.BUY, 102, 1))
    bot.update(book, 100, 0.0)
    assert (book.best_bid(), book.best_ask()) == (102, 103)


@pytest.mark.parametrize(
    "position, expected",
    [
        (0, {Side.BUY: 99, Side.SELL: 101}),
        (4, {Side.BUY: 97, Side.SELL: 99}),
        (-4, {Side.BUY: 101, Side.SELL: 103}),
        (10, {Side.SELL: 96}),
    ],
)
def test_skew_shifts_both_quotes_against_the_position(position, expected):
    bot = MarketMaker(half_spread=1, max_position=10, ids=count(), skew=0.5)
    bot.position = position
    assert bot.quotes(100) == expected
