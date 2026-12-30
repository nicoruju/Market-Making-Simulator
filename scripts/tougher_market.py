"""How does each bot cope as more of the traders are informed?"""

from multiprocessing import Pool
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from mmsim.metrics import measure
from mmsim.simulation import run

BOTS = {
    "fixed": {"half_spread": 1},
    "skewed": {"half_spread": 1, "skew": 0.1},
    "skewed, wider": {"half_spread": 2, "skew": 0.1},
    "a-s": {"gamma": 0.001, "k": 1.44},
}
COLORS = {"fixed": "#f47230", "skewed": "#00b894", "skewed, wider": "#f2a600", "a-s": "#257de0"}
SHARES = [0, 0.2, 0.4, 0.6, 0.8, 0.9, 0.95]
SEEDS = range(100, 140)


def run_one(job):
    name, share, seed = job
    metrics = measure(run(seed, informed_share=share, **BOTS[name]))
    return {"bot": name, "share": share, "seed": seed, "pnl": metrics.pnl}


def plot(mean):
    fig, ax = plt.subplots(figsize=(8, 5))
    for name, marker in zip(BOTS, "sD^o"):
        ax.plot(mean.index * 100, mean[name], marker=marker, color=COLORS[name],
                linewidth=2, label=name)
    ax.axhline(0, color="grey", linewidth=1)
    ax.set_xlabel("informed traders (%)")
    ax.set_ylabel("average profit per run")
    ax.set_title("Profit as more traders are informed")
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()

    folder = Path(__file__).parent.parent / "plots"
    folder.mkdir(exist_ok=True)
    fig.savefig(folder / "tougher_market.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    jobs = [(name, share, seed) for name in BOTS for share in SHARES for seed in SEEDS]
    with Pool() as pool:
        rows = pool.map(run_one, jobs)
    results = pd.DataFrame(rows).groupby(["share", "bot"])["pnl"]
    mean = results.mean().unstack()[list(BOTS)]

    print("average profit\n", mean.round(0).to_string())
    print("\nstandard deviation\n", results.std().unstack()[list(BOTS)].round(0).to_string())
    losses = results.agg(lambda pnl: (pnl < 0).mean() * 100).unstack()[list(BOTS)]
    print("\n% of runs that lost money\n", losses.round(0).to_string())
    plot(mean)
