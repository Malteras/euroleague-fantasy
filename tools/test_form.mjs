// Tests for the Player market's "Pts / cr": fantasy points per credit over the season or his last 1, 3 or 5 games.
// Run: node --test tools/test_form.mjs
// The page is one file, so the test cuts the function out between its marker comments.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const src = html.slice(html.indexOf("// form:begin"), html.indexOf("// form:end"));
const { formOf } = new Function(src + "\nreturn {formOf};")();

const g = (...f) => f.map(fpt => ({ fpt, min: 20 }));            // newest first, like p.log
const P = (o = {}) => ({ price: 5, fpt: 10, gp: 12, log: g(20, 10, 15, 5, 0.5), ...o });

test("the season is fantasy points a game over price", () => {
  const f = formOf(P(), 0);
  assert.equal(f.v, 2); assert.equal(f.n, 12);
});

test("last 1 is his newest game, last 3 the average of the newest three", () => {
  assert.equal(formOf(P(), 1).v, 4);
  assert.equal(formOf(P(), 3).avg, 15);
  assert.equal(formOf(P(), 3).v, 3);
  assert.deepEqual(formOf(P(), 3).g.map(x => x.fpt), [20, 10, 15]);
});

test("last 5 averages all five", () => {
  assert.equal(formOf(P(), 5).avg, 10.1);
});

test("fewer games than the window is null, never a smaller average", () => {
  assert.equal(formOf(P({ log: g(30, 30) }), 3), null);
  assert.equal(formOf(P({ log: [] }), 1), null);
});

test("a game with no minutes is not a game", () => {
  const log = [{ fpt: 0, min: 0 }, ...g(10, 10, 10)];
  assert.equal(formOf(P({ log }), 3).avg, 10);
  assert.equal(formOf(P({ log: [{ fpt: 0, min: 0 }] }), 1), null);
});

test("no price or no season points is null", () => {
  assert.equal(formOf(P({ price: 0 }), 3), null);
  assert.equal(formOf(P({ fpt: null }), 0), null);
});
