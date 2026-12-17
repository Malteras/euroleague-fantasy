# The player model is near what its data can give: what was tested, and what was left alone

After Round 17 he was last of 10 in his league and the model "was not working". Everything below was measured on Rounds 7–17
(11 rounds, 3,390 player-rounds with a game, the real points), with the tools in `tools/`. Agreed with Ognjen, 17 Dec 2026.

## What the data says

- **A game's points are mostly noise.** The site's projection correlates 0.42 with the real score, the plain season average
  0.42, FantaSheet's xPTS 0.46 (on the players that have one), the last 5 games 0.39, the last 3 0.36, the last game 0.26. A
  fitted blend of everything on file (leave one round out) reaches 0.44. The average miss is about 6 points on a 10-point player.
- **A fitted blend is not better than the hand-made one** where it counts: the mean points of the top 5, 10 and 30 players by
  projection differ by well under 1 point a round, inside one standard error.
- **3 in 10 players with a game do not play.** The old chance came from injury status only (corr 0.45 with playing). Minutes
  and games played give 0.54 on rounds they were not fitted on (`tools/fit_model.py`), calibrated in every fifth. It adds
  about +0.7 ± 0.4 points a round for the top 10 at 8 cr or less and nothing elsewhere, so it was **not** put in the
  projection: twelve hand-worked tests would change for no gain that can be told from noise. Revisit with more rounds.
- **The matchup bonus is about right.** A matchup point goes with +0.41% on the projection (the site assumes 0.5), r = 0.07.
  Weak, not wrong. Proposal 2 (Matchups) scored 7.7 ± 10 points a round below his own team, Proposal 1 (Quality) 0.6 to
  2.3 ± 10 below: nothing to choose, nothing better than him.
- **The coach model is calibrated.** Predicted win chance and real win rate agree in every band (0.22 → 0.24 … 0.78 → 0.76).
- **Cheap is not better value in points per credit.** 5–12 cr players return about 1.0 point a credit, under 5 cr 0.88, 15+ cr 1.18.
  Cheap players pay in team value and in being few teams' pick, not in points.
- **Captain and lineup are where the gap is.** His captains averaged 21.3 points, the highest projection among his own court and
  6th man 26.9 (a gain of 5.5 ± 3 a round). The site's lineup and captain advice on his squad was +1.4 ± 3.0 a round over him
  across 11 rounds, and about +6.8 a round since Round 11 (7 rounds, a split chosen after looking: only a lead).

## What was built

`tools/backtest.mjs` (everything above, per round, with standard errors), `tools/fit_model.py` (the chance he plays),
`tools/log_advice.mjs` (the advice at each deadline, frozen) and `tools/log_league.py` (his rank, which nothing else records).

## Consequences

- No change to `project()`. A new projection input must beat the current one on the top picks with a gain larger than its
  standard error, on rounds it was not fitted on, before it goes in.
- Judging the advice needs rank and the advice as it was shown: those are now logged from Round 18.
