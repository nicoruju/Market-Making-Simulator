"""Try a range of gammas for Avellaneda-Stoikov and plot profit against risk."""

from multiprocessing import Pool
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from mmsim.metrics import measure
from mmsim.simulation import run

SEEDS = range(100, 200)
K = 1.44  # from estimate_k.py
GAMMAS = [0.0001, 0.0005, 0.001, 0.002, 0.005, 0.01]

BOTS = {"fixed": {"half_spread": 1}, "skewed": {"half_spread": 1, "skew": 0.1}}
BOTS |= {f"{gamma:g}": {"gamma": gamma, "k": K} for gamma in GAMMAS}


def run_one(job):
    name, seed = job
    metrics = measure(run(seed, **BOTS[name]))
    return {"bot": name, "pnl": metrics.pnl, "position_std": metrics.position_std}


def plot(table):
    sweep = table.loc[[f"{gamma:g}" for gamma in GAMMAS]]
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.plot(sweep["pnl_std"], sweep["pnl"], "-o", color="#257de0", label="Avellaneda-Stoikov")
    for gamma, row in sweep.iterrows():
        ax.annotate(f"γ = {gamma}", (row["pnl_std"], row["pnl"]),
                    xytext=(8, -14), textcoords="offset points", fontsize=9)
    for name, marker, color in [("fixed", "s", "#f47230"), ("skewed", "D", "#00b894")]:
        ax.plot(table.loc[name, "pnl_std"], table.loc[name, "pnl"], marker,
                color=color, markersize=9, label=name.capitalize())

    ax.set_xlabel("std of profit between runs (risk)")
    ax.set_ylabel("average profit per run")
    ax.set_title("Profit against risk, further up and left is better")
    ax.margins(0.12)
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()

    folder = Path(__file__).parent.parent / "plots"
    folder.mkdir(exist_ok=True)
    fig.savefig(folder / "gamma_sweep.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    with Pool() as pool:
        rows = pool.map(run_one, [(name, seed) for name in BOTS for seed in SEEDS])
    table = pd.DataFrame(rows).groupby("bot", sort=False).agg(
        pnl=("pnl", "mean"),
        pnl_std=("pnl", "std"),
        position_std=("position_std", "mean"),
    )
    print(table.round(1).to_string())
    plot(table)
