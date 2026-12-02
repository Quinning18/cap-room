> **Data note (2026-12-02):** No slate was graded tonight. The NBA 12-01 slate (157564) had its last tip at 02:00 UTC, and nightly.py waits 5 hours after the last tip, so it doesn't qualify until 07:00 UTC. This run started at 06:41, so it should be graded tomorrow. This is a timing issue, not a data failure. Tonight's NBA slate (157582) was recorded with 96 lines for 9 games. The smoke test passed, but it flagged Tyrese Haliburton (NBA) as an expensive player with no projection, which is likely an injury or inactive status. The smoke test read 248 Sleeper lines for both NFL and NBA tonight, after 0 and 187 last night, so it's still unclear whether that count is split by sport.

# Nightly check - 2026-12-02 06:41 UTC

## NBA (last 30 graded slates)
- Projection error (avg points off per player): Sleeper 7.76, app 7.75
- Cash lineup beat the simulated field median: 20/30
- Tournament set reached the top 1%: 7/30, won 5/30
- Most recent: 2026-11-30 - Sleeper MAE 7.839, app MAE 7.779, cash no, top 1% yes

## NFL (last 6 graded slates)
- Projection error (avg points off per player): Sleeper 5.62, app 5.61
- Cash lineup beat the simulated field median: 3/6
- Tournament set reached the top 1%: 0/6, won 0/6
- Most recent: 2026-11-29 - Sleeper MAE 5.13, app MAE 5.072, cash no, top 1% no

## Changes tonight
- None
