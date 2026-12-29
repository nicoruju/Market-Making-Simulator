from dataclasses import dataclass, field
from itertools import count

from mmsim.book import OrderBook
from mmsim.process import EventClock, TrueValue, make_rngs
from mmsim.traders import InformedTrader, NoiseTrader
from mmsim.types import Trade


@dataclass
class Result:
    times: list[float] = field(default_factory=list)
    values: list[float] = field(default_factory=list)
    mids: list[float] = field(default_factory=list)
    trades: list[Trade] = field(default_factory=list)


def run(
    seed: int,
    duration: float = 500,
    rate: float = 10,
    sigma: float = 0.5,
    informed_share: float = 0.2,
    start: float = 100,
) -> Result:
    clock_rng, value_rng, flow_rng = make_rngs(seed)
    clock = EventClock(rate, clock_rng)
    time = 0
    mid = start
    informed = InformedTrader()
    noise = NoiseTrader(flow_rng, count())
    book = OrderBook()
    value = TrueValue(start, sigma, value_rng)
    result = Result()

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
        result.times.append(time)
        result.values.append(v)
        result.mids.append(mid)
        result.trades.extend(trades)
