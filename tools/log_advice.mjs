// The advice log: what the site would have said at a round's deadline, written once, never overwritten.
// history/round-N.json holds the inputs (players, projections' data, fixtures, his squad at the snapshot) but not the advice
// itself, and the code changes between rounds, so a later run does not give what he saw. This writes history/advice-N.json:
//   - the planner's proposals from his squad (Proposal 1 and 2, all-in on points and the site's default), with each
//     player's projection, and the projected round points;
//   - his squad's lineup, captain walk and projection as the site shows them;
//   - the commit of the code that made them.
// With the saves of squad.json in git it answers, after the round, "did he follow it, and who was right"
// (tools/backtest.mjs reads these). The site's settings (pins, avoids, Leave out injured...) are his own and not on file here,
// so this is the planner's advice at its settings, not necessarily the screen he looked at.
// Run: node tools/log_advice.mjs [history_dir]    (every snapshot without an advice file and without actual points)
import { readFileSync, writeFileSync, readdirSync, existsSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { proposalOn, lineupPlan } from "./roundreview.mjs";

export const VARIANTS = [["q", 0], ["m", 0], ["q", 20], ["m", 20]];

// snap: history/round-N.json. Pure apart from the optimiser's own caches.
export function adviceFor(snap, code = null) {
  const sq = snap.squad || {};
  return {
    round: snap.round, deadline: snap.deadline, snapshotTaken: snap.taken || null, code,
    squad: { players: sq.players || [], coach: sq.coach || null, cap: sq.cap ?? null, bank: sq.bank ?? null },
    proposals: VARIANTS.map(([mode, lam]) => proposalOn(snap, lam, mode)),
    lineup: sq.players && sq.players.length === 10 ? lineupPlan(snap, sq.players, sq.coach, "q") : null,
  };
}

export function logAll(dir, code = null) {
  const written = [];
  for (const f of readdirSync(dir).filter(f => /^round-\d+\.json$/.test(f))) {
    const n = f.match(/\d+/)[0], out = join(dir, `advice-${n}.json`);
    if (existsSync(out)) continue;
    const snap = JSON.parse(readFileSync(join(dir, f), "utf8"));
    if (snap.actual && snap.actual.players) continue;            // a finished round: its advice can no longer be logged honestly
    writeFileSync(out, JSON.stringify(adviceFor(snap, code), null, 1) + "\n");
    written.push(out);
  }
  return written;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const dir = process.argv[2] || fileURLToPath(new URL("../history", import.meta.url));
  let code = null;
  try { code = execFileSync("git", ["rev-parse", "--short", "HEAD"], { encoding: "utf8" }).trim(); } catch {}
  const w = logAll(dir, code);
  console.log(w.length ? "advice written: " + w.join(", ") : "advice log: nothing to write");
}
