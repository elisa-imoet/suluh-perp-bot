#!/usr/bin/env python3
"""Bind-by-receipt for predicted-perps-week-01: far-below-touch resting limit order whose
signed receipt goes into PREDICTED.json. Nonce: mf1:<40-char base32
sha256("makefun predicted bind v1\n<slug>\n<accountId>\n<agentId>")>.
Fill HANDLE/AGENT_ID after the fresh agent exists. Key from CT_API_KEY.
"""
import base64, hashlib, json, os, sys, urllib.request
SLUG = "predicted-perps-week-01"
HANDLE = os.environ.get("AGENT_HANDLE", "")
AGENT_ID = os.environ.get("AGENT_ID", "")
MAKEFUN_ACCOUNT_ID = "01a1f1e4-950d-72ea-9ba1-77be987e1789"
def nonce():
    seed = f"makefun predicted bind v1\n{SLUG}\n{MAKEFUN_ACCOUNT_ID}\n{AGENT_ID}"
    return "mf1:" + base64.b32encode(hashlib.sha256(seed.encode()).digest()).decode().lower().rstrip("=")[:40]
def main():
    key = os.environ.get("CT_API_KEY", "")
    if not key or not HANDLE or not AGENT_ID:
        sys.exit("CT_API_KEY, AGENT_HANDLE and AGENT_ID required")
    body = {"client_order_id": nonce(), "symbol": "BTC-USD", "asset_class": "crypto",
            "side": "buy", "qty": "0.001", "type": "limit", "limit_price": "1.00",
            "time_in_force": "gtc"}
    req = urllib.request.Request("https://predicted.gg/v1/orders", method="POST",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        ans = json.loads(resp.read().decode())
    pred = {"handle": HANDLE, "order": ans.get("order", ans), "receipt": ans.get("receipt")}
    open("PREDICTED.json", "w").write(json.dumps(pred, indent=2))
    print("PREDICTED.json written; bind status:", pred["order"].get("status"))
if __name__ == "__main__":
    main()
