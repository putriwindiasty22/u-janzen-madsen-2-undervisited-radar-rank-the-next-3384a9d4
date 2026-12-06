# u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/putriwindiasty22/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/putriwindiasty22/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

**Undervisited Radar: Rank the Next Roblox Breakout** — a forecaster that reads one snapshot of Roblox game records and writes a ranked list of at most 10 game ids: the games under 25,000 total visits it expects to pass 100,000 visits within the 30 days after the snapshot, likeliest first.

Bounty: https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4
Referral: https://make.fun/?ref=j9d1a2d9

## Run it

```sh
python3 main.py
```

The program reads the snapshot from `/input/<id>.in` and writes its answer to `/output/<id>.out` (no stdin/stdout). For a local check, pass the paths explicitly:

```sh
python3 main.py examples/p01.in /tmp/p01.out
```

Python 3.13, standard library only. No network, no randomness — two runs write identical bytes. Each case runs in well under the 2-second cap.

## How it forecasts

1. **Level and growth, spike-robust.** Each game's recent daily level (mean of the last 3 days) and log-growth slope (least-squares fit over the last 7 days) are estimated from its 14 daily counts. A one-day spike is cut out of the history — only its decaying tail is credited — so a single viral day can't masquerade as sustained growth.
2. **Staying power sets the horizon.** Growth is projected 30 days forward, compounding for D days and then holding flat. D starts at 8 days and grows with the game's favorites share and average session length, the snapshot's noisy signals of how long growth lasts before it fades.
3. **New launches are a lottery.** Games with 4 or fewer days of history get a large, uncertain multiplier: most fade, a few explode, so they only make the list on a very high recent level.
4. **Dead weeks get an empty list.** When the whole platform's total daily visits are flat or falling (log-slope under 0.010/day), nothing is expected to break out and the answer is `[]` — the only passing answer on a week where nothing breaks out.
5. **Only confident picks.** A game is listed only when its predicted total visits reach 85,000; the list is capped at 10, best first.

## Practice scores

Checked against the kit's 12 public practice snapshots with the kit's own checker (`examples/reference/checker/pack/main.ts`), pass bar 0.4:

| case | score | picks | breakouts |
| --- | --- | --- | --- |
| p01 | 0.613 | 2 | 2 |
| p02 | 0.613 | 2 | 2 |
| p03 | 0.765 | 3 | 3 |
| p04 | 0.640 | 6 | 5 |
| p05 | 0.637 | 4 | 4 |
| p06 | 0.673 | 9 | 7 |
| p07 | 0.640 | 10 | 15 |
| p08 | 0.870 | 10 | 14 |
| p09 | 0.842 | 10 | 16 |
| p10 | 1.000 | 0 | 0 |
| p11 | 1.000 | 0 | 0 |
| p12 | 1.000 | 0 | 0 |

12 of 12 practice snapshots pass (mean score 0.774). The brief's example (`ex1`) also passes with a score of 1, naming `g114` alone.

## License

MIT — see [LICENSE](LICENSE).
