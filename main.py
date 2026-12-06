#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot of Roblox game records and writes the ten eligible
games (under 25,000 total visits) most likely to pass 100,000 visits
within the 30 days after the snapshot, likeliest first.

How it works
------------
For every eligible game the forecaster builds a 30-day outlook from the
14 days of daily visits the snapshot carries:

1. Spike clean-up.  One-day spikes that fade within days are the
   snapshot's loudest liars: a game that jumped to 4,000 visits for a
   day and fell back to 150 did not grow, it spiked.  Each day's count
   is therefore capped at two and a half times the median of the days
   before it, so a spike and its decaying tail are pulled back to the
   level the game was actually sustaining.
2. Recent level.  The median of the last two cleaned days: recent
   enough to catch a game that is climbing now, robust enough that a
   single odd day cannot move it.
3. Growth trend.  A least-squares line through log(daily visits + 1)
   over the whole surviving history (the days since release).  The
   slope is capped: no game is allowed to compound faster than three
   times the whole platform's own drift, and never faster than
   0.30/day or slower than the 0.10/day floor the cap scheme sets.
   Histories of two days or fewer carry no trend at all, so their
   slope is zero; a two-day ramp says nothing about next month.
4. Staying power.  Growth only pays if it lasts.  The forecaster
   compounds the level for D days, where D grows with the share of
   visits that became favorites and with the average session length,
   then holds the level it reached for the rest of the 30 days:
   D = 6 + 40 * favorites_share + 0.7 * avg_session_min, clamped
   to the 30-day window.
5. The pick bar.  A game is picked only when its visits plus the
   projected next 30 days reach at least 85,000.  A launch with two
   days of history or fewer has to clear twice that bar: its level is
   a single noisy observation, so the evidence asked of it is doubled.

A platform-drift gate sits above all of it: when the snapshot holds
at least 100 games and the platform's own daily total is drifting
down (log-slope under 0.010/day), the week is a dead one and the
answer is an empty list.  The gate never fires on the two-game
worked example, which has far fewer than 100 games.

