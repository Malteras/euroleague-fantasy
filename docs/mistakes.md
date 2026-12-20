# Mistakes made, and what now stops them

Each entry: what went wrong, why, and the guard. Read this before changing the builder or the site.

## 22 Oct 2026 · wrong scores: Bryant 24.2 instead of 14.3
- **What:** the newest game of every player had the numbers of the game before it. The report told him to keep Bryant
  as captain; the real score (14.3) meant moving the armband to Maledon.
- **Why:** FantaSheet marks a price change that is not final with a "*" (`− 0.2 *`). The game-log regex did not allow it,
  skipped that row and ran on into the next row, keeping the date of the first. No error, no warning.
  And the number was used without anyone checking it.
- **Guard:** the builder takes the scores of the current round from the official EuroLeague box scores
  (`official_games` / `apply_official` in tools/elbuild.py; tests in tools/test_elbuild.py). It reads only the games played
  in the current round. Never give a captain or lineup call from a score that was not checked.

## 22 Oct 2026 · trades proposed after the round had started
- **What:** after turn 1 of Round 7 the planner proposed 7 trades, some for players who had already played (Carr, Alston, Baldasso).
- **Why:** the planner was built only for the deadline. Nothing used the played games to see that the round had started.
- **Guard:** docs/adr/0002-a-round-in-progress.md; `roundStarted()` / `TRADES_CLOSED` in index.html.

## 22 Oct 2026 · the plan re-picked a played turn
- **What:** after turn 1 the plan made Diarra the turn-1 captain (because he scored 22) instead of showing Bryant, the real captain,
  with his 14.3. The "keep or move" decision was shown under turn 1 instead of turn 2.
- **Why:** the plan was recomputed from today's projections, which already include the played game.
- **Guard:** `liveRound()` / `liveCapPlan()` in index.html use his saved lineup and the real scores; decisions go under the turn
  they must be made before (ADR 0002).

## 22 Oct 2026 · the Bottom line and other cards stayed on deadline mode
- **What:** "Trades close Wed 21 Oct 18:00" on Thursday, "No trades" as a task, "Captain Diarra 34.5 projected" for a played game,
  a lineup that was not his, matchups for played games, a "Watch before the deadline" card after the deadline,
  two different keep marks (24 and 26) on two cards, and the turn card counting Bryant ×2 after the plan moved the armband.
- **Why:** every card was built for the deadline only; the keep mark was computed in two places from different projections.
- **Guard:** ADR 0002 lists what each card does during a round; `blLiveItems()`, the turn card's "C moved ×1",
  one keep mark from the deadline snapshot.

## 22 Oct 2026 · the captain walk and the turn table were wrong once later turns were played (found before it showed)
- **What:** (1) `liveCapPlan()` left out players who had already played when it picked the next captain, so a walk from the
  first captain jumped over a played turn (Bryant → Etienne once Thursday was played). (2) The turn table tagged whoever held
  the armband in the saved lineup "C moved ×1" when the first captain was moved, so a Maledon who kept it would count once.
  (3) A played turn's keep mark moved when a later game changed today's projections (19 → 21).
- **Why:** each was written for the day it was looked at; nobody ran the later days of the round.
- **Guard:** tools/test_capstrip.mjs walks every day of a round (keep, move, armband not moved, last turn, round over);
  tools/test_review.mjs has the moved-armband case. Players who have played keep their deadline projection in the strip.

## 22 Oct 2026 · the Bottom line said "All done for Round 7" with Turn 3 still to play
- **What:** the checklist held only the next turn's to-dos, but its progress line named the round. Between turns the plan
  gave a generic "swap in X, Y, Z for anyone who scored below his projection" instead of a real lineup change.
- **Why:** the checklist was built for the deadline (one set of to-dos per round) and only patched for a round in progress.
- **Guard:** ADR 0002 (Bottom line per turn, lineup changes, Apply to My team); `blLiveItems()` / `turnSwaps()`;
  tools/test_capstrip.mjs (lineup changes wait for earlier games, captain first, any position the formation allows).

