> **Data note (2026-12-03):** Both NBA slates from last night's backlog were graded on schedule (12-01 and 12-02). Tonight's NBA slate (157741) is small, with 3 games and 49 lines. The smoke test passed, but the app read 0 Sleeper lines for NBA a few minutes after nightly.py snapshotted 49 lines for that slate. That suggests the app's lines fetch and nightly.py's snapshot may not use the same source or time window. It's worth watching: if the app keeps showing 0 NBA lines when lines exist, live users get Sleeper-only projections.

# Nightly check - 2026-12-03 06:41 UTC

## NBA (last 30 graded slates)
- Projection error (avg points off per player): Sleeper 7.71, app 7.70
- Cash lineup beat the simulated field median: 21/30
- Tournament set reached the top 1%: 7/30, won 5/30
- Most recent: 2026-12-02 - Sleeper MAE 7.553, app MAE 7.475, cash yes, top 1% no

## NFL (last 6 graded slates)
- Projection error (avg points off per player): Sleeper 5.62, app 5.61
- Cash lineup beat the simulated field median: 3/6
- Tournament set reached the top 1%: 0/6, won 0/6
- Most recent: 2026-11-29 - Sleeper MAE 5.13, app MAE 5.072, cash no, top 1% no

## Changes tonight
- None
