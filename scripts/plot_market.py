import matplotlib.pyplot as plt

from mmsim.simulation import run

SEED = 10

fig, axes = plt.subplots(3, 1, sharex=True, sharey=True, figsize=(10, 7))

for ax, share in zip(axes, [0.5, 0.2, 0.8]):
    result = run(SEED, informed_share=share)
    ax.plot(result.times, result.mids, label="mid", linewidth=1)
    ax.plot(result.times, result.values, label="true value", linewidth=1)
    ax.set_title(f"{share:.0%} informed traders")
    ax.set_ylabel("price (ticks)")
    ax.legend()
    print(f"{share:.0%} informed: {len(result.times)} events, {len(result.trades)} trades")

axes[-1].set_xlabel("time")
fig.tight_layout()
plt.show()
