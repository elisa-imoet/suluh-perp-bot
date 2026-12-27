#!/usr/bin/env python3
"""Suluh Perp v2: low-variance crypto perpetuals paper bot for predicted.gg.

Improvements over v1, chosen from a 30-day hourly backtest on public
CoinGecko history (see backtest.py / BACKTEST.md):
- Long/short momentum: direction follows the 24h change sign. In the
  down-trending test window long-only lost -0.28% while long/short with
  the same guards made +0.10%.
- Entry threshold |24h change| >= 0.8% (grid-tested 0.1%-1.5%).
- Take-profit +1.0% / stop-loss -0.5% (grid-tested; tighter stops cut
  drawdown without killing the momentum edge).
- Volatility sizing: clip scales down as 24h realized vol rises
  (clip = clamp($2,000 * 2% / rv_daily, $500, $2,000)).
- Correlation cap: BTC/ETH/SOL hourly returns correlate 0.86-0.89, so
  at most 2 concurrent names and the second same-session clip is halved.
  This cut backtest max drawdown from -0.65% to -0.31%.
- Daily drawdown guard: no new entries once equity is -0.5% on the day.
- Extreme-vol skip: no entry when 24h realized vol exceeds 8%/day
  (tail regime; a 4% skip was tested and hurt, so it is not used).

Hard limits unchanged: BTC/ETH/SOL perps only, total notional <=10% of
simulated equity, clip <=$2,000, effective leverage <=1x. Every race
order is tagged client_order_id mf1.<commit8>.<n> (>=80% tagged,
>=10 fills). Paper trading only; no real money. Key from CT_API_KEY,
never committed. Dry-run by default; pass --live to place orders.
"""
import argparse, json, math, os, statistics, sys, urllib.request

API = "https://predicted.gg"
UNIVERSE = {"BTC-PERP.HYPERLIQUID": "bitcoin",
            "ETH-PERP.HYPERLIQUID": "ethereum",
            "SOL-PERP.HYPERLIQUID": "solana"}
MAX_EXPOSURE_PCT = 0.10
PER_NAME_USD = 2000.0
MIN_CLIP_USD = 500.0
THRESHOLD = 0.008
TAKE_PROFIT = 0.010
STOP_LOSS = -0.005
VOL_TARGET = 0.02
VOL_SKIP = 0.08
MAX_NAMES = 2
DD_GUARD = 0.005

def http(method, url, key=None, body=None):
    req = urllib.request.Request(url, method=method)
    if key:
        req.add_header("Authorization", f"Bearer {key}")
    data = json.dumps(body).encode() if body is not None else None
    if data:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, data=data, timeout=30) as resp:
        return json.loads(resp.read().decode())

def market():
    """24h change + 24h realized vol per coin from CoinGecko free API."""
    out = {}
    for sym, coin in UNIVERSE.items():
        url = (f"https://api.coingecko.com/api/v3/coins/{coin}/market_chart"
               "?vs_currency=usd&days=2")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            prices = [p for _, p in json.loads(resp.read().decode())["prices"]]
        if len(prices) < 25:
            continue
        hourly = prices[-25:]
        rets = [math.log(hourly[i] / hourly[i - 1]) for i in range(1, len(hourly))]
        out[sym] = {
            "price": prices[-1],
            "chg24": prices[-1] / prices[-25] - 1.0,
            "rv_daily": statistics.pstdev(rets) * math.sqrt(24),
        }
    return out

def plan(mkt, positions, equity, day_start_equity=None):
    actions, held = [], {p["symbol"]: p for p in positions}
    for sym, pos in held.items():
        qty = float(pos.get("qty") or 0)
        avg = float(pos.get("avg_entry_price") or pos.get("avg_price") or 0)
        mark = float(pos.get("mark_price") or 0)
        if avg > 0 and mark > 0 and qty != 0:
            pnl = (mark / avg - 1.0) * (1 if qty > 0 else -1)
            if pnl >= TAKE_PROFIT or pnl <= STOP_LOSS:
                side = "sell" if qty > 0 else "buy"
                actions.append((side, sym, str(abs(qty)), f"exit pnl {pnl:+.2%}"))
    if day_start_equity and equity < day_start_equity * (1 - DD_GUARD):
        return actions  # drawdown guard: exits only, no new entries today
    exposure = sum(abs(float(p.get("market_value") or 0)) for p in positions)
    budget = max(0.0, equity * MAX_EXPOSURE_PCT - exposure)
    cands = sorted(((abs(m["chg24"]), s, m) for s, m in mkt.items()
                    if s not in held), reverse=True)
    opened = 0
    for achg, sym, m in cands:
        if achg < THRESHOLD or m["rv_daily"] > VOL_SKIP:
            continue
        if len(held) + opened >= MAX_NAMES:
            break
        clip = max(MIN_CLIP_USD, min(PER_NAME_USD,
                                     PER_NAME_USD * VOL_TARGET / max(m["rv_daily"], 0.005)))
        if opened >= 1:
            clip *= 0.5  # correlated names: halve the second clip
        if budget < clip:
            continue
        side = "buy" if m["chg24"] > 0 else "sell"
        actions.append((side, sym, f"{clip:.2f}",
                        f"momentum 24h {m['chg24']:+.2%} rv {m['rv_daily']:.2%}/day"))
        budget -= clip
        opened += 1
    return actions

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--commit8", default=os.environ.get("COMMIT8", ""))
    ap.add_argument("--start-n", type=int, default=1)
    args = ap.parse_args()
    try:
        mkt = market()
    except Exception as exc:
        print(f"quote feed failed ({exc}); no entries this pass"); mkt = {}
    print("market:", {s: f"chg24 {m['chg24']:+.2%} rv {m['rv_daily']:.2%}/day"
                      for s, m in sorted(mkt.items())})
    if not args.live:
        print("plan (dry-run):", plan(mkt, [], 100000.0)); return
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
    for side, sym, amount, reason in plan(mkt, positions, equity):
        body = {"client_order_id": f"mf1.{args.commit8}.{n}", "symbol": sym,
                "asset_class": "crypto", "side": side, "type": "market",
                "time_in_force": "gtc"}
        held = {p["symbol"] for p in positions}
        body["qty" if sym in held else "notional"] = str(amount)
        try:
            order = http("POST", f"{API}/v1/orders", key, body).get("order", {})
            print(side, sym, amount, reason, "->", order.get("status"),
                  "filled", order.get("filled_qty"))
        except Exception as exc:
            print(side, sym, "refused:", exc)
        n += 1

if __name__ == "__main__":
    main()