File layout (per the bounty rules): with no arguments the program
reads every ``/input/<id>.in`` and writes ``/output/<id>.out`` for
each.  With two arguments it reads the first as one snapshot and
writes the second as its answer.  Standard input is closed and
standard output is not read; the answer is always a file.
"""

import json
import math
import os
import sys

# A game may only be picked while it is under this many total visits.
ELIGIBLE_VISITS = 25000
# A pick needs this many predicted total visits (snapshot + next 30 days).
PICK_BAR = 85000
# Launches this young must clear a multiple of the pick bar: their
# level is a single noisy observation, so twice the evidence is required.
YOUNG_HISTORY_DAYS = 2
YOUNG_BAR_MULTIPLIER = 2.0
# The projection horizon, in days.
HORIZON_DAYS = 30
# Spike clean-up: a day may not exceed this multiple of the median of
# the days before it.
SPIKE_MULTIPLIER = 2.5
# Slope cap: three times the platform's own drift, within these bounds.
SLOPE_CAP_FLOOR = 0.10
SLOPE_CAP_CEILING = 0.30
SLOPE_CAP_DEFAULT = 0.15
PLATFORM_SLOPE_MULTIPLIER = 3.0
# The dead-week gate: it only applies to snapshots this large, and
# fires when the platform's log-slope falls under this per-day rate.
GATE_MIN_GAMES = 100
GATE_PLATFORM_SLOPE = 0.010
# Staying-power horizon: base days plus a term per unit of favorites
# share and per minute of average session length.
HORIZON_BASE_DAYS = 6.0
HORIZON_FAVORITES_DAYS = 40.0
HORIZON_SESSION_DAYS = 0.7
# At most this many picks, likeliest first.
MAX_PICKS = 10


def median(values):
    """Median of a non-empty list of numbers."""
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[middle])
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def log_slope(values):
    """Least-squares slope of log(value) against the day index.

    Values are floored at 1 so a zero day does not break the log.
    With fewer than two points there is no slope to fit.
    """
    count = len(values)
    if count < 2:
        return 0.0
    logs = [math.log(max(value, 1)) for value in values]
    mean_x = (count - 1) / 2.0
    mean_y = sum(logs) / count
    spread = sum((x - mean_x) ** 2 for x in range(count))
    if spread == 0:
        return 0.0
    return sum((x - mean_x) * (y - mean_y)
               for x, y in zip(range(count), logs)) / spread


def clean_spikes(history):
    """Pull one-day spikes (and their fading tails) back to reality.

    A day's count is capped at SPIKE_MULTIPLIER times the median of
    the days before it.  A game climbing steadily is never capped:
    its own earlier days keep the cap above its current level, while
    a day that jumps to many times its recent level is cut down, and
    the days after it are cut down against the same low median until
    the game returns to its sustained level.
    """
    cleaned = []
    for index, visits in enumerate(history):
        if index >= 2:
            cap = SPIKE_MULTIPLIER * median(history[:index])
            if cap > 0 and visits > cap:
                visits = cap
        cleaned.append(visits)
    return cleaned


def surviving_history(daily_visits):
    """The days since release: leading zeros are days before launch."""
    first = 0
    while first < len(daily_visits) and daily_visits[first] == 0:
        first += 1
    return daily_visits[first:]


def platform_slope(games):
    """Log-slope of the whole platform's daily total, or None.

    The gate needs a real platform, so snapshots smaller than
    GATE_MIN_GAMES do not get one.
    """
    if len(games) < GATE_MIN_GAMES:
        return None
    # The shortest history in the snapshot bounds the shared window,
    # so one short record cannot break the platform total.
    day_count = min(len(game["daily_visits"]) for game in games)
    totals = [sum(game["daily_visits"][day] for game in games)
              for day in range(day_count)]
    return log_slope(totals)


def growth_days(game):
    """How many days this game's growth is expected to keep compounding.

    Favorites share and session length are the staying-power signals:
    a game people favorite and sit with keeps growing longer.
    """
    visits = game["visits"]
    favorites_share = (game["favorites"] / visits) if visits else 0.0
    days = (HORIZON_BASE_DAYS
            + HORIZON_FAVORITES_DAYS * favorites_share
            + HORIZON_SESSION_DAYS * game["avg_session_min"])
    return max(0.0, min(float(HORIZON_DAYS), days))


def projected_total(game, slope_cap):
    """Predicted visits at the end of the 30 days, or None to skip.

    Returns None for ineligible games and for games with no usable
    recent level; otherwise the snapshot visits plus the projected
    next 30 days of daily visits.
    """
    if game["visits"] >= ELIGIBLE_VISITS:
        return None
    history = surviving_history(game["daily_visits"])
    if not history:
        return None
    cleaned = clean_spikes(history)
    level = median(cleaned[-2:])
    if level <= 0:
        return None
    if len(history) <= YOUNG_HISTORY_DAYS:
        # One or two days of history cannot show a trend at all.
        slope = 0.0
    else:
        slope = min(log_slope(cleaned), slope_cap)
    horizon = int(round(growth_days(game)))
    growth = math.exp(slope)
    if abs(growth - 1.0) < 1e-9:
        growing = level * horizon
    else:
        growing = level * growth * (growth ** horizon - 1.0) / (growth - 1.0)
    peak = level * (growth ** horizon)
    future = growing + peak * (HORIZON_DAYS - horizon)
    return game["visits"] + future, len(history)


def rank_games(snapshot):
    """The ranked picks for one snapshot, likeliest first."""
    games = snapshot.get("games", [])
    drift = platform_slope(games)
    if drift is not None and drift < GATE_PLATFORM_SLOPE:
        # A dead week: nothing broke out, so pick nothing.
        return []
    if drift is None:
        slope_cap = SLOPE_CAP_DEFAULT
    else:
        slope_cap = max(SLOPE_CAP_FLOOR,
                        min(SLOPE_CAP_CEILING,
                            PLATFORM_SLOPE_MULTIPLIER * drift))
    scored = []
    for game in games:
        outcome = projected_total(game, slope_cap)
        if outcome is None:
            continue
        predicted, history_days = outcome
        bar = PICK_BAR
        if history_days <= YOUNG_HISTORY_DAYS:
            bar *= YOUNG_BAR_MULTIPLIER
        if predicted >= bar:
            # The id breaks ties so repeated runs are byte-identical.
            scored.append((-predicted, game["id"]))
    scored.sort()
    return [game_id for _, game_id in scored[:MAX_PICKS]]


def solve_file(input_path, output_path):
    """Read one snapshot, rank it, and write the answer file."""
    with open(input_path, "r", encoding="utf-8-sig") as handle:
        snapshot = json.load(handle)
    ranked = rank_games(snapshot)
    answer = json.dumps({"ranked": ranked}) + "\n"
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(answer)


def main(argv):
    if len(argv) == 1:
        # No arguments: every case mounted under /input, one answer
        # per case under /output.
        input_dir = "/input"
        output_dir = "/output"
        case_files = sorted(name for name in os.listdir(input_dir)
                            if name.endswith(".in"))
        for name in case_files:
            stem = name[:-len(".in")]
            solve_file(os.path.join(input_dir, name),
                       os.path.join(output_dir, stem + ".out"))
        return 0
    if len(argv) == 3:
        solve_file(argv[1], argv[2])
        return 0
    sys.stderr.write("usage: main.py [input_file output_file]\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
