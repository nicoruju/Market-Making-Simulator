from dataclasses import dataclass, field
from itertools import count

from mmsim.book import OrderBook
from mmsim.process import EventClock, TrueValue, make_rngs
from mmsim.traders import InformedTrader, NoiseTrader
from mmsim.types import Trade
from mmsim.maker import AvellanedaStoikov, MarketMaker, LiquidityMaker


@dataclass
class Result:
    times: list[float] = field(default_factory=list)
    values: list[float] = field(default_factory=list)
    mids: list[float] = field(default_factory=list)
    trades: list[Trade] = field(default_factory=list)
    positions: list[int] = field(default_factory=list)
    cash: list[int] = field(default_factory=list)


def run(
    seed: int,
    duration: float = 500,
    rate: float = 10,
    sigma: float = 0.5,
    informed_share: float = 0.2,
    start: float = 100,
    half_spread: int | None = None,
    max_position: int = 10,
    skew: float = 0,
    gamma: float | None = None,
    k: float | None = None,
    widen: bool = False,
) -> Result:
    # half_spread gives the fixed or skewed bot, gamma and k give Avellaneda-Stoikov
    clock_rng, value_rng, flow_rng = make_rngs(seed)
    clock = EventClock(rate, clock_rng)
    time = 0
    mid = start
    informed = InformedTrader()
    book = OrderBook()
    value = TrueValue(start, sigma, value_rng)
    result = Result()
    ids = count()
    noise = NoiseTrader(flow_rng, ids)

    bot = None
    if half_spread is not None:
        maker = LiquidityMaker if widen else MarketMaker
        bot = maker(half_spread, max_position, ids, skew)
    elif gamma is not None and k is not None:
        bot = AvellanedaStoikov(gamma, sigma, k, duration, max_position, ids)
    if bot is not None:
        bot.update(book, mid, time)


    while True:
        gap = clock.next_gap()
        time += gap
        if time > duration:
            return result
        v = value.advance(gap)
        if flow_rng.random() < informed_share:
            trades = informed.act(book, v, time)
        else:
            trades = noise.act(book, mid, time)
        book_mid = book.mid()
        if book_mid is not None:
            mid = book_mid
        if bot is not None:
            bot.on_trades(trades)
            bot.update(book, mid, time)
            result.positions.append(bot.position)
            result.cash.append(bot.cash)
        result.times.append(time)
        result.values.append(v)
        result.mids.append(mid)
        result.trades.extend(trades)
