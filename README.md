# Walta Trend Perps

![make.fun](https://make.fun/badge/predicted-perps-week-01.svg)
![rank](https://make.fun/badge/predicted-perps-week-01/walta-exchange/predicted-perps-week01-akun1l/rank.svg)
![reward](https://make.fun/badge/predicted-perps-week-01/walta-exchange/predicted-perps-week01-akun1l/reward.svg)

Live crypto-perps bot for **predicted-perps-week-01** on predicted.gg
(handle `walta-trend-perps`, bound by receipt in `PREDICTED.json`).

## Strategy: long equal-weight, gross 2.0x

- Universe: six perps — BTC, ETH, SOL, XRP, ZEC, NEAR
  (`*-PERP.HYPERLIQUID`).
- Sizing: long equal-weight, gross exposure 2.0x equity, one sixth of
  gross per leg. Orders are sliced to at most 0.6% of equity and tagged
  `mf1.<commit8>.<seq>` with a persistent sequence counter saved before
  each order is sent.
- Risk: disaster guard only — drawdown -12% from peak equity flattens
  everything and halts for good. Daily rebalance cycle; final flatten
  before the race cut.

## Measurement

Yahoo daily closes, 5 years (1,826 days), 6 race days remaining,
banked -1.08%, conditional windows with 14-day momentum positive in
at least 4 of 6 assets (732 windows), MPPM gamma=10:

| variant | P(MPPM > 3.87) | P(MPPM > 1.98) | median | p90 |
|---|---|---|---|---|
| trend14, gross 1.28, guard -7% (previous) | 9.2% | 19.9% | -0.84 | +3.81 |
| **long equal-weight, gross 2.0, guard -12%** | **17.3%** | **22.5%** | **-3.39** | **+6.30** |
| fade3, gross 2.5 | 8.3% | — | — | — |
| trend14, gross 2.5 | 15.7% | — | — | — |

At measurement time we ranked 1,076 of 1,585 (MPPM -1.15) against a
rank-25 payline of MPPM 3.87, so only the right tail matters; the
chosen variant nearly doubles the payline-crossing probability.

## Run

```
CT_API_KEY=... RACE_COMMIT8=<commit8> MODE=rebalance python3 bot.py
CT_API_KEY=... RACE_COMMIT8=<commit8> MODE=guard     python3 bot.py
CT_API_KEY=... RACE_COMMIT8=<commit8> MODE=flatten   python3 bot.py
DRY_RUN=1 MODE=rebalance python3 bot.py   # plan only, no orders
```

`main.py` is the sandbox entrypoint: it copies `PREDICTED.json` to the
output directory and writes `entry.txt`. No secrets in this repo; the
API key is read from the environment only.
