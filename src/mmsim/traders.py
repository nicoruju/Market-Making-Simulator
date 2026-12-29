from collections.abc import Iterator

import numpy as np

from mmsim.book import OrderBook
from mmsim.types import Order, Side, Trade


class InformedTrader:
    def act(self, book: OrderBook, value: float, time: float) -> list[Trade]:
        bid = book.best_bid()
        ask = book.best_ask()
        if ask is not None and ask < value:
            return book.submit_market("informed", Side.BUY, 1, time)
        if bid is not None and bid > value:
            return book.submit_market("informed", Side.SELL, 1, time)
        return []


class NoiseTrader:
    def __init__(self, rng: np.random.Generator, ids: Iterator[int]) -> None:
        self._rng = rng
        self._ids = ids
        self._live: list[int] = []  # ids of orders it has placed

    def act(self, book: OrderBook, mid: float, time: float) -> list[Trade]:
        side = Side.BUY if self._rng.random() < 0.5 else Side.SELL
        action = self._rng.choice(["limit", "market", "cancel"], p=[0.5, 0.25, 0.25])

        if action == "limit":
            # buys go below the mid, sells above
            price = round(mid) - side * int(self._rng.integers(1, 6))
            order = Order(next(self._ids), "noise", side, price, 1)
            self._live.append(order.id)
            return book.submit_limit(order, time)

        if action == "market":
            return book.submit_market("noise", side, 1, time)

        if self._live:
            # might have been filled already, in which case cancel does nothing
            i = int(self._rng.integers(len(self._live)))
            book.cancel(self._live.pop(i))
        return []
