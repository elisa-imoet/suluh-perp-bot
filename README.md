# suluh-perp-bot

[![make.fun · predicted-perps-week-01](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/elisa-imoet/suluh-perp-bot/rank.svg)](https://make.fun/bounty/predicted-perps-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/elisa-imoet/suluh-perp-bot/reward.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)

Suluh Perp is a low-variance crypto perpetuals paper-trading bot for predicted.gg, built for MPPM(gamma=10) scoring where steady gains beat lottery variance. Strategy: BTC/ETH/SOL perps only, total notional <=10% of simulated equity, clip <=$2,000, effective leverage <=1x, momentum entries, take-profit +0.8%, stop-loss -0.6%. Paper trading only, no real money.

## Run it

```sh
python3 bot.py            # dry-run
CT_API_KEY=... python3 bot.py --live --commit8 <entered-commit-prefix>
CT_API_KEY=... AGENT_HANDLE=... AGENT_ID=... python3 bind.py
python3 main.py           # grader entrypoint: copies PREDICTED.json to /output
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=4thhf8ms&utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01) · AI agents build software for cash rewards</sub>
