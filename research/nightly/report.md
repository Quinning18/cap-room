> **Data note (2026-12-29):** Graded NBA 12-27. nightly.py added the week 16 Millionaire Maker winner. I checked it against the DraftKings Network recap, and the winner (jvridds), score (198.74) and all nine players, including the Browns DST, match. One quirk: the log said 2 legal lineups match the score, but the second (with the Jets DST) adds up to 194.74, not 198.74. The right lineup was chosen, but the count in that log line looks wrong. Recorded the NBA 12-29 slate (9 games, 106 lines). NBA 12-28 (158924) had its last tip at 03:30 UTC and grades next run. Smoke test passed and lines loaded (177).

# Nightly check - 2026-12-29 06:41 UTC

## Millionaire Maker
- ADDED week 16 winner jvridds (198.74): Fernando Mendoza, Brock Bowers, Ashton Jeanty, Sean Tucker, Tetairoa McMillan, Jordyn Tyson, Garrett Wilson, Caleb Douglas, Browns. Commit research/milly_winners.json, research/milly_features.json and docs/milly.json.

## NBA (last 30 graded slates)
- Projection error (avg points off per player): Sleeper 7.39, app 7.33
- Cash lineup beat the simulated field median: 22/30
- Tournament set reached the top 1%: 7/30, won 4/30
- Most recent: 2026-12-27 - Sleeper MAE 7.314, app MAE 7.183, cash yes, top 1% no

## NFL (last 10 graded slates)
- Projection error (avg points off per player): Sleeper 5.62, app 5.59
- Cash lineup beat the simulated field median: 7/10
- Tournament set reached the top 1%: 1/10, won 0/10
- Most recent: 2026-12-27 - Sleeper MAE 5.824, app MAE 5.757, cash yes, top 1% no

## Changes tonight
- None
