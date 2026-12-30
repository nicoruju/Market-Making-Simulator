"""Estimate k, how quickly fills drop off as quotes move away from the mid.

Avellaneda-Stoikov assumes fill rate = A * exp(-k * distance), so log(fill rate)
is a straight line with slope -k.
"""

import numpy as np

from mmsim.metrics import measure
from mmsim.simulation import run

SEEDS = range(50)
HALF_SPREADS = [1, 2, 3]

fill_rates = []
for half_spread in HALF_SPREADS:
    rates = [measure(run(seed, half_spread=half_spread)).fill_rate for seed in SEEDS]
    fill_rates.append(np.mean(rates))
    print(f"half-spread {half_spread}: {fill_rates[-1]:.2f} fills per unit of time")

slope, _ = np.polyfit(HALF_SPREADS, np.log(fill_rates), 1)
print(f"k = {-slope:.2f}")
