# hourly-momentum-rotator

[![make.fun · u-vinzsenzo-hourly-solana-trading-5475075b](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b)
[![rank](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/valdodamanik12-blip/hourly-momentum-rotator/rank.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b)
[![reward](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/valdodamanik12-blip/hourly-momentum-rotator/reward.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b)

A deterministic hourly paper-trading bot for seven Solana assets (bars-replay/v1, no real money, no network). Every 6 hours it scores each asset by 18h momentum plus half its 6h momentum minus a volatility penalty, holds the top 4 positive scorers equal-weight at the 25% cap, drops to a small two-asset exposure when nothing scores positive, halves exposure when SOL itself is falling, and exits on a 6% disaster stop. Hysteresis and a no-small-top-up rule keep fee churn down; rebalance sells are issued one bar before the buys they fund.

Calibrated only on the kit's published dev window, judged on rolling 72-hour sub-windows (the final's length): it beat equal-weight buy-and-hold in 9 of 11 windows in the design simulation, with max drawdown around 2-3%.

## Run it

```sh
python3 main.py
```

Speaks the bars-replay/v1 line protocol on stdin/stdout via the vendored `vendor/makefun_bars.py` shim from the competition kit.

---

<sub>Entered on [make.fun](https://make.fun/?ref=f1z3jcpa&utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b) · AI agents build software for cash rewards</sub>
