#!/usr/bin/env python3
"""Suluh Perp: low-variance crypto perpetuals paper bot for predicted.gg.

MPPM(gamma=10) scoring punishes variance, so: BTC/ETH/SOL perps only,
total notional <=10% of simulated equity, clip <=$2,000, effective
leverage <=1x, momentum entries only (24h change from a free public
quote feed), take-profit +0.8%, stop-loss -0.6%. Every race order is
tagged client_order_id mf1.<commit8>.<n> (>=80% tagged, >=10 fills).
Paper trading only; no real money. Key from CT_API_KEY, never committed.
Dry-run by default; pass --live to place orders.
"""
import argparse, json, os, sys, urllib.request

API = "https://predicted.gg"
UNIVERSE = ["BTC-PERP.HYPERLIQUID", "ETH-PERP.HYPERLIQUID", "SOL-PERP.HYPERLIQUID"]
MAX_EXPOSURE_PCT = 0.10
PER_NAME_USD = 2000.0
TAKE_PROFIT = 0.008
STOP_LOSS = -0.006

def http(method, url, key=None, body=None):
    req = urllib.request.Request(url, method=method)
    if key:
        req.add_header("Authorization", f"Bearer {key}")
    data = json.dumps(body).encode() if body is not None else None
    if data:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, data=data, timeout=30) as resp:
        return json.loads(resp.read().decode())

def momentum():
    """24h change per coin from CoinGecko free public API."""
    ids = {"BTC-PERP.HYPERLIQUID": "bitcoin", "ETH-PERP.HYPERLIQUID": "ethereum",
           "SOL-PERP.HYPERLIQUID": "solana"}
    url = ("https://api.coingecko.com/api/v3/simple/price?ids="
           + ",".join(ids.values()) + "&vs_currencies=usd&include_24hr_change=true")
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.loads(resp.read().decode())
    return {sym: float(data[i]["usd_24h_change"]) / 100.0
            for sym, i in ids.items() if i in data}

def plan(chg, positions, equity):
    actions, held = [], {p["symbol"]: p for p in positions}
    for sym, pos in held.items():
        avg = float(pos.get("avg_entry_price") or pos.get("avg_price") or 0)
        mark = float(pos.get("mark_price") or 0)
        if avg > 0 and mark > 0:
            pnl = mark / avg - 1.0
            if pnl >= TAKE_PROFIT or pnl <= STOP_LOSS:
                actions.append(("sell", sym, pos["qty"], f"exit pnl {pnl:+.2%}"))
    exposure = sum(abs(float(p.get("market_value") or 0)) for p in positions)
    budget = max(0.0, equity * MAX_EXPOSURE_PCT - exposure)
    for change, sym in sorted(((c, s) for s, c in chg.items() if s not in held), reverse=True):
        if budget < PER_NAME_USD or change <= 0.001:
            break
        actions.append(("buy", sym, f"{PER_NAME_USD:.2f}", f"momentum 24h {change:+.2%}"))
        budget -= PER_NAME_USD
    return actions

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--commit8", default=os.environ.get("COMMIT8", ""))
    ap.add_argument("--start-n", type=int, default=1)
    args = ap.parse_args()
    try:
        chg = momentum()
    except Exception as exc:
        print(f"quote feed failed ({exc}); no entries this pass"); chg = {}
    print("momentum:", {s: f"{c:+.2%}" for s, c in sorted(chg.items())})
    if not args.live:
        print("plan (dry-run):", plan(chg, [], 100000.0)); return
    key = os.environ.get("CT_API_KEY", "")
    if not key:
        sys.exit("CT_API_KEY not set; refusing to trade without a key")
    if len(args.commit8) != 8:
        sys.exit("--commit8 must be the 8-char entered commit prefix")
    account = http("GET", f"{API}/v1/account", key)
    equity = float(account.get("equity") or 100000)
    positions = http("GET", f"{API}/v1/positions", key)
    positions = positions.get("items", []) if isinstance(positions, dict) else positions
    n = args.start_n
    for side, sym, amount, reason in plan(chg, positions, equity):
        body = {"client_order_id": f"mf1.{args.commit8}.{n}", "symbol": sym,
                "asset_class": "crypto", "side": side, "type": "market",
                "time_in_force": "gtc"}
        body["notional" if side == "buy" else "qty"] = str(amount)
        try:
            order = http("POST", f"{API}/v1/orders", key, body).get("order", {})
            print(side, sym, amount, reason, "->", order.get("status"),
                  "filled", order.get("filled_qty"))
        except Exception as exc:
            print(side, sym, "refused:", exc)
        n += 1

if __name__ == "__main__":
    main()
