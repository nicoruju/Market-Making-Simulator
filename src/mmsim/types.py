"""Core value types. Prices are integer ticks and quantities are integers."""

from dataclasses import dataclass
from enum import IntEnum


class Side(IntEnum):
    """ # side * qty is the signed change in position. """

    BUY = 1
    SELL = -1

    @property
    def opposite(self) -> "Side":
        return Side(-self)


@dataclass(slots=True)
class Order:
    """A limit order. qty is the unfilled quantity and falls as it trades."""

    id: int
    owner: str
    side: Side
    price: int
    qty: int

    def __post_init__(self) -> None:
        if self.qty <= 0:
            raise ValueError(f"qty must be positive, got {self.qty}")


@dataclass(frozen=True, slots=True)
class Trade:
    """A trade with a maker and a taker"""

    time: float
    price: int
    qty: int
    maker_order_id: int
    maker_owner: str
    taker_owner: str
    taker_side: Side

    def __post_init__(self) -> None:
        if self.qty <= 0:
            raise ValueError(f"qty must be positive, got {self.qty}")
