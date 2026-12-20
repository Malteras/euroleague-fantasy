# EuroLeague Fantasy planner

A planner for one EuroLeague Fantasy team: who to trade, who to start and who to captain each round.

## Rounds and trades

> ## ⚠️ NO TRADES BETWEEN TURNS. EVERY TRADE (THE 10 PLAYERS AND THE COACH) IS MADE BEFORE THE ROUND'S DEADLINE.
>
> **Once the first game of the round tips off, the squad is fixed until the next round.** Between turns you can only move players between bench and court, change the formation and move the captain (docs/rules.md).
>
> So anything that decides a trade (an injury, a teammate who might be out, a doubtful player) must be checked **before the deadline**, never on the player's own game day. A check that says "before Fri" for a trade decision is wrong.

**Round**:
One fantasy scoring period with one deadline (the first tip-off). Each club plays one EuroLeague game in it.
_Avoid_: Week, gameweek, matchday

**Turn**:
One game day inside a round. You can change the lineup and the captain between turns, but not trade.
A turn starts at its first tip-off (the first game of that day, whoever plays in it): every lineup and captain change for the turn is done before then, never "before my player's game".
_Avoid_: Day, session

**Lineup change**:
Between turns: a bench player who has not played comes onto the court (or in as 6th man) for any player, as long as the new
five is one of the five formations (docs/rules.md: there is no same-position rule). The player going out may already have
played: his score then counts half, as a bench score. A player who has played never comes in.
The site suggests the set of changes with the most points (each 1 point or more), checks the five is a formation after each
turn, and waits while a court player still has a game before the bench player.
_Avoid_: Swap, sub, transfer

**Points**:
A player's fantasy points for a game: PIR, +10% when his team wins (Bryant: PIR 13, win → 14.3). Every number the site shows
as a score is points, never raw PIR.
_Avoid_: PIR (for a score), FPT

**Double week**:
A calendar week holding two rounds, so every club plays twice in a few days. Each round still has its own deadline and its own trades.
_Avoid_: Double round, double-game week

**Trade**:
Swapping one squad player, or the coach, for another before a round's deadline. Up to 4 per round, counted from the squad
when the round's market opened (data.json `tradeBase`): trades already saved on My team are part of the 4. Selling a player
bought this round is still that one trade (Faye → Nebo, then Nebo → Hayes, is Faye → Hayes); bringing a sold player back frees it.
_Avoid_: Transfer, swap

