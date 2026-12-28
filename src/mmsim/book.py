from collections import OrderedDict

from mmsim.types import Order, Side

# order id -> order, oldest first
Level = OrderedDict[int, Order]


class OrderBook:
    def __init__(self) -> None:
        self._levels: dict[Side, dict[int, Level]] = {Side.BUY: {}, Side.SELL: {}}

    def best_bid(self) -> int | None:
        return max(self._levels[Side.BUY], default=None)

    def best_ask(self) -> int | None:
        return min(self._levels[Side.SELL], default=None)

    def mid(self) -> float | None:
        bid, ask = self.best_bid(), self.best_ask()
        if bid is None or ask is None:
            return None
        return (bid + ask) / 2

    def add_resting(self, order: Order) -> None:
        opposite_best = self._best(order.side.opposite)
        if opposite_best is not None and _crosses(order.side, order.price, opposite_best):
            raise ValueError(f"order {order.id} would cross the book")
        self._levels[order.side].setdefault(order.price, OrderedDict())[order.id] = order

    def _best(self, side: Side) -> int | None:
        return self.best_bid() if side is Side.BUY else self.best_ask()


def _crosses(side: Side, price: int, opposite_best: int) -> bool:
    return price >= opposite_best if side is Side.BUY else price <= opposite_best
