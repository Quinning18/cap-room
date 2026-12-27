> **Smoke test FAILED (data, not app breakage; app left unchanged) (2026-12-27):** On the NBA 12-27 slate, Victor Wembanyama, Joel Embiid and Darius Garland have no projection, one more than the test allows. I checked Sleeper directly. In week 10, all three are listed as day-to-day for 12-27 with empty projected stats, and Sleeper does project them normally for their games from 12-29 onward. The app reads Sleeper's data correctly; Sleeper simply has no numbers for these game-time decisions, and DraftKings doesn't list them as OUT, so the test counts them as missing. Nothing in docs/index.html is broken, and filling in projections for day-to-day players would be a strategy change the runbook doesn't allow, so the app is unchanged. Users should see projections reappear once Sleeper posts numbers or the players are ruled out. Every other check passed.
>
> **Data note:** Graded the NBA Christmas slate (12-25) and NBA 12-26. Recorded the NBA 12-27 slate (6 games, 65 lines). The NFL 12-27 slate grades on the next run. Lines loaded (216).

# Nightly check - 2026-12-27 06:40 UTC

## NBA (last 30 graded slates)
- Projection error (avg points off per player): Sleeper 7.39, app 7.34
- Cash lineup beat the simulated field median: 21/30
- Tournament set reached the top 1%: 8/30, won 5/30
- Most recent: 2026-12-26 - Sleeper MAE 7.953, app MAE 8.001, cash yes, top 1% no

## NFL (last 9 graded slates)
- Projection error (avg points off per player): Sleeper 5.60, app 5.57
- Cash lineup beat the simulated field median: 6/9
- Tournament set reached the top 1%: 1/9, won 0/9
- Most recent: 2026-12-20 - Sleeper MAE 5.366, app MAE 5.342, cash yes, top 1% no

## Changes tonight
- None
