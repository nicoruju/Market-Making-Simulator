from collections import OrderedDict

from mmsim.types import Order, Side, Trade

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

    def submit_limit(self, order: Order, time: float = 0.0) -> list[Trade]:
        # note: this changes order.qty
        if order.id in self._index:
            raise ValueError(f"order id {order.id} is already in the book")
        trades = self._match(order.owner, order.side, order.qty, order.price, time)
        order.qty -= sum(trade.qty for trade in trades)
        if order.qty > 0:
            self.add_resting(order)
        return trades

    def submit_market(
            self, owner: str, side: Side, qty: int, time: float = 0.0
    ) -> list[Trade]:
        """Anything the book can't fill is dropped."""
        if qty <= 0:
            raise ValueError(f"qty must be positive, got {qty}")
        return self._match(owner, side, qty, None, time)

    def _match(
            self, taker: str, side: Side, qty: int, limit: int | None, time: float
    ) -> list[Trade]:
        trades: list[Trade] = []
        while qty > 0:
            best = self._best(side.opposite)
            if best is None or (limit is not None and not _crosses(side, limit, best)):
                break
            maker = next(iter(self._levels[side.opposite][best].values()))
            fill = min(qty, maker.qty)
            trades.append(Trade(time, best, fill, maker.id, maker.owner, taker, side))
            qty -= fill
            maker.qty -= fill
            if maker.qty == 0:
                self._remove(maker.id)
        return trades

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

    def best_excluding(self, side: Side, owner: str) -> int | None:
        prices = [
            price
            for price, level in self._levels[side].items()
            if any(order.owner != owner for order in level.values())
        ]
        if not prices:
            return None
        return max(prices) if side is Side.BUY else min(prices)


def _crosses(side: Side, price: int, opposite_best: int) -> bool:
    return price >= opposite_best if side is Side.BUY else price <= opposite_best
