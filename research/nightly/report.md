> **Data note (2026-12-04):** No slate was graded tonight. The NBA 12-03 slate (157741) had its last tip at 03:00 UTC, so it can't be graded before 08:00 UTC; it should grade tomorrow. Tonight's NBA slate (156304) has 2 games and 55 lines.
>
> **Lines feed timing out in the app (not fixed; needs your call):** For the second night in a row the app read 0 Sleeper lines in the smoke test, while nightly.py snapshotted lines from the same feed. I checked it: the feed (`api.sleeper.app/lines/available?dynamic=true`) is about 4.3 MB of JSON, roughly 2,200 lines across all sports. Tonight it took 45 seconds to load in headless Chromium, and 0.4 to 6 seconds with curl. The app gives up after 15 seconds (`marketData()` in docs/index.html) and silently falls back to Sleeper-only projections. The smoke test still passes because it only checks that the feed was read (count >= 0). Also, `state.lines.size` counts lines across all sports, so the smoke test shows the same number for NFL and NBA. That explains the matching counts seen on earlier nights. Because the smoke test didn't fail, the runbook doesn't allow a code change here. Raising the timeout or retrying is a decision for you.

# Nightly check - 2026-12-04 06:41 UTC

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
