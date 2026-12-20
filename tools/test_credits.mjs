// Tests for the app's credits in index.html: the total the official app shows for a round, which is the team's value for
// that round whatever the saved bank says. Run: node --test tools/test_credits.mjs
// The page is one file, so the test cuts the functions out between their marker comments.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const src = html.slice(html.indexOf("// credits:begin"), html.indexOf("// credits:end"));
const { creditsOf, appCredits } = new Function(src + "\nreturn {creditsOf,appCredits};")();

test("creditsOf keeps a total with its round, rounded to 0.1; anything else is no credits", () => {
  assert.deepEqual(creditsOf({ total: 113.5, round: 19 }), { total: 113.5, round: 19 });
  assert.deepEqual(creditsOf({ total: "113.46", round: "19" }), { total: 113.5, round: 19 });
  assert.equal(creditsOf(null), null);
  assert.equal(creditsOf({ total: 0, round: 19 }), null);
  assert.equal(creditsOf({ total: 113.5 }), null);
});

test("appCredits counts only for the round it was read in: prices move after every round", () => {
  const team = { credits: { total: 113.5, round: 19 } };
  assert.equal(appCredits(team, 19), 113.5);
  assert.equal(appCredits(team, 20), null);
  assert.equal(appCredits({ credits: null }, 19), null);
});

test("the market value takes the app's credits before last round's squad and bank", () => {
  const mv = html.slice(html.indexOf("function marketValue(){"), html.indexOf("// what the proposal may spend"));
  assert.ok(mv.indexOf("appCredits(team,D.round)") > 0 && mv.indexOf("appCredits(team,D.round)") < mv.indexOf("start.bank"));
});
