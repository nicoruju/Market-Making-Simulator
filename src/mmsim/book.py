from collections import OrderedDict

from mmsim.types import Order, Side

# order id -> order, oldest first
Level = OrderedDict[int, Order]


class OrderBook:
    def __init__(self) -> None:
        self._levels: dict[Side, dict[int, Level]] = {Side.BUY: {}, Side.SELL: {}}
        # order id -> (side, price), so cancel doesn't have to search
        self._index: dict[int, tuple[Side, int]] = {}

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
        if order.id in self._index:
            raise ValueError(f"order id {order.id} is already in the book")
        opposite_best = self._best(order.side.opposite)
        if opposite_best is not None and _crosses(order.side, order.price, opposite_best):
            raise ValueError(f"order {order.id} would cross the book")
        self._levels[order.side].setdefault(order.price, OrderedDict())[order.id] = order
        self._index[order.id] = (order.side, order.price)

    def cancel(self, order_id: int) -> bool:
        """Returns False if the order isn't in the book."""
        if order_id not in self._index:
            return False
        self._remove(order_id)
        return True

    def _remove(self, order_id: int) -> None:
        side, price = self._index.pop(order_id)
        level = self._levels[side][price]
        del level[order_id]
        if not level:
            del self._levels[side][price]

    def _best(self, side: Side) -> int | None:
        return self.best_bid() if side is Side.BUY else self.best_ask()


def _crosses(side: Side, price: int, opposite_best: int) -> bool:
    return price >= opposite_best if side is Side.BUY else price <= opposite_best
