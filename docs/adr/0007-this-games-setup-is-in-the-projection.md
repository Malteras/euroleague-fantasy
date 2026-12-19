# 7. This game's setup is in the projection

Date: 19 Dec 2026

## What was seen

Ognjen asked how strongly a player's points go with what is known before the game. Two sets were used: 2,451 player-games
of Rounds 5 to 18 (his points against his own average in his other games), and the 3,369 player-rounds of Rounds 7 to 18
in history/ (his points against the site's projection at the deadline). Three things held in both, with a 95% range that
does not reach zero (rounds drawn again 400 times):

| Known before the game | Against the projection | 95% range |
|---|---|---|
| The opponent allows his position 1% more PIR than an average team | +0.31% of his projection | 0.00 to 0.62 |
| His club is expected to win by 1 point more (the team model) | +0.73% of his projection | 0.22 to 1.34 |
| His last three games are 1 point above his season average | −0.155 points | −0.22 to −0.10 |

The last one is under 12 cr only: players of 7 to 12 cr on a run of 4+ points above their season scored 1.6 under the
projection (242 players), players of 12 cr or more on such a run scored what was projected (68 players).

What did not hold: the opponent's defence for players under 7 cr (their minutes decide), home court on its own, the pace
of the two clubs, how many points his own club scores.

Two combinations for players of 7 to 12 cr, from the 1,685 player-games of that price:

- 22+ minutes in his last three, at home, his position allowed 10%+ more: 11.3 points a game against 9.0 for the rest, 20+ in 14.2% (106 games).
- Under 20 minutes, away, his position allowed 10%+ less: 7.7 points, 20+ in 4.8% (166 games).

Players under 7 cr with 18 to 24 minutes in their last three scored 15+ in 10.5% of games, against 6.1% for all of them.
Clubs expected to win by 8 or more won by 20+ in 5 games of 26; in a 20+ win, players under 7 cr scored 15+ in 14%.

## Decision

`project()` adds this game's setup to every projection before the cut above the price (`setupAdj`, `SETUP_MU` 0.3,
`SETUP_MG` 0.7, `SETUP_HOT` 0.15 under `SETUP_HOT_CR` 12 cr). `x0` on the player is the projection without it.
Proposal 2 trusted the matchup at 0.5 on top of the projection; it still trusts it at 0.5 in all, so it now adds 0.2.

`setupOf()` names five setups and `tagsFor()` shows them as tags, each with the numbers above in its tooltip: Good setup,
Poor setup, Hot run (7 to 12 cr), Big favourite (expected margin 8+, 12+ minutes in his last three), Cheap with minutes (under 7 cr, 18+ minutes in his
last three). A player who has played this round gets none: the setup is this round's game.

## What it does and does not show

Per player the gain is small: the average miss over Rounds 7 to 18 goes from 5.30 to 5.29 points, lower in 8 of 12 rounds.

`node tools/backtest.mjs`, against his own team, a round: Proposal 1 on points +1.9 ± 11.2 before, +7.8 ± 9.8 after;
Proposal 1 at the default +3.6 ± 11.3 before, +11.7 ± 9.3 after; his squad with the site's lineup advice +4.2 ± 5.2
before, +5.1 ± 4.8 after. The three numbers were fitted on these same rounds. Fitted on eleven rounds and run on the
twelfth (with the hot run still counted at every price), Proposal 1 on points gained +0.8 ± 7.7 a round: better in 5
rounds, worse in 4. So the team gain is not shown yet; one different captain moves a round by 40 points.

The hot run was first counted at every price. Picking the ten highest projections among players of 12 cr or more was then
worse in 9 rounds of 12, so it is left out for them.

The scorecard keeps "Without this game's setup" beside "Today's projection". If it misses less in most rounds, take the
setup out.
