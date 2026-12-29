import math
from collections.abc import Iterator

from mmsim.book import OrderBook
from mmsim.types import Order, Side, Trade


class MarketMaker:
    def __init__(self, half_spread: int, max_position: int, ids: Iterator[int], skew: float = 0) -> None:
        self.position = 0
        self.cash = 0
        self._half_spread = half_spread
        self._max_position = max_position
        self._ids = ids
        self._orders: dict[Side, Order] = {}    # its live orders, at most one per side
        self._skew: float = skew

    def quotes(self, mid: float) -> dict[Side, int]:
        centre = mid - self._skew * self.position
        bid = math.floor(centre - self._half_spread)
        ask = math.ceil(centre + self._half_spread)
        if self.position <= -self._max_position:
            return {Side.BUY: bid}
        elif self.position >= self._max_position:
            return {Side.SELL: ask}
        else:
            return {Side.BUY: bid, Side.SELL: ask}

    def on_trades(self, trades: list[Trade]) -> None:
        for trade in trades:
            if trade.maker_owner == "bot":
                side = trade.taker_side.opposite
                self.position += side * trade.qty
                self.cash -= side * trade.price * trade.qty
                if self._orders[side].qty == 0:
                    del self._orders[side]

    def update(self, book: OrderBook, mid: float, time: float) -> None:
        quotes = self.quotes(mid)
        for side in list(self._orders):
            order = self._orders[side]
            if order.price != quotes.get(side):
                book.cancel(order.id)
                del self._orders[side]

        for side, price in quotes.items():
            if side in self._orders:
                continue

            # don't let a new quote trade straight away
            best_bid, best_ask = book.best_bid(), book.best_ask()
            if side is Side.BUY and best_ask is not None:
                price = min(price, best_ask - 1)
            if side is Side.SELL and best_bid is not None:
                price = max(price, best_bid + 1)

            order = Order(next(self._ids), "bot", side, price, 1)
            if book.submit_limit(order, time):
                raise RuntimeError("bot's quote traded immediately")
            self._orders[side] = order
