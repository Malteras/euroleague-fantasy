// Backtest of the planner over every finished round on record (history/round-N.json with actual points).
// For each round: what he scored with the team he played, what the deadline proposal would have scored (Proposal 1 and 2,
// at "all-in on points" and at the site's default), the best team in hindsight, and the credit change of each squad.
// Then: how much of the proposal he took, and how he did when he followed it and when he did not.
// Everything is counted with the real points (roundReview, the same code the site runs). Nothing here is a projection.
// Run: node tools/backtest.mjs [firstRound] [lastRound]
import { readFileSync, existsSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { roundReview, matchupLine, lineupOn } from "./roundreview.mjs";

const root = new URL("..", import.meta.url).pathname;
const [from = 7, to = 99] = process.argv.slice(2).map(Number);
const load = r => { const f = `${root}history/round-${r}.json`; return existsSync(f) ? JSON.parse(readFileSync(f, "utf8")) : null; };

// his saves of squad.json, from git: [{updated, squad}] oldest first. Used for rounds the builder kept no "played" team for.
function saves() {
  let log = "";
  try { log = execFileSync("git", ["log", "--format=%H", "--", "squad.json"], { cwd: root, encoding: "utf8" }); } catch { return []; }
  const out = [];
  for (const h of log.split("\n").filter(Boolean)) {
    try { const s = JSON.parse(execFileSync("git", ["show", `${h}:squad.json`], { cwd: root, encoding: "utf8" })); if (s.updated && s.players) out.push(s); } catch {}
  }
  return out.sort((a, b) => a.updated.localeCompare(b.updated));
}
const SAVES = saves();
// league.json (tools/log_league.py): his rank after each round, when he has recorded it
const LEAGUE = (() => { try { return JSON.parse(readFileSync(`${root}history/league.json`, "utf8")).rounds || {}; } catch { return {}; } })();

const VARIANTS = [["q", 0, "P1 points"], ["m", 0, "P2 points"], ["q", 20, "P1 default"], ["m", 20, "P2 default"]];
const sum = a => a.reduce((x, y) => x + y, 0), mean = a => a.length ? sum(a) / a.length : NaN;
// the mean of paired differences with its standard error: with a dozen rounds, a gap inside ±2 errors is not a result
const se = a => a.length > 1 ? Math.sqrt(sum(a.map(v => (v - mean(a)) ** 2)) / (a.length - 1) / a.length) : NaN;
const f1 = v => Number.isFinite(v) ? v.toFixed(1) : "–", sg = v => Number.isFinite(v) ? (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(1) : "–";

const rows = [];
let prevSquad = null;
for (let r = from; r <= to; r++) {
  const snap = load(r);
  if (!snap || !snap.actual || !snap.actual.players || !snap.actual.coaches) continue;
  const last = snap.fixtures.reduce((m, f) => f[0] > m ? f[0] : m, "");
  // the squad he played with: the builder's "played" team, else his last git save made by the round's last game day, else the snapshot
  const saved = snap.played ? null : [...SAVES].reverse().find(s => s.updated <= last && s.updated >= (snap.taken || "")) || null;
  const src = snap.played ? "played" : saved ? "saved" : "snapshot";
  const sq = src === "played" ? snap.played : src === "saved" ? saved : snap.squad;
  const mine = (sq.players || []).slice(0, 10), A = snap.actual.players;
  const cr = ids => sum(ids.map(i => (A[i] && A[i].cr) || 0));
  const row = { r, src, mine, coach: sq.coach, cr: cr(mine), runs: {} };
  // his squad with the lineup and captain the site would have advised from the deadline projections
  try { row.adv = lineupOn(snap, mine, sq.coach, "q"); } catch (e) { row.adv = null; }
  for (const [mode, lam, name] of VARIANTS) {
    const V = roundReview(snap, saved, { mode, lam });
    if (!V) continue;
    row.you = V.you.pts; row.best = V.best.pts; row.bestN = V.best.trades.length;
    const S = V.plan.S;
    row.runs[name] = { pts: V.plan.pts, n: V.plan.trades.length, cr: cr(S), S, coachChange: V.plan.coach !== sq.coach };
  }
  // the proposal's incoming players, and the trades he made himself since the last round's squad
  const base = new Set((snap.squad && snap.squad.players) || []);
  row.ins = mine.filter(i => !(prevSquad || base).has(i));
  rows.push(row); prevSquad = new Set(mine);
}
if (!rows.length) { console.error("no finished rounds with actual points"); process.exit(1); }

console.log("Round  squad     you   best(hindsight)   " + VARIANTS.map(v => v[2].padEnd(11)).join(" ") + "  | credit change: you, P2 points");
for (const x of rows)
  console.log(`R${String(x.r).padEnd(4)} ${x.src.padEnd(8)} ${f1(x.you).padStart(6)}  ${f1(x.best).padStart(6)} ${("(" + x.bestN + " tr)").padEnd(9)}  ` +
    VARIANTS.map(v => f1(x.runs[v[2]]?.pts).padStart(6).padEnd(11)).join(" ") + `  | ${sg(x.cr).padStart(5)}  ${sg(x.runs["P2 points"]?.cr).padStart(5)}`);
console.log("");
const lg = rows.filter(x => LEAGUE[x.r]);
if (lg.length) {
  console.log("League (history/league.json):");
  for (const x of lg) { const e = LEAGUE[x.r]; console.log(`  R${String(x.r).padEnd(3)} rank ${e.rank}/${e.of}${e.points != null ? `, ${e.points} points` : ""}${e.leader != null ? `, leader ${e.leader}` : ""}${e.average != null ? `, average ${e.average}` : ""}`); }
  console.log("");
} else console.log("League: no ranks recorded yet (python3 -I tools/log_league.py ROUND --rank R --of 10 --points P).\n");
const logged = rows.filter(x => existsSync(`${root}history/advice-${x.r}.json`)).length;
console.log(`Advice logged at the deadline (history/advice-N.json): ${logged} of ${rows.length} rounds. Proposals above are run again today; logged ones are what the planner said then.\n`);
// the same squad, lineup and captain from the site's advice
const L = rows.filter(x => x.adv);
if (L.length) {
  const d = L.map(x => x.adv.pts - x.you);
  console.log("Your squad, with the lineup and captain the site would have advised at the deadline (counted with the real points):");
  for (const x of L) console.log(`  R${String(x.r).padEnd(3)} you ${f1(x.you).padStart(6)}  advice ${f1(x.adv.pts).padStart(6)}  ${sg(x.adv.pts - x.you)}`);
  console.log(`  Advice beats you in ${d.filter(v => v > 0).length} of ${d.length} rounds; a round ${sg(mean(d))} ± ${f1(se(d))} (1 standard error), ${sg(sum(d))} over ${d.length} rounds.`);
  console.log("  Note: your own score includes the captain and lineup moves you made between turns; the advice is the deadline plan.\n");
}
console.log(`Rounds: ${rows.length}.  Total points: you ${f1(sum(rows.map(x => x.you)))}, hindsight best ${f1(sum(rows.map(x => x.best)))}`);
for (const [, , name] of VARIANTS) {
  const d = rows.filter(x => x.runs[name]).map(x => x.runs[name].pts - x.you);
  console.log(`  ${name.padEnd(11)} total ${f1(sum(rows.map(x => x.runs[name]?.pts || 0)))}  vs you ${sg(sum(d))} (${sg(mean(d))} a round), better in ${d.filter(v => v > 0).length} of ${d.length}; a round ${sg(mean(d))} ± ${f1(se(d))} (1 standard error)`);
}
const gap = rows.map(x => x.best - x.you);
console.log(`  Hindsight best is ${f1(mean(gap))} a round above you: an upper bound nobody can reach, since it picks the ten best scorers after the round.`);
console.log(`Credit change a round (his squad's players, from the games): you ${sg(mean(rows.map(x => x.cr)))}, P2 points proposal ${sg(mean(rows.map(x => x.runs["P2 points"]?.cr ?? 0)))}, P1 points ${sg(mean(rows.map(x => x.runs["P1 points"]?.cr ?? 0)))}`);

const snaps = rows.map(x => load(x.r));
console.log("\n" + (matchupLine(snaps) || "Matchup vs result: no fit yet."));

// followed or not: the share of the proposal's incoming players he also brought in
console.log("\nDid he follow it? (Proposal 2, points; his trades = players new to his squad since the round before)");
const fol = [], not = [];
for (const x of rows) {
  const run = x.runs["P2 points"]; if (!run) continue;
  const snapSquad = new Set((load(x.r).squad || {}).players || []);
  const pIns = run.S.filter(i => !snapSquad.has(i)), taken = pIns.filter(i => x.mine.includes(i));
  const own = x.ins.filter(i => !pIns.includes(i));
  const share = pIns.length ? taken.length / pIns.length : null;
  (share !== null && share >= .5 ? fol : not).push(x.you - run.pts);
  console.log(`R${String(x.r).padEnd(3)} proposal brought in ${pIns.length}, he took ${taken.length}; his own other new players ${own.length}; he ${sg(x.you - run.pts)} vs proposal`);
}
console.log(`He took at least half of it in ${fol.length} rounds: he averaged ${sg(mean(fol))} ± ${f1(se(fol))} against the proposal. Otherwise (${not.length} rounds): ${sg(mean(not))} ± ${f1(se(not))}.`);
console.log("Note: the proposal is run again today on the deadline snapshot with the site's current code and default settings; it is what the planner gives for that data, not necessarily the screen he saw that day.");
