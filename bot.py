#!/usr/bin/env python3
"""Walta Trend Perps: long equal-weight perp bot for predicted-perps-week-01.

Strategy (measured, see backtest.py): long equal-weight across six perps
(BTC, ETH, SOL, XRP, ZEC, NEAR), gross exposure 2.0x equity, each leg
one sixth of gross. Disaster guard: drawdown -12% from peak equity
flattens everything and halts for good. Orders are sliced to at most
0.6% of equity and tagged mf1.<commit8>.<seq> with a persistent seq
saved before each order is sent, so a dropped connection can never
reuse a tag.

Modes (MODE env): rebalance | resize | guard | flatten
  resize = flatten everything (sliced), then open targets (sliced).
           Used after a resubmit so >=80% of fills carry the new tag.
ONCE=1 runs a single cycle. DRY_RUN=1 prints the plan, sends nothing.
State (seq, peak equity, halted) lives in STATE_FILE (default
./state.json, override with STATE_FILE env). API key via CT_API_KEY
env only; never printed.
"""
import json
import os
import time
import urllib.error
import urllib.request

API = os.environ.get("CT_API_URL", "https://api.predicted.gg").rstrip("/")
KEY = os.environ.get("CT_API_KEY", "")
COMMIT8 = os.environ.get("RACE_COMMIT8", "dev00000")
STATE_FILE = os.environ.get(
    "STATE_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json"))
DRY = os.environ.get("DRY_RUN") == "1"
GROSS = float(os.environ.get("GROSS", "2.0"))
SLICE_PCT = float(os.environ.get("SLICE_PCT", "0.006"))
GUARD_DD = float(os.environ.get("GUARD_DD", "0.12"))
MIN_DELTA_PCT = float(os.environ.get("MIN_DELTA_PCT", "0.003"))

SYMBOLS = [
    "BTC-PERP.HYPERLIQUID",
    "ETH-PERP.HYPERLIQUID",
    "SOL-PERP.HYPERLIQUID",
    "XRP-PERP.HYPERLIQUID",
    "ZEC-PERP.HYPERLIQUID",
    "NEAR-PERP.HYPERLIQUID",
]


def api(path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(
        API + path, data=data,
        headers={"Authorization": "Bearer " + KEY,
                 "User-Agent": "walta-trend-perps",
                 "Content-Type": "application/json",
                 "Accept": "application/json"},
        method="GET" if payload is None else "POST")
    last = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            if e.code in (409, 422):
                # idempotency conflict / rejected slice: caller skips it
                return {"order": {"status": "rejected", "filled_qty": 0,
                                  "http": e.code, "body": body[:200]}}
            last = RuntimeError(f"HTTP {e.code}: {body[:200]}")
        except Exception as e:  # connection drops mid-read happen here
            last = e
        time.sleep(2 * (attempt + 1))
    raise last


def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except Exception:
        return {"seq": 1000, "peak_equity": None, "halted": False}


def save_state(st):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f)
    os.replace(tmp, STATE_FILE)


def account():
    acc = api("/v1/account")
    equity = float(acc.get("equity") or acc.get("cash") or 0)
    return acc, equity


def positions():
    out = {}
    for p in api("/v1/positions").get("items", []):
        if p.get("asset_class") in ("crypto", "perp", None):
            out[p["symbol"]] = p
    return out


def place(sym, side, notional, st):
    st["seq"] += 1
    tag = f"mf1.{COMMIT8}.{st['seq']}"
    save_state(st)  # persist seq BEFORE sending: tags are never reused
    if DRY:
        print(f"DRY {side} {sym} notional={notional:.2f} tag={tag}")
        return notional
    resp = api("/v1/orders", {
        "client_order_id": tag, "symbol": sym, "asset_class": "crypto",
        "side": side, "type": "market", "notional": f"{notional:.2f}",
        "time_in_force": "gtc"})
    order = resp.get("order", resp)
    filled = float(order.get("filled_notional") or
                   order.get("filled_qty") or 0)
    status = order.get("status")
    print(f"{side} {sym} notional={notional:.2f} filled={filled:.2f} "
          f"tag={tag} status={status}")
    if status in ("rejected", "canceled", "cancelled"):
        return 0.0
    # market orders here fill in full when accepted; notional is the fill
    return filled if filled > 0 else notional


def trade_delta(sym, delta, equity, st):
    """Trade delta USD of notional in slices; returns order count."""
    if abs(delta) < MIN_DELTA_PCT * equity:
        return 0
    side = "buy" if delta > 0 else "sell"
    remaining = abs(delta)
    slice_usd = max(50.0, SLICE_PCT * equity)
    orders = 0
    while remaining >= 50.0:
        chunk = min(slice_usd, remaining)
        try:
            got = place(sym, side, chunk, st)
        except Exception as e:
            print(f"skip {sym}: {e}")
            break
        orders += 1
        remaining -= got if got > 0 else chunk
        if not DRY:
            time.sleep(0.3)
    return orders


def flatten(st, equity):
    pos = positions()
    orders = 0
    for sym, p in pos.items():
        mv = float(p.get("market_value") or 0)
        if mv == 0:
            continue
        orders += trade_delta(sym, -mv, equity, st)
    return orders


def rebalance(st, resize=False):
    _, equity = account()
    if st.get("halted"):
        print(f"halted equity={equity:.2f}; no orders")
        return 0
    peak = max(st.get("peak_equity") or equity, equity)
    st["peak_equity"] = peak
    save_state(st)
    if equity <= peak * (1.0 - GUARD_DD):
        print(f"GUARD: equity={equity:.2f} peak={peak:.2f} "
              f"dd={equity / peak - 1:.2%} <= -{GUARD_DD:.0%}; flatten+halt")
        orders = flatten(st, equity)
        st["halted"] = True
        save_state(st)
        return orders
    target = GROSS * equity / len(SYMBOLS)
    print(f"equity={equity:.2f} peak={peak:.2f} gross_target={GROSS}x "
          f"per_leg={target:.2f} slice={SLICE_PCT:.1%}")
    orders = 0
    if resize:
        orders += flatten(st, equity)
        time.sleep(2)
        _, equity = account()
        target = GROSS * equity / len(SYMBOLS)
    pos = positions()
    for sym in SYMBOLS:
        cur = float(pos[sym].get("market_value") or 0) if sym in pos else 0.0
        orders += trade_delta(sym, target - cur, equity, st)
    print(f"orders_this_run={orders} seq={st['seq']}")
    return orders


def guard(st):
    _, equity = account()
    peak = max(st.get("peak_equity") or equity, equity)
    st["peak_equity"] = peak
    save_state(st)
    dd = equity / peak - 1.0
    print(f"guard equity={equity:.2f} peak={peak:.2f} dd={dd:.2%} "
          f"halted={st.get('halted', False)}")
    if not st.get("halted") and dd <= -GUARD_DD:
        print("GUARD TRIGGERED: flattening and halting")
        flatten(st, equity)
        st["halted"] = True
        save_state(st)


def main():
    mode = os.environ.get("MODE", "rebalance")
    st = load_state()
    if st["seq"] < 1000:
        st["seq"] = 1000
    if mode == "guard":
        guard(st)
    elif mode == "flatten":
        _, equity = account()
        print("flatten orders=", flatten(st, equity))
    elif mode == "resize":
        rebalance(st, resize=True)
    else:
        rebalance(st)
    save_state(st)


if __name__ == "__main__":
    main()
