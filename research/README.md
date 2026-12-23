# Strategy research (November 2026)

Backtests behind Cap Room's Cash and Tournament modes. Data: Sleeper projections and box scores for
2026 NFL weeks 1-10 and NBA Oct 20 - Nov 18, plus DraftKings salaries for 7 NFL and 28 NBA past main slates.
The field is simulated (300 optimizer lineups on noisy Sleeper projections), so "cash rate" means beating
that field's median, not a real contest result. Samples are small; treat differences of a few points as noise.

| | NFL cash rate | NBA cash rate | NFL top-1% | NBA top-1% |
|---|---|---|---|---|
| Top projected lineup (Sleeper) | 71% | ~68% | | |
| Balanced (salary floors, no Questionable) | 71% (lower avg percentile) | 62% | | |
| NBA blend 60% Sleeper / 40% season avg | | 62% | | |
| 20 lineups, top-20 projected | | | 14% | 14% |
| 20 lineups, simulation-picked | | | 43% | 28% |

Measured correlations (results vs projection, NFL 2026): QB-WR1 +.37, QB-TE1 +.30, QB-WR2/3 +.24,
QB-opposing QB +.22, DST-opposing QB -.43, DST-opposing RB1 -.29. NBA teammates -.04, opponents -.02.

Projection accuracy (NBA): Sleeper MAE 7.87 DK pts; 60/40 blend with season average 7.69, but blended
lineups did worse, so the app uses Sleeper alone. Sleeper's final projections already adjust for
teammates ruled out, so building after the last injury news matters more than any adjustment.

Scripts expect the downloaded data under the `BT` path in `data.py`; `backtest.py <code dir> nfl|nba`.

## Tournament engine experiments (November 29)

`tourney_bt.py` replays 36 NBA and 8 NFL past main slates. Each engine variant picks 20 lineups; all variants on a
slate are judged against the same 400-lineup evaluation field on actual results, including the actual return of the
20 lineups in a 1,000-entry DraftKings-style payout table (`results_tournament_*.jsonl`, summarized by
`tourney_summary.py`).

| Variant | NBA return vs. old engine | NFL return vs. old engine |
|---|---|---|
| 250 candidates instead of 70 (adopted) | +0.26 ± 0.17, top-1% 28% -> 36% | +1.60 ± 0.93, top-1% 38% -> 50% |
| Pick by estimated payout | +0.15 | +1.49 |
| Higher-ceiling candidate mix | +0.09 | +0.72 |
| Leverage (discount popular players) | -0.05 | +1.16 (top-1% down) |
| Salary floor | +0.07 | +1.40 |
| NFL all QB+2+bring-back / all QB+1 | | +0.52 / -0.48 (current mix kept) |

Only the larger candidate search beat the old engine in both sports by more than one standard error.
Absolute returns are against a simulated field and run high; compare variants, not dollar amounts.

## DraftKings NFL Millionaire Maker winners (updated weekly; through week 15)

Winning lineups are in `milly_winners.json` (source: DraftKings Network's weekly "Millionaire Winning Lineup" recaps;
only the players, score and link are stored). `milly_analysis.py` matches them to each week's DraftKings salaries and
Sleeper projections/stats (downloading and caching what it needs in `research/.cache`), refuses any lineup whose
computed score is more than 4.5 points off the published score, and writes `docs/milly.json`, which THE Milly tab's
"What won" card reads. Our scoring reproduces every published score to within 0.01 except week 7 (4 points short: a
blocked extra point and a two-point return by the Bucs DST that our DST scoring does not count). Week 1 has no
DraftKings slate ID on file, so its traits are not compared.

`milly_update.py` is the weekly step: it finds new recaps through DraftKings Network's search API, reads the
"Name (12.3 FPTS)" mentions, matches them to that Sunday's main slate (from `nightly/history.json`) and proposes the
one legal lineup whose points add up to the published winning score (`--add N` saves it). Tested on past weeks it
reproduced weeks 4, 5, 6, 9 and 12 exactly; ties (week 10) and weeks without a recorded slate ID need a hand entry.

| Trait (weeks 2-15, 15 lineups incl. the week 10 tie) | Winners | Typical lineup |
|---|---|---|
| QB teammates in lineup | 1.47 (14 of 15 stacked) | 0.88 |
| Bring-back from QB's opponent | 0.87 (11 of 15) | 0.32 |
| Most players from one game | 3.40 | 2.66 |
| DST against own players | 1 of 15 (week 13) | 11% |
| Plays outside the top projected tier | 1.27 | 0.76 |
| Projected points vs. best possible | 89% | 93% |

Week 12 (ThatStunna, 217.65; Stroud + Collins with a Zay Flowers bring-back, Taylor, Hampton and Stevenson, Jets DST) fits the
pattern: QB + 1 teammate, a bring-back, 3 RBs, and no projected-tier deep plays but a 6.6%-owned Stevenson for 45.

Week 13 (jslade731, 213.3) broke the usual shape: Cam Ward + Carnell Tate (3.4% and 4.0% owned) were the only two
players from one game, with no bring-back, and the Saints DST faced the lineup's own Tucker Kraft. Low-owned
leverage (Pat Bryant 34.5, Justin Jefferson 43.9 at 11%) carried it. `nightly.py` now runs the weekly update itself.