## 22 Oct 2026 · the round schedule showed PIR next to the points
- **What:** "Bryant 14.3 −36% (PIR 13, proj 22.4)". PIR is not the score; points are PIR +10% on a win (GLOSSARY: Points).
- **Guard:** the schedule shows points and the projection only. Never show raw PIR as a player's score.

## 22 Oct 2026 · a played turn lost its captain after the armband moved on
- **What:** "Plan for the round" walked the captain from the saved one, so once the armband was on Etienne, Turn 2 showed no captain.
- **Guard:** `liveRound()` starts the walk at the round's first captain; history text shows no projection for a played game.

## 22 Oct 2026 · team analysis showed a projection made after the game: LeDay "proj 39.9" after he scored 36.3
- **What:** the Virtus card "This round: attack Virtus with Hapoel forwards" showed LeDay proj 39.9 and Coffey proj 21.7 on
  Thursday. Both had played on Wednesday. Those numbers were never on the site before the game, so it looked like we had
  predicted his score.
- **Why:** the card used today's projection (`p.x`). After a game it is rebuilt with that game in his form, so it moves
  toward the score. The same was true of the market, the player cards and drawer, the coaches page and the replace drawer.
- **Guard:** `projShown()` / `projOf()` / `projCell()` in index.html (CLAUDE.md rule 4: a played turn is history). Once his
  club has played this round, a card about this round shows his points and the projection at the deadline from
  history/round-N.json, never today's projection; a Proj. column shows TBC (see the next entry). Before his game, today's
  projection. Tests: tools/test_projshown.mjs. Any new place that shows a
  projection next to a player this round goes through `projOf(p)` or `projCell(p)`, never `p.x`.

## 22 Oct 2026 · the fix for the line above put the score in the "Proj." column
- **What:** after #57 the Players table's Proj. column showed "14.3 pts" for Bryant: his score, under a header that says
  projection. The list was still sorted by today's inflated projection (#66), so Bryant, Carr (1 pt) and Moore (5 pts) sat at
  the top of "Proj.". The ± cr column and the drawer's "Exp. change" still showed an estimate after the real change was known.
- **Why:** the fix asked "what number is safe to show?" and not "what does this column's name promise?". A score is not a
  projection. The sort key was left on `p.x` because the sort shows no number.
