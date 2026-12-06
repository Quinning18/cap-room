> **Data note (2026-12-06):** NBA 12-04 graded (both projections ran high on error that night: Sleeper off by 8.90 points per player, app 8.82). Recorded the NBA 12-06 slate (4 games, 81 lines). The NFL Sunday slate (157298) is still pending and should grade on the 12-07 run. The new NFL weather adjustment (b236eba) is live, and the smoke test passed with it: NFL loaded 303 projected players with no page errors. nightly.py grades the app as Sleeper blended with lines and doesn't apply the weather adjustment, so these grades don't measure it yet. Lines loaded fine tonight (276).

# Nightly check - 2026-12-06 06:40 UTC

## NBA (last 30 graded slates)
- Projection error (avg points off per player): Sleeper 7.73, app 7.72
- Cash lineup beat the simulated field median: 21/30
- Tournament set reached the top 1%: 6/30, won 4/30
- Most recent: 2026-12-04 - Sleeper MAE 8.9, app MAE 8.816, cash yes, top 1% no

## NFL (last 6 graded slates)
- Projection error (avg points off per player): Sleeper 5.62, app 5.61
- Cash lineup beat the simulated field median: 3/6
- Tournament set reached the top 1%: 0/6, won 0/6
- Most recent: 2026-11-29 - Sleeper MAE 5.13, app MAE 5.072, cash no, top 1% no

## Changes tonight
- None
