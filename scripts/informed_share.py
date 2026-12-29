import numpy as np

from mmsim.simulation import run

SEEDS = range(40)

print("informed  trades   gap")
for share in [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]:
    results = [run(seed, informed_share=share) for seed in SEEDS]
    trades = np.mean([len(r.trades) for r in results])
    gap = np.mean([np.mean(np.abs(np.subtract(r.values, r.mids))) for r in results])
    print(f"{share:>8.0%}  {trades:>6,.0f}  {gap:>4.1f}")
