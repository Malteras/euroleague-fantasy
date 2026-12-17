# 6. A projection far above the price is cut

Date: 17 Dec 2026

## What was seen

Rounds 7 to 17, 3,390 player-rounds. The players the planner likes most, those projected at 1.4 × their price or more,
scored well under their projection:

| Price | Players | Projected | Scored | Share |
|---|---|---|---|---|
| 5 to 7 cr | 24 | 10.1 | 8.6 | 86% |
| 7 to 9 cr | 37 | 13.3 | 9.3 | 69% |
| 9 to 11 cr | 36 | 15.5 | 13.4 | 86% |
| 11 to 13 cr | 16 | 18.6 | 15.4 | 83% |

Players of 13 cr or more scored 95% to 97% of their projection and sat out 2% to 4% of the time; under 7 cr, 17% to 28%.
A projection far above the price is mostly a good run of games, and part of it does not come again.

## Decision

`project()` cuts the part of a projection above 0.8 × price by 35% (`BARGAIN_K`, `BARGAIN_R` in index.html):
`x = raw − 0.35 × max(0, raw − 0.8 × price)`. `raw` stays on the player; everything a reader sees uses `x`.
The two numbers are the least-squares fit on Rounds 7 to 17. Leaving each round out in turn gave the same two numbers in
8 of 11 rounds and a lower squared error in 10 of 11 (RMSE 7.39 against 7.45).

## What it does not do

It does not make the planner score more, as far as 11 rounds can show. `node tools/backtest.mjs`, Proposal 1 on points,
against his own team: −2.3 ± 10.6 a round before the cut, −5.5 ± 9.4 after. A season played round by round with real
prices and the trade limit gave 144.7 a round before and 149.6 after, against 146.5 for his own squads; a model that knows
every player's real average gave 149.2. All of these are inside each other's error. The average miss is the same 5.4
points with and without the cut; the cut moves the overall bias from 0.1 too high to 0.4 too low.

The scorecard keeps "Without the cut above his price" beside "Today's projection", so each new round shows which misses
less. If the uncut version misses less in most rounds, take the cut out.
