"""Is skew better because it leans the right way, or just because it's wider?

Compares the fixed and skewed bots with one that leans in a random direction.
"""

from multiprocessing import Pool

import numpy as np
import pandas as pd

from mmsim import simulation
from mmsim.maker import MarketMaker
from mmsim.metrics import measure

SEEDS = range(100, 300)
SKEW = 0.1


class RandomLeanMaker(MarketMaker):
    """Picks a new random lean whenever its position changes."""

    def __init__(self, *args):
        super().__init__(*args)
        self._rng = np.random.default_rng(12345)
        self._lean = 0
        self._last_position = None

    def quotes(self, mid):
        if self.position != self._last_position:
            self._last_position = self.position
            # the skewed bot is flat about 35% of the time, so don't lean then
            if self._rng.random() < 0.35:
                self._lean = 0
            else:
                self._lean = SKEW if self._rng.random() < 0.5 else -SKEW
        return super().quotes(mid + self._lean)


def run_one(job):
    name, seed = job
    simulation.MarketMaker = RandomLeanMaker if name == "random lean" else MarketMaker
    skew = SKEW if name == "skewed" else 0
    result = simulation.run(seed, half_spread=1, skew=skew)

    value_at = dict(zip(result.times, result.values))
    earned = {"noise": 0, "informed": 0}
    for t in result.trades:
        if t.maker_owner == "bot":
            earned[t.taker_owner] += t.taker_side * (t.price - value_at[t.time]) * t.qty

    metrics = measure(result)
    return {
        "strategy": name,
        **earned,
        "inventory": metrics.inventory_pnl,
        "total": metrics.pnl,
    }


if __name__ == "__main__":
    names = ["fixed", "random lean", "skewed"]
    with Pool() as pool:
        rows = pool.map(run_one, [(name, seed) for name in names for seed in SEEDS])
    print(pd.DataFrame(rows).groupby("strategy").mean().round(1).to_string())