`milly_bt.py` builds 5 lineups per week from pre-game data and compares them with the real winning score
(`results_milli_*.jsonl`). Forcing the winners' patterns (bring-back on every lineup, leverage, picking by estimated
chance of 1st) did worse than the Tournament engine (-16 +/- 7 points for the best of 5, weeks 2-11).

Spreading the five lineups across different QBs: the first run (weeks 2-11, `results_milli_spread.jsonl`) showed
+2 +/- 5 and the December 6 rerun (`results_milli_spread_w12.jsonl`) -3.2 +/- 2.3. Those runs drifted apart from
week 6 on because the backtest solver stopped at a 5-second time limit, so results depended on machine load.

December 13 rerun, weeks 2-13 (`results_milli_spread_w13.jsonl`): the solver limit is now 60 seconds, and two
copies run at the same time produced identical results, so this run is repeatable. Best of 5 lineups averaged 165.7
for the Tournament top 5. Different QBs: -0.6 +/- 3.2 (better in 2 weeks, worse in 2, the same in 8); different
games: the same; bigger pool: -1.7 +/- 1.7. Every version reached the top 0.1% once (week 8, 225.8 vs. a 259.1
winner), and none reached a winning score. Week 13: 147.4 for every version vs. jslade731's 213.3 (best of 400
simulated field lineups: 202.3). Conclusion unchanged: THE Milly keeps five different QB stacks, which spreads risk
across games at no measurable cost.
December 20 rerun, weeks 2-14 (`results_milli_spread_w14.jsonl`; weeks 2-13 identical to the run above, so
repeatable). Week 14 (dseep22494, 254.48): Tournament top 5 best 158.3, different QBs 114.9, different games 120.3,
best of 400 simulated field lineups 214.6. Over 13 weeks vs. the Tournament top 5: different QBs -3.9 +/- 4.4 (better
in 2 weeks, worse in 3), different games -3.5 +/- 4.1, bigger pool -1.6 +/- 1.6; still within noise, so THE Milly is
unchanged, but if the different-QB rule keeps trailing it should go back to the plain Tournament top 5.
December 23 rerun, weeks 2-15 (`results_milli_spread_w15.jsonl`; weeks 2-14 identical to the run above). Week 15
(brennan4, 219.2: Bryce Young + Tetairoa McMillan + Tommy Tremble with a Ja'Marr Chase bring-back): every version's
best lineup scored 173.6, 45.6 short (best of 400 simulated field lineups: 207.2). Over 14 weeks vs. the Tournament top
5: different QBs -3.6 +/- 4.1 (better 2, worse 3), different games -3.2 +/- 3.8, bigger pool -1.5 +/- 1.5. Still
within noise; THE Milly unchanged.
No backtest lineup reached a real winning score.

## Weather (December 6)

`weather_analysis.py` pulls Open-Meteo historical weather (kickoff to +3 hours) for every outdoor main-slate game in
2026 weeks 2-12 and compares actual with Sleeper-projected production (`weather_rows.json`).

| Conditions | Team-games | QB pass yds (actual/proj) | Receiving yds | Passing-game DK pts | Opposing DST |
|---|---|---|---|---|---|
| Indoors | 90 | 1.00 | 1.01 | 1.04 | 0.92 |
| Calm, dry | 96 | 1.03 | 1.04 | 1.02 | 0.93 |
| Calm + rain | 20 | 1.05 | 1.05 | 1.04 | 1.07 |
| Breezy (10-15 mph) + rain | 12 | 0.80 | 0.81 | 0.83 | 1.27 |

Rain lowered QB passing yards about 2.9% per mm during the game (standard error 1.1%); Sleeper does not adjust for
it. No main slate game had 15+ mph sustained wind through week 12, so wind uses a conservative estimate (from 12 mph,
-1.2% per mph, counting 60% of gusts) until winter games can measure it. The app scales passing yards/TDs, receiving
yards/TDs and (half as much) catches, raises the opposing DST by 75% of the passing drop, and trims kickers in rain or
wind. Indoor and retractable-roof stadiums are never adjusted.

## Hot and cold streaks vs. Sleeper projections (December 23, NFL weeks 1-15)

`hit_rate.py` tested whether a player's recent record against his Sleeper projection predicts his next game
(e.g. Jaylen Warren: under his projection in 6 straight games, weeks 10-15). The adjustment moved each projection
by a share of the player's average miss over his last 3/5/8/all games, shrunk toward zero when he had few games,
tuned on weeks 4-10 and checked on weeks 11-15 (3,010 player-games). No setting helped: the best was +0.004 points
of error on the tuning weeks and +0.002 on the check weeks (zero to slightly worse). Players who missed their last
3 projections by 25%+ scored 0.95x their next projection; players who beat their last 3 by 25%+ scored 0.96x;
everyone else 0.99x. Both streak groups came in a little low, so a streak is not a signal in either direction, and
neither gap is distinguishable from zero (95% ranges -14% to +7% and -16% to +11%). Sleeper already lowers
projections after poor games (Warren: 18.2 in week 10 to 11.7 by week 14), so the app does not add a streak adjustment.

The board now shows the streaks for information only (December 23): 🧊 cold = scored under 90% of his Sleeper
projection in each of his last 3 games played, 🔥 hot = over 110% in each (games projected under 3 points are skipped).
Projections are not changed. A "Leave out cold players" switch removes cold players from every build unless locked.
