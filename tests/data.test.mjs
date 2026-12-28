// Checks on the shipped files, and simulated players over every daily.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import * as c from "../src/core.js";
const dir = new URL("../data/", import.meta.url), J = (n) => JSON.parse(readFileSync(new URL(`${n}.json`, dir)));
const meta = J("meta");
const all = (k, n) => Array.from({ length: Math.ceil(n / meta.chunk) }, (_, i) => J(k + i)).flat();
const raw = { d: all("d", meta.daily), p: all("p", meta.practice) };
const P = { d: raw.d.map((x) => c.unpack(x, meta.traits)), p: raw.p.map((x) => c.unpack(x, meta.traits)) };
const every = [...P.d, ...P.p];

test("counts and shape", () => {
  assert.equal(P.d.length, meta.daily); assert.equal(P.p.length, meta.practice);
  assert.ok(meta.daily >= 1461);
  for (const p of every) { assert.equal(p.rounds.length, meta.rounds); assert.equal(new Set(p.rounds.flat().map((t) => t.id)).size, 18); }
});
test("no two puzzles are the same", () => assert.equal(new Set([...raw.d, ...raw.p].map((x) => JSON.stringify(x.s))).size, every.length));
test("shares are possible: groups only shrink, and stay within each trait's share", () => {
  for (const p of every) for (const [path, s] of p.groups) if (path) {
    const parent = p.groups.get(path.slice(0, -1)), trait = p.rounds[path.length - 1][+path.at(-1)];
    assert.ok(s <= parent * 1.002, "a group grew"); assert.ok(s <= trait.share * 1.002, "a group is larger than its trait");
  }
});
test("the same group has the same share wherever it appears", () => {
  const seen = new Map(); let repeats = 0;
  for (const p of every) for (const [path, s] of p.groups) if (path.length >= 2) {
    const k = c.steps(p, path).map((t) => t.id).sort().join("+");
    if (seen.has(k)) { repeats++; assert.ok(s === seen.get(k), k); } else seen.set(k, s);
  }
  assert.ok(repeats > 500, `only ${repeats} repeats to compare`);
});
test("sensitive subjects stay out", () => {
  const bad = /\b(race|racial|ethnic|hispanic|latino|black|white|asian|native|religio|church|disab|citizen|immigra|foreign|language|food stamps|medicaid|same-sex)/i;
  for (const [, label] of meta.traits) assert.ok(!bad.test(label), label);
});
test("nothing resembling a personal record is shipped", () => {
  for (const f of readdirSync(dir)) assert.match(f, /^(meta|[dp]\d+)\.json$/);
  for (const x of [...raw.d, ...raw.p]) assert.deepEqual(Object.keys(x), ["s", "t"]);
  assert.ok(meta.minRecords >= 500);
});
test("traits stay fresh", () => {
  const uses = new Map(), last = new Map(); let close = 0;
  raw.d.forEach((x, day) => x.s.flat().forEach((t) => { uses.set(t, (uses.get(t) ?? 0) + 1); if (day - (last.get(t) ?? -9) < 2) close++; last.set(t, day); }));
  assert.equal(uses.size, meta.traits.length, "every trait is used");
  assert.ok(Math.max(...uses.values()) < meta.daily * 0.25, `one trait appears on ${Math.max(...uses.values())} days`);
  assert.ok(close / (raw.d.length * 18) < 0.03, `${close} traits return the next day`);
});

// --- players. A simple one-step player is enough here; the generator uses a stronger one.
function rng(seed) { let s = seed; return () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const ends = (p) => [...p.groups].filter(([k]) => k);
function random(p, r) {
  let path = "";
  while (!c.isOver(p, path)) { const a = Math.floor(r() * (path ? 4 : 3)); if (a === 3) break; path += a; }
  return c.score(p.groups.get(path));
}
// Picks the trait expected to leave a workable group, and stops when no pick looks better.
function thinker(p, guess, hope = 78) {
  let path = "";
  while (!c.isOver(p, path)) {
    const s = p.groups.get(path), left = p.rounds.length - path.length - 1;
    const worth = (x) => Math.max(c.score(x), x > 0.013 && left > 0 ? hope - 6 * Math.max(0, Math.log2(x / 0.01) - 1.5 * left) : 0);
    const v = p.rounds[path.length].map((t, i) => worth(s * guess(p, path, i, t)));
    const i = v.indexOf(Math.max(...v));
    if (path && c.score(s) >= v[i]) break;
    path += i;
  }
  return c.score(p.groups.get(path));
}
const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;

test("every puzzle has an excellent route, is not trivially obvious, and rewards knowing the links", () => {
  const r = rng(7), R = [], N = [], I = [];
  const normal = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r());
  const informed = (p, path, i) => { const k = Math.min(0.999, Math.max(1e-4, p.groups.get(path + i) / p.groups.get(path))); return 1 / (1 + Math.exp(-(Math.log(k / (1 - k)) + 0.4 * normal()))); };
  for (const p of every) {
    const e = ends(p), top = e.filter(([, s]) => c.score(s) >= 95);
    assert.ok(Math.max(...e.map(([, s]) => c.score(s))) >= 98, "no excellent route");
    assert.ok(top.length / e.length < 0.2, "excellent endings are too common");
    assert.ok(new Set(top.map(([k]) => k[0])).size >= 2, "only one opening works");
    const a = mean(Array.from({ length: 60 }, () => random(p, r))), b = mean(Array.from({ length: 12 }, () => thinker(p, informed)));
    R.push(a); I.push(b); N.push(mean([66, 72, 78, 84, 90].map((h) => thinker(p, (_, __, ___, t) => t.share, h)))); // bold to cautious
    assert.ok(a < 48, `random play averages ${a}`);
  }
  console.log(`  random ${mean(R).toFixed(1)}  multiplying national shares ${mean(N).toFixed(1)}  informed ${mean(I).toFixed(1)}`);
  assert.ok(mean(I) > mean(R) + 40); assert.ok(mean(I) > mean(N) + 20);
  assert.ok(I.filter((x, k) => x > R[k]).length / I.length > 0.99, "informed play should beat random almost every day");
});
