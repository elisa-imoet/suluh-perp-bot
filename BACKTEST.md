# Backtest evidence (v2 parameter choice)

Data: CoinGecko free public hourly prices, BTC/ETH/SOL, 30 days to
2026-12-27 (721 hourly points). Sessions simulated 2x/day, exits only at
session checks. BTC fell about -20% over the window, so it is a
down-trend stress test, not a cherry-picked uptrend.

Correlations (hourly log returns): BTC-ETH 0.883, BTC-SOL 0.857,
ETH-SOL 0.885. Triple same-direction exposure is one bet, not three.

Key results (return / max drawdown / fills / MPPM gamma=10 approx):
- v1 long-only, clip $2,000 x3, TP +0.8% SL -0.6%: -0.144% / -0.756% / 137 / -0.02
- Long/short + vol sizing + corr cap, no vol skip: +0.039% / -0.325% / 178 / +0.005
- Long/short plain $2,000 x3 no guards: +0.312% / -0.999% / 255 / +0.034
  (higher raw return, 3x the drawdown; MPPM gamma=10 punishes that path)
- Grid best region: threshold 0.8%-1.5%, TP +1.0%, SL -0.5%:
  +0.097% to +0.111% / -0.28% to -0.31% / MPPM +0.012 to +0.014
- Vol skip at 4%/day hurt (-0.20%): momentum entries in high vol were
  the profitable shorts. Only an 8%/day tail skip is kept.
- Removing corr cap: drawdown -0.65%. Removing vol sizing: -0.69%.

Chosen v2: threshold 0.8%, TP +1.0%, SL -0.5%, long/short momentum,
vol sizing clip clamp($2,000*2%/rv, $500, $2,000), max 2 names with
second clip halved, daily drawdown guard -0.5%, tail vol skip 8%/day.
Backtest is evidence for parameter choice, not a profit promise; the
race window can differ and MPPM must still finish above zero to pay.
