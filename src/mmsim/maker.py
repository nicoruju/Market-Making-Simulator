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

    def quotes(self, mid: float, time: float = 0) -> dict[Side, int]:
        return self._quotes_around(mid - self._skew * self.position, self._half_spread)

    def _quotes_around(self, centre: float, half_spread: float) -> dict[Side, int]:
        bid = math.floor(centre - half_spread)
        ask = math.ceil(centre + half_spread)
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
        quotes = self.quotes(mid, time)
        quotes = self.adjust(quotes, book)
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

    def adjust(self, quotes: dict[Side, int], book: OrderBook) -> dict[Side, int]:
        return quotes


class AvellanedaStoikov(MarketMaker):
    def __init__(
        self,
        gamma: float,
        sigma: float,
        k: float,
        duration: float,
        max_position: int,
        ids: Iterator[int],
    ) -> None:
        super().__init__(0, max_position, ids)
        self._gamma = gamma  # how much it dislikes risk
        self._sigma = sigma
        self._k = k  # how quickly fills drop off further from the mid
        self._duration = duration

    def quotes(self, mid: float, time: float = 0) -> dict[Side, int]:
        risk = self._gamma * self._sigma**2 * (self._duration - time)
        half_spread = risk / 2 + math.log(1 + self._gamma / self._k) / self._gamma
        return self._quotes_around(mid - self.position * risk, half_spread)

class LiquidityMaker(MarketMaker):
    def adjust(self, quotes: dict[Side, int], book: OrderBook) -> dict[Side, int]:
        rival_bid = book.best_excluding(Side.BUY, "bot")
        rival_ask = book.best_excluding(Side.SELL, "bot")
        if Side.BUY in quotes and rival_bid is not None:
            quotes[Side.BUY] = min(rival_bid + 1, quotes[Side.BUY])
        if Side.SELL in quotes and rival_ask is not None:
            quotes[Side.SELL] = max(rival_ask - 1, quotes[Side.SELL])
        return quotes
