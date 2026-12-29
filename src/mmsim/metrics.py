from dataclasses import dataclass

import numpy as np

from mmsim.simulation import Result


@dataclass
class Metrics:
    pnl: float  # spread_pnl + inventory_pnl
    spread_pnl: float
    inventory_pnl: float
    position_std: float
    max_position: int
    fill_rate: float  # bot trades per unit of time


def measure(result: Result) -> Metrics:
    values = np.array(result.values)
    positions = np.array(result.positions)
    value_at = dict(zip(result.times, result.values))
    fills = [t for t in result.trades if t.maker_owner == "bot"]

    # what the bot gained against the true value at the moment of each trade
    spread_pnl = sum(t.taker_side * (t.price - value_at[t.time]) * t.qty for t in fills)
    # the position held before each price change * the change
    inventory_pnl = np.sum(positions[:-1] * np.diff(values))

    return Metrics(
        pnl=result.cash[-1] + result.positions[-1] * result.values[-1],
        spread_pnl=spread_pnl,
        inventory_pnl=float(inventory_pnl),
        position_std=float(positions.std()),
        max_position=int(np.abs(positions).max()),
        fill_rate=len(fills) / result.times[-1],
    )
