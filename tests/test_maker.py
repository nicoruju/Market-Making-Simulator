from itertools import count

import pytest

from mmsim.book import OrderBook
from mmsim.maker import AvellanedaStoikov, LiquidityMaker, MarketMaker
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


def avellaneda_stoikov(gamma=0.001):
    return AvellanedaStoikov(
        gamma=gamma, sigma=0.5, k=1.44, duration=500, max_position=10, ids=count()
    )


@pytest.mark.parametrize(
    "time, position, expected",
    [
        (0, 0, {Side.BUY: 99, Side.SELL: 101}),
        (0, 8, {Side.BUY: 98, Side.SELL: 100}),
        (0, -8, {Side.BUY: 100, Side.SELL: 102}),
        (500, 8, {Side.BUY: 99, Side.SELL: 101}),  # no time left, so no lean
        (0, 10, {Side.SELL: 100}),
    ],
)
def test_avellaneda_stoikov_quotes(time, position, expected):
    bot = avellaneda_stoikov()
    bot.position = position
    assert bot.quotes(100, time) == expected


def test_avellaneda_stoikov_half_spread():
    # with no time left it's ln(1 + gamma / k) / gamma = 0.69,
    # so from 100.5 it rounds out to 99 and 102
    assert avellaneda_stoikov().quotes(100.5, 500) == {Side.BUY: 99, Side.SELL: 102}


def test_avellaneda_stoikov_quotes_wider_when_more_risk_averse():
    def width(gamma):
        quotes = avellaneda_stoikov(gamma).quotes(100)
        return quotes[Side.SELL] - quotes[Side.BUY]

    assert width(0.02) > width(0.001)


def test_update_passes_the_time_on(book):
    bot = avellaneda_stoikov()
    bot.position = 8
    bot.update(book, 100, 500)
    assert (book.best_bid(), book.best_ask()) == (99, 101)


@pytest.mark.parametrize(
    "rival_bid, rival_ask, bid, ask",
    [
        (96, 104, 97, 103),
        (99, 101, 99, 101),  # close rivals don't make it quote tighter
        (100, 101, 99, 101),
        (96, 101, 97, 101),
        (None, 104, 99, 103),
        (None, None, 99, 101),
    ],
)
def test_liquidity_maker_quotes_just_inside_rivals(book, rival_bid, rival_ask, bid, ask):
    if rival_bid is not None:
        book.submit_limit(Order(1, "noise", Side.BUY, rival_bid, 1))
    if rival_ask is not None:
        book.submit_limit(Order(2, "noise", Side.SELL, rival_ask, 1))
    bot = LiquidityMaker(half_spread=1, max_position=10, ids=count(100))
    # the second update checks that it doesn't react to its own quotes
    for time in (0, 1):
        bot.update(book, 100, time)
        assert {side: order.price for side, order in bot._orders.items()} == {
            Side.BUY: bid,
            Side.SELL: ask,
        }


def test_liquidity_maker_keeps_to_position_limit(book):
    book.submit_limit(Order(1, "noise", Side.BUY, 96, 1))
    book.submit_limit(Order(2, "noise", Side.SELL, 104, 1))
    bot = LiquidityMaker(half_spread=1, max_position=10, ids=count(100))
    bot.position = 10
    bot.update(book, 100, 0)
    assert list(bot._orders) == [Side.SELL]
