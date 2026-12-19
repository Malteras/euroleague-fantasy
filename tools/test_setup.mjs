// Tests for this game's setup in index.html (docs/adr/0007): setupAdj() inside project(), and setupOf(), the setups the
// tags name. Run: node --test tools/test_setup.mjs
// The page is one file, so the test cuts the functions out between their marker comments.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const cut = (a, b) => html.slice(html.indexOf(a), html.indexOf(b));
const line = s => html.slice(html.indexOf(s), html.indexOf("\n", html.indexOf(s)));
const src = [line("const TEAMS="), "const r1=v=>Math.round(v*10)/10;",
  cut("// teamModel:begin", "// teamModel:end"), cut("// project:begin", "// project:end")].join("\n");
const { project, setupAdj, setupOf } = new Function(src + "\nreturn {project,setupAdj,setupOf};")();
const near = (a, b, tol = 0.051) => assert.ok(Math.abs(a - b) < tol, `${a} vs ${b}`);

// PAO at home to KBA. No results in the logs, so every club's rating is 0: the expected margin is home court, +3 for PAO
// and −3 for KBA, and the win adjustment is 0. Prices are high, so nothing is cut above the price.
const log = (...f) => f.map((fpt, i) => ({ d: `2026-10-0${i + 1}`, fpt, min: 25, opp: "X", ha: "H", res: "" }));
const D = (players, defence = { KBA: { vs_g: 20, vs_f: 0, vs_c: 0 }, PAO: { vs_g: 0, vs_f: -20, vs_c: 0 } }) => ({
  round: 7, fixtures: [["2026-10-21", "PAO", "KBA"]], defence, teamNext: {}, coaches: [], players });
const P = (o) => ({ id: 1, name: "A", team: "PAO", pos: "G", price: 30, xpts: 20, fpt: 20, log: log(20, 20, 20), ...o });
const one = (o, def) => project(D([P(o)], def)).players[0];

test("setupAdj: 0.3% a matchup point, 0.7% a point of expected margin, 0.15 off a point of hot run", () => {
  near(setupAdj(20, 20, 0, 0), 1.2, 1e-9);
  near(setupAdj(20, 0, 10, 0), 1.4, 1e-9);
  near(setupAdj(20, 0, 0, 4), -0.6, 1e-9);
  near(setupAdj(20, -20, -10, -4), -1.2 - 1.4 + 0.6, 1e-9);
  assert.equal(setupAdj(0, 20, 10, 0), 0);
});

test("the projection holds the setup: matchup and expected margin, as a share of his projection", () => {
  // base 20; +20% matchup × 0.3 = +1.2; margin +3 × 0.7% = +0.42; no run
  const p = one({});
  near(p.x, 21.6);
  near(p.x0, 20);
  assert.equal(p.mu, 20);
  assert.equal(p.mg, 3);
  // away, against a defence that allows forwards 20% less: −1.2 − 0.42
  const q = one({ team: "KBA", pos: "F" });
  near(q.x, 18.4);
  assert.equal(q.mg, -3);
});

test("a hot run cools and a cold one comes back, under 12 cr only", () => {
  const flat = { KBA: { vs_g: 0, vs_f: 0, vs_c: 0 }, PAO: { vs_g: 0, vs_f: 0, vs_c: 0 } };
  // price 11, last three 16 against a season of 10: own = .6×16 + .4×10 = 13.6, no xPTS; run +6 → −0.9; margin +3 → +0.29;
  // 12.99 is then cut above 0.8 × 11 = 8.8: 12.99 − .35 × 4.19 = 11.5
  const hot = one({ price: 11, xpts: 0, fpt: 10, log: log(16, 16, 16) }, flat);
  assert.equal(hot.run, 6);
  near(hot.raw, 13.0);
  near(hot.x, 11.5);
  // the same player at 12 cr keeps his run: 13.6 + 0.29 = 13.9
  near(one({ price: 12, xpts: 0, fpt: 10, log: log(16, 16, 16) }, flat).raw, 13.9);
  // cold: last three 6 against a season of 12: own 8.4; run −6 → +0.9; margin +0.18
  const cold = one({ price: 11, xpts: 0, fpt: 12, log: log(6, 6, 6) }, flat);
  near(cold.raw, 9.5);
});

test("an Out player has no setup, and no game means no setup", () => {
  assert.equal(one({ status: "Out" }).x, 0);
  const p = project({ ...D([P({ team: "MAD" })]) }).players[0];
  near(p.x, 20);
  assert.equal(p.mg, null);
});

// setupOf reads a projected player
const mins = (...m) => m.map((min, i) => ({ d: `2026-10-0${i + 1}`, min, fpt: 8 }));
const S = (o) => ({ price: 9, out: false, opp: { opp: "KBA", ha: "H" }, mu: 12, mg: 2, run: 0, log: mins(24, 22, 23), ...o });

test("good setup: 7 to 12 cr, 22+ minutes in his last three, at home, his position allowed 10%+ more", () => {
  assert.equal(setupOf(S({})).good, true);
  assert.equal(setupOf(S({})).m3, 23);
  assert.equal(setupOf(S({ price: 12 })).good, false);
  assert.equal(setupOf(S({ price: 6.9 })).good, false);
  assert.equal(setupOf(S({ opp: { opp: "KBA", ha: "A" } })).good, false);
  assert.equal(setupOf(S({ mu: 9 })).good, false);
  assert.equal(setupOf(S({ log: mins(24, 20, 21) })).good, false);
  // fewer than three games on record: his minutes are not known
  assert.equal(setupOf(S({ log: mins(30, 30) })).good, false);
});

test("poor setup: 7 to 12 cr, under 20 minutes, away, his position allowed 10%+ less", () => {
  const poor = S({ opp: { opp: "KBA", ha: "A" }, mu: -10, log: mins(19, 18, 20) });
  assert.equal(setupOf(poor).poor, true);
  assert.equal(setupOf({ ...poor, mu: -9 }).poor, false);
  assert.equal(setupOf({ ...poor, opp: { opp: "KBA", ha: "H" } }).poor, false);
  assert.equal(setupOf({ ...poor, log: mins(20, 20, 20) }).poor, false);
});

test("hot run, big favourite and cheap with minutes", () => {
  assert.equal(setupOf(S({ run: 4 })).run, true);
  assert.equal(setupOf(S({ run: 3.9 })).run, false);
  assert.equal(setupOf(S({ run: 8, price: 13 })).run, false);
  assert.equal(setupOf(S({ mg: 8 })).fav, true);
  assert.equal(setupOf(S({ mg: 7.9 })).fav, false);
  // a player who barely plays gets nothing from a big win
  assert.equal(setupOf(S({ mg: 8, log: mins(11, 12, 12) })).fav, false);
  assert.equal(setupOf(S({ price: 5, log: mins(18, 18, 18) })).mins, true);
  assert.equal(setupOf(S({ price: 5, log: mins(18, 17, 18) })).mins, false);
  assert.equal(setupOf(S({ price: 7, log: mins(30, 30, 30) })).mins, false);
});

test("nothing for a player who is out or has no game", () => {
  assert.deepEqual(setupOf(S({ out: true })), {});
  assert.deepEqual(setupOf(S({ opp: undefined })), {});
});
