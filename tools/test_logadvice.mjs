// Tests for the advice log (tools/log_advice.mjs): what the site would have said at a round's deadline.
// Run: node --test tools/test_logadvice.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync, existsSync, readFileSync as read } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { adviceFor, logAll, VARIANTS } from "./log_advice.mjs";

// Round 14 is in the repo for good (never rewritten). Its actual points are removed: the advice uses the inputs only.
const snap14 = () => { const s = JSON.parse(readFileSync(new URL("../history/round-14.json", import.meta.url), "utf8")); delete s.actual; return s; };

test("the advice for a round: four proposals, and his squad's lineup with a captain on the court", () => {
  const a = adviceFor(snap14(), "abc123");
  assert.equal(a.round, 14); assert.equal(a.code, "abc123");
  assert.deepEqual(a.proposals.map(p => [p.mode, p.lam]), VARIANTS);
  for (const p of a.proposals) { assert.ok(p.pts > 0); assert.ok(Array.isArray(p.trades)); }
  assert.equal(a.lineup.court.length, 5);
  assert.equal(a.lineup.bench.length, 4);
  const court = new Set(a.lineup.court.map(p => p.id));
  assert.ok(court.has(a.lineup.captain[0].id), "the first captain plays on the court");
  assert.deepEqual(a.squad.players, snap14().squad.players);
});

test("it writes once and never overwrites; a finished round (actual points in) gets none", () => {
  const dir = mkdtempSync(join(tmpdir(), "adv-"));
  const open = snap14(), done = { ...snap14(), round: 99, actual: { players: { 1: { fpt: 1 } }, coaches: {} } };
  writeFileSync(join(dir, "round-14.json"), JSON.stringify(open));
  writeFileSync(join(dir, "round-99.json"), JSON.stringify(done));
  assert.equal(logAll(dir, "x").length, 1);
  assert.ok(existsSync(join(dir, "advice-14.json")));
  assert.ok(!existsSync(join(dir, "advice-99.json")));
  const first = read(join(dir, "advice-14.json"), "utf8");
  assert.equal(logAll(dir, "y").length, 0);
  assert.equal(read(join(dir, "advice-14.json"), "utf8"), first);
});
