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

## Why the market maker never trades straight away

The fixed-spread bot quotes the same distance either side of the mid and waits for
someone to trade with it. If a new quote would trade as soon as it's posted, the
bot moves it to one tick short of the price it would have hit. For example, if it
wants to bid 99 but someone is already selling at 98, it bids 97.

Trading straight away means paying the spread instead of earning it. That can be
worth it for a trader who knows the price is wrong, but this bot doesn't know the
true value. All it has is the mid, so if it disagrees with the best ask, the likely
reason is that its mid is out of date, not that the seller has made a mistake.

A bot with its own estimate of the true value, for example from order flow, could
take a price when the gap is big enough. This one is the simple baseline to compare
smarter bots against.
