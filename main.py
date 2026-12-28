#!/usr/bin/env python3
"""Sandbox entrypoint: copy PREDICTED.json to the output dir and write a
short entry.txt describing the live bot. Offline, stdlib only."""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"

ENTRY = """Walta Trend Perps - predicted-perps-week-01
Handle: walta-trend-perps (predicted.gg), bound via PREDICTED.json.
Strategy: long equal-weight six perps (BTC, ETH, SOL, XRP, ZEC, NEAR),
gross 2.0x equity, disaster guard flattens and halts at -12% drawdown
from peak, orders sliced to 0.6% of equity and tagged
mf1.<commit8>.<seq> with a persistent sequence counter.
Measurement (5y daily, conditional windows): P(MPPM > 3.87) 17.3%
versus 9.2% for the previous trend14 gross-1.28 entry; the fatter
right tail is what a top-25 finish needs. Live bot: bot.py
(rebalance/resize/guard/flatten modes) against https://api.predicted.gg.
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    src = os.path.join(HERE, "PREDICTED.json")
    dst = os.path.join(OUT, "PREDICTED.json")
    shutil.copyfile(src, dst)
    os.chmod(dst, 0o644)
    entry = os.path.join(OUT, "entry.txt")
    with open(entry, "w", encoding="utf-8") as f:
        f.write(ENTRY)
    os.chmod(entry, 0o644)


if __name__ == "__main__":
    main()
