import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as c from "../src/core.js";
const J = (n) => JSON.parse(readFileSync(new URL(`../data/${n}.json`, import.meta.url)));
const meta = J("meta");
const get = (n, k = "d") => { const a = c.locate(n, k === "d" ? meta.daily : meta.practice, meta.chunk); return J(k + a.file)[a.index]; };

test("the same local date always gives the same puzzle", () => {
  assert.equal(c.dayNumber(new Date(2026, 11, 28, 0, 1)), 1);
  assert.equal(c.dayNumber(new Date(2026, 11, 28, 23, 59)), 1);
  assert.equal(c.dayNumber(new Date(2026, 11, 29)), 2);
  assert.equal(c.dayNumber(new Date(2027, 11, 28)), 366);
  assert.equal(c.dayNumber(new Date(2020, 0, 1)), 1);
  assert.deepEqual(get(5), get(5));
  assert.notDeepEqual(get(5), get(6));
});
test("every calendar day moves on by exactly one, across clock changes", () => {
  for (let i = 0; i < 1500; i++) assert.equal(c.dayNumber(new Date(2026, 11, 28 + i, 12)), i + 1);
});
test("after the last stored daily the list starts again", () => {
  assert.deepEqual(c.locate(meta.daily + 1, meta.daily, meta.chunk), { file: 0, index: 0 });
  assert.deepEqual(c.locate(meta.daily, meta.daily, meta.chunk), { file: Math.floor((meta.daily - 1) / meta.chunk), index: (meta.daily - 1) % meta.chunk });
});
test("score is 100 at 1% and loses 50 for each doubling or halving", () => {
  assert.equal(c.score(0.01), 100);
  assert.equal(c.score(0.02), 50); assert.equal(c.score(0.005), 50);
  assert.equal(c.score(0.04), 0); assert.equal(c.score(0.0025), 0); assert.equal(c.score(1), 0); assert.equal(c.score(0), 0);
  assert.equal(c.score(0.012), c.score(0.01 / 1.2));
  let last = 101; for (let s = 0.01; s < 0.05; s *= 1.01) { assert.ok(c.score(s) <= last); last = c.score(s); }
});
test("figures are written plainly", () => {
  assert.equal(c.pct(1), "100%"); assert.equal(c.pct(0.2688), "26.9%"); assert.equal(c.pct(0.0104), "1.04%"); assert.equal(c.pct(0), "<0.03%");
  assert.equal(c.people(0.01, 340110990), "3.4 million"); assert.equal(c.people(0.001, 340110990), "340,000");
});
test("a pick keeps group share divided by the share before it", () => {
  const p = c.unpack(get(1), meta.traits), path = [...p.groups.keys()].find((k) => k.length === 3);
  const st = c.steps(p, path);
  assert.equal(st.length, 3);
  assert.ok(Math.abs(st.reduce((a, s) => a * s.kept, 1) - p.groups.get(path)) < 1e-12);
  assert.equal(st[0].share, st[0].after);
});
test("percentile, best route and strongest link", () => {
  const g = new Map([["", 1], ["0", 0.3], ["1", 0.2], ["2", 0.4], ["00", 0.0101], ["01", 0.02], ["02", 0.001]]);
  const p = { groups: g };
  assert.equal(c.bestLine(p), "00");
  assert.deepEqual(c.beaten(p, 99), { all: 6, percent: 83 });
  assert.equal(c.strongestLink([{ share: 0.1, kept: 0.1, after: 0.1 }, { share: 0.2, kept: 0.21, after: 0.02 }]), null);
  assert.equal(c.strongestLink([{ share: 0.1, kept: 0.1, after: 0.1 }, { id: "x", share: 0.1, kept: 0.5, after: 0.05 }]).id, "x");
  assert.equal(c.strongestLink([{ share: 0.4, kept: 0.4, after: 0.4 }, { id: "none", share: 0.29, kept: 0, after: 0 }]).id, "none");
});
test("shared text names no trait", () => {
  const p = c.unpack(get(3), meta.traits), path = c.bestLine(p), t = c.shareText({ title: "Cross Section No. 3", puzzle: p, path, url: "" });
  for (const s of p.rounds.flat()) assert.ok(!t.includes(s.label));
  assert.equal(t.split("\n").length, 3);
  assert.equal([...t.split("\n")[2]].length, path.length + 1);
});
test("streaks count consecutive days and survive until the end of the next day", () => {
  const r = (...d) => Object.fromEntries(d.map((n) => [n, { points: 80 }]));
  assert.equal(c.stats(r(1, 2, 3), 3).current, 3);
  assert.equal(c.stats(r(1, 2, 3), 4).current, 3);
  assert.equal(c.stats(r(1, 2, 3), 5).current, 0);
  assert.deepEqual((({ current, best, played }) => ({ current, best, played }))(c.stats(r(1, 2, 3, 7, 8), 8)), { current: 2, best: 3, played: 5 });
  assert.equal(c.stats({}, 1).played, 0);
});
