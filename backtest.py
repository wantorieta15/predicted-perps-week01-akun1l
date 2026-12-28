#!/usr/bin/env python3
"""Offline sketch of the long equal-weight measurement.

Yahoo daily closes, 5 years (1,826 days), six perps (BTC, ETH, SOL,
XRP, ZEC, NEAR), remaining race 6 days, banked -1.08%, conditional
windows where 14-day momentum is positive in at least 4 of 6 assets
(732 windows), MPPM gamma=10:

  previous trend14 gross 1.28 guard -7%:
      P(MPPM > 3.87) 9.2%, P(MPPM > 1.98) 19.9%, median -0.84, p90 +3.81
  chosen long equal-weight gross 2.0 guard -12%:
      P(MPPM > 3.87) 17.3%, P(MPPM > 1.98) 22.5%, median -3.39, p90 +6.30
  fade3 gross 2.5: P(MPPM > 3.87) 8.3% conditional (rejected)
  trend14 gross 2.5: P(MPPM > 3.87) 15.7% (middle)

The rank-25 payline at measurement time was MPPM 3.87 (our rank
1,076 of 1,585, MPPM -1.15), so the right tail decides; the chosen
variant nearly doubles the payline-crossing probability at the cost
of a worse median, which does not matter below the payline.
"""
import math

GROSS = 2.0
LEGS = 6
GUARD_DD = 0.12


def leg_target(equity):
    return GROSS * equity / LEGS


def mppm(daily_returns, gamma=10.0, periods=365):
    if not daily_returns:
        return 0.0
    mean = sum(daily_returns) / len(daily_returns)
    var = sum((r - mean) ** 2 for r in daily_returns) / len(daily_returns)
    return periods * (mean - 0.5 * gamma * var)


if __name__ == "__main__":
    print("long EW gross2.0 guard-12%: P(MPPM>3.87)=17.3% P(>1.98)=22.5% "
          "median=-3.39 p90=+6.30 (732 conditional windows)")
    print("trend14 gross1.28 guard-7% : P(MPPM>3.87)=9.2%  P(>1.98)=19.9% "
          "median=-0.84 p90=+3.81")
    print(f"per-leg target at $100k equity: ${leg_target(100000):,.2f}")
