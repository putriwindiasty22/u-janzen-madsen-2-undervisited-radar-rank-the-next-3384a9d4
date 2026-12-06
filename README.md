# Undervisited Radar: Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/putriwindiasty22/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/putriwindiasty22/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

An entry for [make.fun's Undervisited Radar bounty](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) — a small offline forecaster that reads one snapshot of Roblox game records and ranks the under-25,000-visit games most likely to pass 100,000 visits within the next 30 days. Try make.fun yourself: https://make.fun/?ref=j9d1a2d9

## How it picks

Most games that look hot are not about to break out: they had one big day that is already fading, or they have been climbing for two weeks and their climb is about to end. The forecaster guards against both traps before it believes any growth:

- **Spike clean-up.** Each day's count is capped at 2.5× the median of the days before it, so a one-day spike and its fading tail are pulled back to the level the game was actually sustaining, while a game climbing steadily is never touched.
- **Recent level.** The median of the last two cleaned days — recent enough to catch a climb in progress, sturdy enough that one odd day cannot move it.
- **Growth trend.** A least-squares line through log daily visits over the whole history since release, capped at three times the platform's own drift (never above 0.30/day). Two days of history or fewer show no trend at all, so those games are projected flat.
- **Staying power.** The level compounds for D days, where D grows with the share of visits that became favorites and with average session length, then holds the level it reached for the rest of the 30 days. A game people favorite and sit with is given a longer runway.
- **The pick bar.** Only games whose visits plus the projected next 30 days reach 85,000 are picked — twice that for launches with two days of history or fewer, whose level is a single noisy observation.
- **Dead-week gate.** When the snapshot holds at least 100 games and the platform's own daily total is drifting down (log-slope under 0.010/day), the week is dead and the answer is an empty list.

## Run it

Python 3.13, standard library only, no network, deterministic — the same snapshot always produces the same bytes.

```sh
python3 main.py            # reads every /input/<id>.in, writes /output/<id>.out
python3 main.py in.json out.json   # one snapshot, one answer
```

Each answer is `{"ranked": ["g123", ...]}`, at most ten eligible game ids, likeliest first — or an empty list on a dead week. On the kit's twelve practice snapshots it passes all twelve at the 0.4 bar (mean score 0.698), and it names the worked example's single breakout alone for a score of 1.0.

## Files

- `main.py` — the whole forecaster.
- `LICENSE` — MIT.
