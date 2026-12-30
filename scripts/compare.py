from dataclasses import asdict

import pandas as pd

from mmsim.metrics import measure
from mmsim.simulation import run

STRATEGIES = {
    "fixed": {"half_spread": 1},
    "skewed": {"half_spread": 1, "skew": 0.1},
    "a-s": {"gamma": 0.001, "k": 1.44},  # k from estimate_k.py
}
SEEDS = range(100, 300)

rows = []
for name, settings in STRATEGIES.items():
    for seed in SEEDS:
        row = {
            "strategy": name,
            "seed": seed,
        }
        rows.append(row | asdict(measure(run(seed, **settings))))
df = pd.DataFrame(rows)
results = df.drop(columns="seed").groupby("strategy")
print("average\n", results.mean().round(2).to_string())
print("\nstandard deviation\n", results.std().round(2).to_string())
print("\nworst run\n", results["pnl"].min().round(2).to_string())

pnl = df.pivot(index="seed", columns="strategy", values="pnl")
for name in ["fixed", "a-s"]:
    difference = pnl["skewed"] - pnl[name]
    print(f"\nskewed - {name}: {difference.mean():.2f}, standard error {difference.sem():.2f}")
