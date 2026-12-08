> **Data note (2026-12-08):** The 12-07 nightly run didn't happen. Its scheduled firing was only delivered alongside tonight's, so tonight's single run covered both. Tonight it graded the backlog: NBA 12-05, NFL 12-06 and NBA 12-06. Any NBA slate for 12-07 (Monday) was never recorded, because it had already started by the time this run could record it, so that night has no grade. Tonight's NBA slate (157921) is small: 2 games, 32 lines. The NFL 12-06 grade is the first since the weather adjustment went live, but nightly.py doesn't model weather, so it doesn't measure that change. Smoke test passed and lines loaded (74).

# Nightly check - 2026-12-08 06:41 UTC

## NBA (last 30 graded slates)
- Projection error (avg points off per player): Sleeper 7.70, app 7.67
- Cash lineup beat the simulated field median: 20/30
- Tournament set reached the top 1%: 7/30, won 5/30
- Most recent: 2026-12-06 - Sleeper MAE 6.091, app MAE 6.136, cash yes, top 1% no

## NFL (last 7 graded slates)
- Projection error (avg points off per player): Sleeper 5.60, app 5.59
- Cash lineup beat the simulated field median: 4/7
- Tournament set reached the top 1%: 0/7, won 0/7
- Most recent: 2026-12-06 - Sleeper MAE 5.503, app MAE 5.475, cash yes, top 1% no

## Changes tonight
- None
