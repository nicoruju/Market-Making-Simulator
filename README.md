# mmsim

A limit order book and market-making simulator in Python.
Install with `pip install -e ".[dev]"`, then run the tests with `pytest`.

## How many informed traders does a market need?

The simulator has a hidden true value that moves at random. Informed traders can
see it and trade whenever the book's price is wrong. Noise traders can't, and they
trade at random around the mid. They also post all the resting orders.

I varied the share of informed traders and measured how far the mid was from the
true value, averaged over 40 seeds:

| Informed share | Trades per run | Average gap, mid to true value (ticks) |
|---:|---:|---:|
| 0% | 1,240 | 6.5 |
| 10% | 1,358 | 2.5 |
| 20% | 1,288 | 1.7 |
| 30% | 1,179 | 1.5 |
| 40% | 1,032 | 1.4 |
| 50% | 874 | 1.3 |
| 60% | 710 | 1.3 |
| 70% | 540 | 1.4 |
| 80% | 360 | 1.6 |
| 90% | 184 | 2.9 |
| 95% | 93 | 3.7 |

More informed traders make the price more accurate, but only up to a point. They
correct mistakes in the price, but they need noise traders' orders to trade
against. With too few of those the mid goes stale, and at 100% nobody posts
an order so no trades happen at all.

The gap is smallest at around 50-60%, but it's nearly flat from 40% to 70%. That
range depends on the simulator's settings and isn't a claim about real markets.

Run `python scripts/informed_share.py` to reproduce the table, or
`python scripts/plot_market.py` to plot single runs.