**Credits in the app**:
The total credits the official app shows for a round: the number after the slash in "6.9/113.5" on its My Team screen.
Typed on My team once a round; for that round it is the team's value and what the proposal may spend, and the bank is what
is left of it after the squad and the coach. Without it the site counts last round's squad at today's prices plus its bank.
_Avoid_: budget (the proposal's own field), team value (what My team adds up to)

**Free-trade window**:
One of the 6 rounds where trades are unlimited.
_Avoid_: Wildcard, unlimited round

**Must have** (♥):
Your pick that a player is in the proposal. For a player not in your squad: bring him in, and the other trades are rebuilt around him to make room and find the credits. The planner decides who goes out for him. For one of your players: keep him, so no trade sends him out.
_Avoid_: Pin, lock, favourite

**Leave out** (⊘):
Your pick that a player is not in the proposal. For one of your players: remove him from your team this round, and the planner picks the best replacement it can afford. For a player not in your squad: don't include him in this round's trades.
_Avoid_: Ban, block, exclude

**Shortlist** (☆):
Players you want to remember, with no effect on the proposal. The planner never reads it: trades, lineup, captain and every number are the same with or without it. A player can be on the shortlist and a Must have at the same time. It lasts across rounds until you remove him; Clear picks keeps it. The Player market's Shortlist filter shows only these players.
_Avoid_: Watchlist (the site already has "Watch before the deadline" and "Minutes watch"), favourites, saved

## Projections

**Projection**:
The points a player or coach is expected to score in one round. Made before his game. Once he has played, this round's projection is the one at the
deadline and never changes, shown only beside his **score**; the Proj. column says **TBC** until next round's projection is
calculated after the round is finished.

**TBC**:
"To be calculated": the Proj. column for a player whose game this round is played. Next round's projection is made once
the round is finished.
_Avoid_: showing his score or this round's projection under Proj.
_Avoid_: xPTS (that is FantaSheet's input to it), prediction

**DTD** (Day to day):
An injury status: he may play; it is decided close to the game. The planner counts 75% of his projection (`PLAY_CHANCE`
in index.html). The data keeps "Day to day"; the site shows DTD, with this meaning in its tooltip.
_Avoid_: writing "Day to day" out on the site

**Matchup**:
How much the opponent lets a player's position score, as a percentage above or below an average team.
_Avoid_: Score spread, fixture difficulty

**Pace**:
Possessions per game in a club's games (both teams' possessions over two), from the official box scores. Faster games give every player more chances to score.
_Avoid_: tempo, speed

**Ownership**:
The share of all FantaSheet teams that own a player ("Owned by 4.3%", with the change since last round). Not his league's.
_Avoid_: popularity, pop (the data's field name)

**Differential**:
A pick about as good as the planner's (at most 4 projected points less) that far fewer teams own (at most half the share,
and at least 5 points of share less). Shown as a hint under the captain and under each incoming player; it never changes
the proposal, unless Chase rank is on (docs/adr/0003-differential-picks.md).
_Avoid_: hidden gem (a different idea, #64), punt

**Chase rank**:
A planner setting, off by default: before the deadline, each incoming player and the first captain is swapped for his
differential when he has one. A tie-break only, so a pick never gives up more than 4 projected points. No effect once the
round has started.
_Avoid_: differential mode, risk mode

**Hidden gem**:
A cheap player whose projection may lag behind his growing role. All of: costs under 6 cr; his last 3 EuroLeague games
average at least 3 minutes more than his season; this round's opponent allows his position at least 10% more PIR than an
average team (soft, shown as plus); if his domestic games are known, they are good (the Domestic form rule: PIR at least
1.1 × price + 3), and when none are known that rule is skipped. Never Out, Doubtful, or a player who has played this round.
Agreed with Ognjen, 28 Oct 2026 (#64); the numbers are constants in index.html (`GEM_PRICE`, `GEM_MIN`, `GEM_MU`).
_Avoid_: differential (a different idea: few owners), sleeper, punt

**Setup**:
What is known about a player's game before it and moves his projection: how much his opponent allows his position, how far
his club is expected to win, and (under 12 cr) how far his last three games are above or below his season
(docs/adr/0007). The tags that name a setup: **Good setup** (7 to 12 cr, 22+ minutes in his last three, at home, his position
allowed 10%+ more), **Poor setup** (7 to 12 cr, under 20 minutes, away, his position allowed 10%+ less), **Hot run** (7 to
12 cr, last three 4+ points above his season: it cools), **Big favourite** (his club expected to win by 8+, he plays 12+ minutes), **Cheap with
minutes** (under 7 cr, 18+ minutes in his last three). Never on a player who has played this round.
_Avoid_: context, situation, spot

**Include hidden gems**:
A planner setting, off by default: before the deadline, each incoming player is swapped for the best hidden gem that could
take his place. A tie-break only, so a pick never gives up more than 4 projected points; with Chase rank also on, a gem it
brought in stays (docs/adr/0004-hidden-gems.md).

**Look-ahead**:
Counting half of a player's next-round projection, with that round's matchup, when judging a trade made this round. Covers this round and the next one only, and never changes who starts or captains this round.
_Avoid_: Horizon, fixture run, multi-round

**Proposal**:
One of the planner's two sets of suggested trades. Proposal 1 ignores player matchups; Proposal 2 adds them, with the look-ahead. Coaches are judged on both rounds' opponents in both.
_Avoid_: Plan, option
