// Game rules with no page code, shared by the game and the tests.

export const TARGET = 0.01;
export const OPTS = 3;
export const DOTS = 10000;
const EPOCH = Date.UTC(2026, 11, 28); // puzzle No. 1

// Puzzle number for the player's own calendar date.
export function dayNumber(date = new Date()) {
  const n = Math.round((Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) - EPOCH) / 864e5) + 1;
  return Math.max(1, n);
}

// Which stored puzzle a number means. After the last stored day the list starts again.
export function locate(n, total, chunk) {
  const i = (((n - 1) % total) + total) % total;
  return { file: Math.floor(i / chunk), index: i % chunk };
}

// 100 points at 1%, minus 50 for each doubling or halving away from it.
export function score(share) {
  if (!(share > 0)) return 0;
  return Math.max(0, Math.floor(100 - 50 * Math.abs(Math.log2(share / TARGET)) + 0.5));
}

export function verdict(points, share) {
  if (points >= 97) return "Dead on";
  if (points >= 88) return "Razor close";
  if (points >= 70) return "Close";
  if (points >= 40) return share > TARGET ? "Too broad" : "A little deep";
  return share > TARGET ? "Far too broad" : "Cut too deep";
}

// Shares are stored as two characters each, on a log scale from 0.001% to 100%.
const AB = Array.from({ length: 92 }, (_, i) => String.fromCharCode(35 + i)).filter((c) => c !== "\\").join("");
const BASE = AB.length, TOP = BASE * BASE - 1;
export function decode(text) {
  const out = [];
  for (let i = 0; i < text.length; i += 2) {
    const c = AB.indexOf(text[i]) * BASE + AB.indexOf(text[i + 1]);
    out.push(c === 0 ? 0 : 10 ** (((c - 1) / (TOP - 1)) * 5 - 5));
  }
  return out;
}

// Unpack a stored puzzle. Groups are keyed by the options picked: "" is everyone, "20" is
// the third option and then the first. A group under 1% ends the game, so it has no children.
export function unpack(raw, traits) {
  const rounds = raw.s.map((slate) => slate.map((t) => ({ id: traits[t][0], label: traits[t][1], share: traits[t][2] })));
  const values = decode(raw.t), groups = new Map([["", 1]]);
  let level = [""], at = 0;
  rounds.forEach((slate, r) => {
    const next = [];
    for (const path of level) for (let i = 0; i < OPTS; i++) {
      // In round one the group's share is the national share, so use that figure as printed.
      const share = r === 0 ? slate[i].share : values[at];
      at++;
      groups.set(path + i, share);
      if (share >= TARGET) next.push(path + i);
    }
    level = next;
  });
  if (at !== values.length) throw new Error("puzzle data does not match its slates");
  return { rounds, groups };
}

export const isOver = (puzzle, path) => path.length > 0 && (puzzle.groups.get(path) < TARGET || path.length === puzzle.rounds.length);

export function isValidPath(puzzle, path) { return typeof path === "string" && puzzle.groups.has(path); }

export function steps(puzzle, path) {
  return [...path].map((c, r) => {
    const before = puzzle.groups.get(path.slice(0, r)), after = puzzle.groups.get(path.slice(0, r + 1));
    return { ...puzzle.rounds[r][+c], before, after, kept: after / before };
  });
}

export function bestLine(puzzle) {
  let best = null, gap = Infinity;
  for (const [path, s] of puzzle.groups) {
    const g = path && s > 0 ? Math.abs(Math.log(s / TARGET)) : Infinity;
    if (g < gap - 1e-12) { gap = g; best = path; }
  }
  return best;
}

// Share of the day's possible endings that score lower than this one.
export function beaten(puzzle, points) {
  let lower = 0, all = 0;
  for (const [path, s] of puzzle.groups) if (path) { all++; if (score(s) < points) lower++; }
  return { all, percent: Math.floor((100 * lower) / all) };
}

// The pick, after the first, where the trait was most over- or under-represented.
export function strongestLink(list) {
  let top = null, size = 0.18; // below this the difference is not worth a sentence
  for (const s of list.slice(1)) {
    // A trait that emptied the group is the strongest link of all.
    const d = Math.abs(Math.log(Math.max(s.kept, 1e-6) / s.share));
    if (d > size) { size = d; top = s; }
  }
  return top;
}

export function pct(s) {
  if (!(s > 0)) return "<0.03%";
  if (s >= 0.9995) return "100%";
  return (s * 100).toFixed(s >= 0.0995 ? 1 : 2) + "%";
}
// Whole percentages for the share of a group, where a second decimal would only distract.
export function rough(s) {
  if (!(s > 0)) return "almost none";
  const p = s * 100;
  return p >= 99.5 ? "over 99%" : p >= 9.95 ? Math.round(p) + "%" : p >= 0.1 ? p.toFixed(1) + "%" : "under 0.1%";
}
export function people(s, population) {
  const n = s * population;
  if (n >= 1e8) return Math.round(n / 1e6) + " million";
  if (n >= 1e6) return (n / 1e6).toFixed(1) + " million";
  return (Math.round(n / 1e4) * 1e4).toLocaleString("en-US");
}

// The field thins, one bar per pick. It shows no trait and no figure but the last.
export function shareText({ title, puzzle, path, url }) {
  const end = puzzle.groups.get(path), bars = "▁▂▃▄▅▆▇█";
  const row = "█" + [...path].map((_, r) => {
    const s = puzzle.groups.get(path.slice(0, r + 1));
    return s < TARGET ? (s < TARGET / 1.15 ? "·" : "▁") : bars[Math.min(7, Math.round((7 * Math.log10(s / TARGET)) / 2))];
  }).join("");
  return [title, `${pct(end)} of Americans, ${score(end)}/100`, row, url].filter(Boolean).join("\n");
}

// results: { puzzleNumber: { path, points } } for finished dailies
export function stats(results, today) {
  const days = Object.keys(results).map(Number).sort((a, b) => a - b);
  let best = 0, run = 0, prev = null;
  for (const d of days) { run = prev !== null && d === prev + 1 ? run + 1 : 1; best = Math.max(best, run); prev = d; }
  const current = prev !== null && prev >= today - 1 ? run : 0;
  const pts = days.map((d) => results[d].points);
  const bands = [[0, 39], [40, 69], [70, 87], [88, 96], [97, 100]].map(([a, b]) => ({ label: `${a}–${b}`, n: pts.filter((p) => p >= a && p <= b).length }));
  return { played: days.length, current, best, average: pts.length ? Math.round(pts.reduce((a, b) => a + b, 0) / pts.length) : 0, bands };
}