- **Guard:** CLAUDE.md rule 7 (a label is a promise). `projCellHtml()` / `projKey()` in the projShown block: once he has
  played, Proj. is **TBC** (next round's projection comes after the round) and sorts last. `crShown()`: ± cr is the real change
  from his game. `upcoming()` / `nextG()`: Next game is next round's game once this round's is played (QA on #67: "Virtus was
  his last game, it was already played"). Each Last 5 bar has a tooltip (`gameInfo()` / `gameTipHtml()`): round, opponent,
  result, points against the projection when one is on record, credit change. Tests: tools/test_projshown.mjs, which also parses every inline script of
  the page (a name declared twice broke the whole page once and the cut-out tests could not see it).
  Before shipping a change to what a cell shows, read its header and ask: is this number what the header says, on every day
  of the round? Do the same for the sort that header drives.

## 22 Oct 2026 · QA on #65 and #67: layout and checking mistakes on the same screens
- **Crammed line (#65):** "13.5 cr · 36.3 pts +130% +0.9 cr (proj 15.8) · Turn 1" on one line. The % sat away from the
  projection it compares to, and price and value looked alike. **Guard:** group each number with what it describes, and copy
  a layout the site already has for the same data (the report's Top performers: points, then % vs proj, then value under it).
- **Checked only with the data already loaded (#65):** the team panel opened before history/round-N.json arrived and never
  redrew, so on a fresh load it had no deadline projection. My check had opened the report first, which loads it. **Guard:**
  open the page fresh, straight to the screen being changed (`#teams`, `#players`), and open the panel at once. Anything
  that loads later must redraw what is already open.
- **Fixed only the cells I touched (#67):** Proj. and ± cr were fixed, but Next game, the line under the name and the drawer
  still showed the played game as upcoming. **Guard:** when a player's state changes (he has played), read his whole row,
  card and drawer, every column, and ask rule 6 of each one.
- **Colour faded by its container (#67):** the tooltip faded its context line and footer with `opacity`, which also faded the
  green and red inside them. The tooltip's background is the theme's text colour, so the page's own green and red are wrong
  on it. **Guard:** fade grey text by colour (`color-mix`), not opacity, when colour goes inside it; tooltip colours are
  `--tip-good` / `--tip-bad`; check contrast in both themes (4.5:1 or more). A new CSS rule placed earlier in the file loses to
  an older rule of the same weight: check the computed style, not just the screenshot.
- **Dates from the browser (#67):** Chromium wrote "Wed, 28 Oct" and "29 Sept"; Node wrote "Wed 28 Oct", so tests passed
  and the page differed. **Guard:** `dayFmt()` in index.html for every date shown; check dates in the browser, not in Node.

## 23 Oct 2026 · the builder moved the deadline to the last game day: "Trades close Today" and 4 trades on Friday
- **What:** the Friday build of Round 7 wrote `deadline: "2026-10-23"`, only Friday's 3 games in `fixtures` and only Friday
  in `turns`. The site said "Trades close Today" and proposed 4 trades in a round that had started on Wednesday. The daily
  run put the three fields back by hand.
- **Why:** the builder made the round's fixtures from each player's next game. Once a club has played, its next game is
  next round's, so every played game of the round dropped out, and the deadline became the first day still to play.
- **Guard:** `round_schedule()` in tools/elbuild.py keeps the round's games from the previous data.json and the history
  snapshot (history/round-N.json) when the round is the same; the deadline is the round's first game day. A game of today
  that comes without its tip-off time keeps the time it had. Tests: tools/test_elbuild.py `RoundScheduleTest`.

## 26 Oct 2026 · 3 more trades proposed after he had made his 4
- **What:** he saved 4 Round 8 trades on My team (Faye → Nebo, Etienne → Madar, Ndiaye → Ricci, coach Masiulis → Navarro).
  The site still showed "3 / 4 trades used" and proposed Nebo → Hayes, Davidovac → da Silva and Ricci → Frisch on top: 7 trades.
- **Why:** the planner counted trades from My team, so every save started the count again at 0.
- **Guard:** the builder writes `tradeBase` (the squad that played the round before, `trade_base()` in tools/elbuild.py);
  `trades()` in index.html counts from it, so a re-trade of a player bought this round is still one trade and undoing a trade
  frees it. The Trades card lists the trades made and marks rows that change one. Tests: tools/test_optimiser.mjs (the two
  "made this round" tests) and tools/test_elbuild.py `TradeBaseTest`.

## 29 Oct 2026 · Leave out + Must have asked for 5 trades when 4 fit
- **What:** he left out Bryant, Maledon, Ojeleye and Hayes and pinned Vezenkov and Valančiūnas, 4 trades within budget
  (13.8 cr left for two guards). The planner proposed 5 (da Silva → Frisch too) and warned "Valančiūnas only fits if other
  moves free up credits. Your picks need 5 trades".
- **Why:** `searchPlan()` replaced each left-out player first with its own best affordable pick, spending the budget, and
  only then looked for a slot for each pin, so a pin pushed out a player he had not left out.
- **Guard:** pins go first, into the slot of a left-out player of the same position; the left-out players still to
  replace then get the best player the budget allows while keeping enough for the cheapest player for each slot after
  them. Test: tools/test_optimiser.mjs "left-out players make room for the pinned ones first".

## 4 Nov 2026 · names in the Round 9 review did not open their drawer
- **What:** on the Round report, clicking a player in "Round 9 review" (the proposal's trades and the best team's trades)
  did nothing. The names looked like links. The same was true of the names in "Round N, turn by turn".
- **Why:** these cards need the history files. They are drawn empty first, then redrawn on their own with `outerHTML`
  when the files arrive (`redrawScore()` / `redrawReview()` / `redrawRound()`). Player and club links get their click
  handler in `bind()`, which runs only after a full `render()`, so the redrawn buttons had none.
- **Guard:** `bindLinks(root)` in index.html binds `[data-open]` and `[data-team]`; `bind()` calls it for the page and each
  redraw function calls it for its card. tools/test_redrawlinks.mjs fails on an `outerHTML` redraw without `bindLinks()`.
  When checking a card, click its links on a fresh load, after everything has loaded.

## 16 Nov 2026 · a coach picked on the Coaches page became a 5th trade
- **What:** with 4 Round 12 trades made on My team (Nunn → Robinson, Davidovac → Tubelis, Diarra → Valančiūnas,
  Bryant → Brizuela), he picked coach Xavi Pascual on the Coaches page. The planner proposed Penarroya → Pascual on top:
  "5 of 4 trades this round", and Apply would have put it on My team. The coach counts as a trade (docs/rules.md).
- **Why:** `searchPlan()` let picks raise the limit (`lim = max(maxT, forced)`) and only warned above the card. Picks were
  only ever checked against trades the plan itself proposed, not against the trades already made.
- **Guard:** after the picks, `searchPlan()` undoes made trades (buys back a player sold this round, never a pinned one)
  until the plan fits the limit; with nothing left to undo, the picked coach waits and a warning says why. Tests:
  tools/test_optimiser.mjs, the two "picked coach" tests.

## 17 Nov 2026 · Kamenjaš never proposed: a new signing projects 0
- **What:** Baskonia's new centre Kamenjas (4.8 cr) had 22 PIR in 24 min in the ACB, and Faried and Santos were both Out.
  The planner never proposed him; he asked why.
- **Why:** `project()` builds a projection from EuroLeague games and FantaSheet's xPTS only. A player with neither projects
  0, whatever his domestic games say. The Report's "Domestic standouts" list was the only place he showed.
- **Guard:** the setting "Count new signings' domestic games" (off by default, his choice): such a player projects
  `DOM_K` (70%) of his PIR over his last 2 domestic games of 10+ minutes, and the projection says "dom." with a tooltip
  wherever it shows. History snapshots are always projected without it, so past rounds score the same. Tests:
  tools/test_project.mjs.

## General lessons
- Before publishing, open the site with today's data and read what it tells him, card by card. Is each line possible today?
- Ask "what day is it, and which games are already played?" before giving any advice.
- Be suspicious of numbers that look too neat (a last game equal to the season average, the same numbers as the game before).
- Say "I did not check" instead of giving an unchecked number as a fact.
- For every change during a round, run the later days too (tools/test_capstrip.mjs, or fake scores on the page): the turn after next, the last turn, after the round.
- A label that counts or totals ("All done", "Round over") must be true for the whole thing it names.
- A column or field shows what its header says, and its sort uses the same number (CLAUDE.md rule 7).
- Before saying "checked": open the screen fresh, at the width and theme he uses, with today's data, on a player who has
  played and one who has not. Hover what has a tooltip.
- Group numbers with what they describe; reuse the layout the site already has for the same data.
- Tooltips use the site's design (`tipPick()` inside a `.has-tip` parent), never a browser `title` tooltip or an SVG
  `<title>`; tools/test_tooltips.mjs fails on either. The tooltip is `position:fixed` and `placeTip()` puts it under its
  parent, so a container with `overflow:hidden` or a scroll box (the trade table, a chart) no longer cuts it off (#68).
  A rule in that container that styles every `b` or `small` (`.tx-p.o b`) still reaches the tooltip: check its colours.

## 22 Oct 2026 · a game rule nobody checked: "lineup changes between turns are same position only"
- **What:** CLAUDE.md rule 1, GLOSSARY ("Lineup change"), ADR 0002, this file and `turnSwaps()` in index.html (with its tests)
  said a swap between turns must be same position, so the formation stays. It reached the daily routine prompt. The official
  rules say the opposite: any court ↔ bench swap and any of the five formations, as long as the player coming in has not played.
  The same day the routine wrote "no 2026-27 source found" for the free-trade windows, which the rules book lists, so
  Round 7 (deadline 21 Oct) was a free-trade window and nothing told him.
- **Why:** the rule was written from memory and copied from file to file. Nobody opened the official rules book.
- **Guard:** docs/rules.md is the one place for game rules, with quotes and links to the rules book. CLAUDE.md Part A: never
  write a game rule from memory. `turnSwaps()` now takes any swap that leaves a formation after each turn (#70);
  tools/test_capstrip.mjs has a cross-position swap, a swap that would leave no centre, and a five checked turn by turn.

## 22 Oct 2026 · xPTS ×3.7 for every player who had played: Blakeney's projection rose to 22.4 after he scored −3.6 (#66)
- **What:** once a player had played this round, the builder read his FantaSheet Rise % as his xPTS (Bryant 53 instead of
  21.1). His projection jumped (Bryant 22.4 → 36.7, Carr 13.9 → 27.6), and with it the tags, the optimiser and the
  next-round look-ahead.
- **Why:** after his game FantaSheet marks the price change "est." in a cell of its own, and the `parse_team()` regex counted
  cells by position. The same kind of shifted-cell bug as the "*" in the game log above. No error, no warning.
- **Guard:** the regex allows the "est." cell; tools/test_elbuild.py `ParseTeamTest` holds a real row of a player who has
  played and one who has not. `xpts_jumps()`: the builder prints a WARNING when any xPTS moved more than ×2 from the deadline
  snapshot (history/round-N.json). FantaSheet's Rise % is for his next game, so the "Rise N%" tag is not shown for a player who
  has played this round.

## 22 Oct 2026 · facts joined by " · " all over the site (#61)
- **What went wrong:** about 130 lines joined facts with a middle dot: "Hapoel · 13.5 cr · vs VIR · 29.6 min". The lines grew
  long, were hard to scan, and put unrelated facts side by side with equal weight. **Guard:** never join facts with " · ".
  Use layout: a line of its own, a column, a small label before the value, or facts side by side with space between them
  (`facts()` in index.html: most important first, `[label, value]` for a labelled fact). `tools/test_nodots.mjs` fails on
  any dot in rendered text that is not on its list of dots still to remove, and the list only shrinks. Tag names, tooltips
  and the daily report text follow the same rule.

## 22 Oct 2026 · "Captain option" on a player who had played: LeDay in Round 7 after Hapoel–Virtus
- **What:** the Players tags still called LeDay a "Captain option" on Thursday, with the tooltip "a strong captain pick for
  that turn". He had played on Wednesday, and a player who has played never becomes captain. "Must have" and "Consider for
  next round" could also show for him, from today's projection, which already includes his game.
- **Why:** `capOpt` took the two best `p.x` of each day without asking whether that day was played; the Rise tag was fixed
  for played players (#66) but the tags beside it were not.
- **Guard:** `capOptions()` in index.html leaves out players who have played; `tagsFor()` shows none of Captain option,
  Must have, Consider for next round or Rise for him. tools/test_tags.mjs has a played and an unplayed player.

## 22 Oct 2026 · "not merged" said without checking, twice (#86, #87)
- **What:** I told him PR #87 was not merged and asked him to merge it before the next ticket. It had been merged 18
  minutes before. Earlier the same day I said the orange tags were "on main" and called a branch preview "the live site",
  without checking either. He went looking for changes that were not where I said they were.
- **Why:** I spoke from what I remembered of the session, not from the repository. He merges PRs while I work.
- **Guard:** CLAUDE.md Part A: never say merged / not merged / live / deployed before checking right then
  (`git fetch origin main` and `git log origin/main..<branch>`, or the PR's state on GitHub). A
  `…-git-<branch>-….vercel.app` address is the branch preview, not main.

## 28 Oct 2026 · "Your players' matchups" listed players who were not his (#106)
- **What:** during Round 8 the Bottom line listed Ndiaye and Vezenkov at Beşiktaş under "Your players' matchups". Ndiaye
  had been sold and Vezenkov was never bought.
- **Why:** the card read the planner's proposal (`result.S`). Before the deadline that is the team he is about to make;
  once trades close it is a squad he can no longer get.
- **Guard:** `blMatchSquad()` in index.html: his saved team during a round, the proposal before the deadline, and the
  heading says "proposed squad" when the two differ; tools/test_bottomline.mjs covers both.

## 28 Oct 2026 · "Round 7, turn by turn" showed Ndiaye as the Turn 3 captain; Etienne was (#109)
- **What:** once Round 7 was over, the card counted a squad he never played: Madar instead of Etienne, Ndiaye on the
  bench. Its captain walk then gave Turn 3 to Ndiaye, where the site had told him Etienne during the round.
- **Why:** the history snapshot is taken on the first run of deadline day (13:18 UTC). He saved his trades from the site at
  17:08, so the snapshot kept his team from before them. During the round the card used his saved team; once he saved
  next round's team, it fell back to the stale snapshot. Round 8's snapshot had the same problem.
- **Guard:** `fill_played()` in tools/elbuild.py records `played` (his last save between the deadline and the round's last
  game day) in history/round-N.json; `turnReview()` counts it once the round is over. Rounds 7 and 8 were filled from the
  squad.json saves in git. Tests: tools/test_elbuild.py, tools/test_review.mjs. Player ids are the same in every data file;
  that was checked, not assumed.

## 29 Oct 2026 · the Look-ahead row never scored a past round (#123)
- **What:** with Rounds 7 and 8 finished, "How the projections did" showed Look-ahead "– / needs two rounds in a row".
- **Why:** `snapshot()` kept only the EuroLeague games in `teamNext` and dropped their `el`; `nextRound()` in index.html
  took only games with `el` set, so every history snapshot had no next-round opponent. Tests built their own `teamNext`
  with `el` and never one shaped like a real snapshot.
- **Guard:** `nextRound()` counts a game unless it says `el: false`; snapshots now keep `el`. Tests: tools/test_scorecard.mjs
  (a look-ahead from `teamNext` without `el` or `oc`), tools/test_elbuild.py `SnapshotTest`. A reader of history files
  works on the files as they are on disk: they are never rewritten.

## 30 Oct 2026 · "Plan for the round" walked from Feliz and listed players he did not have
- **What:** on Friday of Round 9 the card said "Feliz scored 6.6, below 26: move the armband to Vezenkov". Madar was his
  captain. Turn 1 listed Maledon and Turn 2 Strazel, Hayes and Martin, none of them in his squad.
- **Why:** `turnReview()` gave `cap.first` as the plan's first captain (the best walk from the snapshot's projections), not the
  captain he played, and `liveRound()` started the walk there. `planView()` built the turn lists from the proposal (`R.S`),
  and the coach line from the proposal's coach. `played.cap` could not stand in: the builder replaces `played` with each later
  save of the round, so its cap is where the armband has moved to (Etienne in Round 7, Vezenkov in Round 9).
- **Guard:** the builder records `played.firstCap`, the captain of his deadline-day save, and keeps it when later saves come
  (`fill_played()`; Rounds 7 to 9 filled from the squad.json saves in git and the Round 7 entry above). `turnReview()`
  starts the walk at `played.firstCap`, else the snapshot's captain, else the squad's, whichever is in his team, with that
  captain's own keep mark. During the round `planView()` lists his team; a played turn shows the roles from `played`.
  Tests: tools/test_liveplan.mjs (the real Round 9 files), tools/test_elbuild.py.

## 3 Nov 2026 · the new Coaches page showed every club name as plain text (QA on #139)
- **What:** the redesigned Coaches page (#63) wrote the coach's club, this round's opponent and each heat-map cell's opponent
  as text. Everywhere else on the site a club name opens the club drawer. He had asked for it before, on other pages.
- **Why:** I built the page from the prototype, which had no drawers, and did not look at how the site already shows a club
  name (`tname()`). The convention was nowhere in writing, so nothing reminded me.
- **Guard:** CLAUDE.md rule 10 (a name is a link: `tname(t)` / `badge(t)` for a club, `plink(p)` for a player).
  tools/test_coachfive.mjs fails on a plain club name in `coaches()`. When a prototype turns into site code, list every
  name, number and control it shows and find the site's existing helper for each before writing new markup.

## 2 Nov 2026 · the Player market showed no players once Round 10's data came
- **What:** the market said "No players match these filters" and no day button was on. His saved day filter was
  Fri 30 Oct, a Round 9 game day; Round 10 is 4 to 6 Nov, so no player matched and there was no button to undo it.
- **Why:** the day filter is saved (localStorage and state.json) and nothing checked it against the new round's days.
- **Guard:** `market()` resets a saved day that is not one of `dayKeys` to Any day; tools/test_market.mjs. Any saved
  filter whose values come from the round's data must fall back when the round changes.

## 3 Nov 2026 · no domestic games in any report: Sofascore blocks the cloud server
- **What:** domGames in data.json was empty on every run (at least the last 40 commits). The Monday report had no
  domestic results and did not say so; he noticed it himself.
- **Why:** the builder read domestic box scores from the Sofascore API, which answers the cloud server with
  403 Forbidden. `sget()` turned the error into an empty answer, so the builder printed "domestic games 0" and moved on.
- **Guard:** domestic games now come from FantaSheet's own domestic game log on each player page (`?phase=domestic`,
  `parse_dom` / `fs_domestic` in tools/elbuild.py, tests in tools/test_elbuild.py). The builder prints a WARNING when it
  finds no domestic games, and the report must then say domestic data is missing. A source that returns nothing is a
  failure to report, not an empty week. FantaSheet shows minutes, points and PIR (published, or "~" approximate) but
  not rebounds or assists, so the site no longer shows those columns for domestic games.

## 7 Nov 2026 · "Vezenkov was captain" on a finished round where Feliz was
- **What:** "Round 10, turn by turn" said "Vezenkov was captain · Armband bonus +28.0". His saved lineup had Feliz as
  captain (28 → 56) and the table under it marked Feliz "C ×2". The totals were right; only the strip was wrong.
- **Why:** for a finished round the strip walked the deadline captain plan (`capStrip`) from the snapshot's captain, taken
  before his deadline-day save, and printed the plan's last captain as "was captain". A simulated path under a label
  that promises what happened.
- **Guard:** `realCapStrip()` in index.html: once every turn is played and his saved lineup is on record, the strip shows
  the captain the table counts ×2 and his score as the bonus. Without a saved captain it labels the walk "The plan's
  captain" and "The plan's armband bonus". After the round, `turnReview()` keeps his saved captain ×2 even when the plan
  said move it. Tests in tools/test_capstrip.mjs and tools/test_review.mjs.

## 12 Nov 2026 · Feliz kept the armband over Vezenkov and Bryant on the same night
- **What:** Round 11, Turn 2 not played yet. His saved captain was Feliz (proj 15), with Vezenkov (24) as 6th man and
  Bryant (23) in the five, all playing Thursday. The plan for the round said "Nothing to change" for Turn 2 and only "if
  Feliz scored 20+, keep the armband".
- **Why:** once the round started, `liveCapPlan()` took his saved captain as fixed and only asked "keep or move after his
  game". A captain who has not played is still a choice, and nothing compared him with the others still to play. With
  Feliz fixed, `turnSwaps()` saw no gain in moving the 6th man into the five (both count 100%).
- **Guard:** `liveCapPlan()` re-picks before the first turn not yet played: when the best walk from that turn starts with
  someone else and is worth `CAP_SWITCH` (1 point) more, it says to move the armband now (call kind "switch"), and the
  Bottom line and the plan show it. A 6th man who becomes captain swaps with the lowest starter who has not played. Played
  turns are never re-picked. Tests in tools/test_capstrip.mjs.

## 19 Nov 2026 · the day-one lineup locked Valančiūnas on the court (#152)
- **What:** Round 13's proposed lineup was 2-2-1 with Valančiūnas the only centre on the court and Kamenjaš, the other
  centre, as 6th man. Both play Thursday. Once Thursday is played no legal swap takes Valančiūnas off: every formation needs
  a centre and Kamenjaš has played. A −10 would have counted 100%. He saw it himself and set a 2-1-2.
- **Why:** `dayOneLineup()` ranked formations by how many first-turn players fill the six 100% places, then by their
  projection sum. Two lineups tied on the first and the sum picked the one that left no way out.
- **Guard:** `dayOneLineup()` counts locked starters (no later player can take his place in one of the five formations)
  and prefers fewer, before the projection sum. tools/test_dayone.mjs has the Round 13 squad. When a lineup is proposed
  for a round with turns, ask of every early starter: after his game, who can replace him?

## 20 Dec 2026 · a team proposed for 118.7 credits when he had 113.5
- **What:** Round 19, a free-trade window. The site showed a team value of 118.7 and the proposal spent 118.3. He set it
  in the official app and it did not fit: the app showed 113.5 credits. Two more teams were given on the same wrong number.
- **Why:** the site never reads the game's own number. Its value is last round's squad at today's prices plus the bank
  saved with it (data.json `tradeBase`), and that bank (5.2) came from his saves on the site, where it is typed or added up
  from swaps. One wrong bank stays wrong every round after, and "Bank should be…" only guards against trades changing it.
- **Guard:** My team has "Credits in the app": the total the app shows (the number after the slash). For its round it is
  the team's value (`appCredits()` first in `marketValue()`), the bank becomes what is left of it, and it is saved in
  squad.json (`credits: {total, round}`). Until it is typed for the round, the field says "Not checked" and what the site
  counts instead. Before giving a team for a free-trade window, ask what the app shows when that line says "Not checked".

## 20 Dec 2026 · options given on yesterday's data and a three-day-old injury list
- **What:** four lists of Round 19 options were given from data.json built on 19 Dec, whose injury list was from
  17 Dec. That list had Mičić Doubtful and did not have Yabusele (out), Nwora, Hayes-Davis or Kamar Baldwin
  (all missed Round 18). The lists also left out the coach. He asked whether the data was from November.
- **Why:** the builder was only run by the daily report. Advice in a conversation used whatever data.json was in the
  repository, and nothing said how old it was.
- **Guard:** CLAUDE.md rule 11: before any advice, `updated` in data.json is today, or the builder and the injury list
  are run first; every piece of advice names the date of its data and of its injury list. Rule 12: the app's credits
  first, and the coach in every list of options.

## 20 Dec 2026 · Milano's coach was Poeta on the site and Banchi in the app
- **What:** the Coaches page and every proposal named Giuseppe Poeta for Milano. The app has Luca Banchi, who had
  coached Milano's EuroLeague games for weeks. Žalgiris had the same fault (Masiulis for Šernius).
- **Why:** coach names came only from FantaSheet's price table, which keeps the old name after a club changes coach.
- **Guard:** `official_coaches()` in tools/elbuild.py: the name is the coach in the club's official box scores, when
  its last two EuroLeague games agree (one game can be an assistant standing in). Price and points stay FantaSheet's:
  they belong to the club. A coach who has left and whose successor has not coached two games yet (Hapoel, Itoudis)
  keeps the old name until then: say so in the report.

## 20 Dec 2026 · Half a team on My team and no proposal at all
- **What:** in a free-trade window he cleared four spots on My team to rebuild. The proposal disappeared and the page
  said "Finish your team", so the planner gave nothing for exactly the spots he wanted filled.
- **Why:** the optimiser only ran for a full team (`teamValid()`); an empty spot was treated as an error, not as a trade
  to make.
- **Guard:** `withFill()` in index.html: with empty spots (and no position over its limit) the proposal keeps every
  player he set, fills each position to 4 G, 4 F, 2 C and picks a coach, and says how many spots it filled. Apply trades
  puts them in. Tests in tools/test_optimiser.mjs.
