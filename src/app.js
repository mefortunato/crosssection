import { TARGET, dayNumber, locate, score, verdict, unpack, isOver, isValidPath, steps, bestLine, beaten, strongestLink, pct, rough, people, shareText, stats } from "./core.js";
import { createField } from "./field.js";

const $ = (id) => document.getElementById(id);
const el = (tag, cls, ...kids) => { const n = document.createElement(tag); if (cls) n.className = cls; n.append(...kids.filter((k) => k !== null)); return n; };
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const field = createField($("field"));

// --- saved progress ---------------------------------------------------------------
const KEY = "cross-section-v1";
const saved = (() => {
  const blank = { daily: {}, practice: null, seenRules: false };
  try {
    const s = JSON.parse(localStorage.getItem(KEY));
    return s && typeof s === "object" && s.daily && typeof s.daily === "object" ? { ...blank, ...s } : blank;
  } catch { return blank; }
})();
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch { /* play on without saving */ } };
const finished = () => Object.fromEntries(Object.entries(saved.daily).filter(([, r]) => r.done));

// --- puzzle files -----------------------------------------------------------------
const cache = new Map();
const load = (name) => {
  if (!cache.has(name)) cache.set(name, fetch(`data/${name}.json`).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).catch((e) => { cache.delete(name); throw e; }));
  return cache.get(name);
};
let meta, game = null, token = 0;

async function open(mode) {
  const mine = ++token;
  try {
    meta = await load("meta");
    let n, rec;
    if (mode === "daily") {
      n = dayNumber();
      rec = saved.daily[n] ??= { path: "", done: false };
    } else {
      if (!saved.practice || saved.practice.done) {
        // Walk the practice list from a random start, so nothing repeats until all are played.
        const last = saved.practice?.n ?? Math.floor(Math.random() * meta.practice);
        saved.practice = { n: (last % meta.practice) + 1, path: "", done: false };
      }
      rec = saved.practice; n = rec.n;
    }
    const at = locate(n, mode === "daily" ? meta.daily : meta.practice, meta.chunk);
    const file = await load((mode === "daily" ? "d" : "p") + at.file);
    if (mine !== token) return;
    const puzzle = unpack(file[at.index], meta.traits);
    if (!isValidPath(puzzle, rec.path) || (rec.done && !rec.path)) { rec.path = ""; rec.done = false; }
    game = { mode, n, rec, puzzle, busy: false };
    if (isOver(puzzle, rec.path) && !rec.done) finish();
    save();
    $("edition").textContent = mode === "daily" ? `No. ${n}` : "Practice";
    $("game").removeAttribute("aria-busy");
    render(); field.to(puzzle.groups.get(rec.path), 0);
  } catch (e) {
    console.error(e);
    if (mine !== token) return;
    $("game").removeAttribute("aria-busy"); $("result").hidden = true;
    const again = el("button", "solid", "Try again"); again.type = "button"; again.onclick = () => open(mode);
    $("play").hidden = false; $("play").replaceChildren(el("p", "group", "The puzzle did not load. Check your connection."), again);
  }
}

// --- drawing ----------------------------------------------------------------------
const at = (s) => Math.min(100, Math.max(0, -25 * Math.log10(Math.max(s, 1e-4)))); // ruler position, 100% to 0.01%
function ruler(path) {
  const r = $("ruler"); r.replaceChildren();
  for (let d = 0; d > -4; d--) for (let k = 1; k < 10; k++) {
    const i = el("i", k === 1 ? (d === -2 ? "goal" : "major") : ""); i.style.left = at(10 ** d / k) + "%"; r.append(i);
  }
  for (const [s, t] of [[1, "100%"], [0.1, "10%"], [0.01, "1%"], [0.001, "0.1%"], [0.0001, "0.01%"]]) {
    const n = el("span", s === TARGET ? "goal" : "", t); n.style.left = at(s) + "%"; r.append(n);
  }
  for (let i = 0; i <= path.length; i++) {
    const m = el("u", i === path.length ? "now" : ""); m.style.left = at(game.puzzle.groups.get(path.slice(0, i))) + "%"; r.append(m);
  }
}
function need(s, over) {
  const n = $("need"); n.replaceChildren();
  if (over) n.append(s > 0 ? `${people(s, meta.population)} people` : "Too few to measure");
  else if (s === 1) n.append("All 340 million Americans. ", el("b", "", "Get to 1%."));
  else n.append("To land on 1%, keep ", el("b", "", rough(TARGET / s)), " of this group");
}

function render() {
  const { puzzle, rec } = game, s = puzzle.groups.get(rec.path);
  document.body.classList.toggle("done", rec.done);
  $("share").textContent = pct(s); need(s, rec.done); ruler(rec.path);
  $("play").hidden = rec.done; $("result").hidden = !rec.done;
  if (rec.done) renderResult(); else renderRound();
}

function renderRound() {
  const { puzzle, rec } = game, r = rec.path.length, s = puzzle.groups.get(rec.path), list = steps(puzzle, rec.path);
  const about = el("p", "group");
  if (!r) about.append(el("span", "mute", "Each dot is 34,000 people. When about 100 are left, you are at 1%."));
  else {
    about.append(el("span", "mute", "Your group: "), list.map((x) => x.label).join(" · "));
  }
  const head = el("div", "cols", el("span", "", `Round ${r + 1} of ${puzzle.rounds.length}`), el("span", "", "Share of all Americans"));
  head.tabIndex = -1;
  const opts = puzzle.rounds[r].map((t, i) => {
    const b = el("button", "opt", el("span", "t", t.label), el("span", "v", pct(t.share)));
    b.type = "button"; b.setAttribute("aria-label", `${t.label}. ${pct(t.share)} of all Americans.`);
    b.onclick = () => pick(i); return b;
  });
  const stop = el("button", "solid"); stop.type = "button";
  if (r) { stop.append(`Stop at ${pct(s)}`, el("span", "", `${score(s)} points`)); stop.onclick = () => { if (!game.busy) { finish(); save(); render(); announceEnd(); } }; }
  else { stop.append("Pick a trait to begin"); stop.setAttribute("aria-disabled", "true"); stop.tabIndex = -1; }
  $("play").replaceChildren(about, head, ...opts, stop);
}

let advance = null;
function pick(i) {
  if (game.busy) return; // only the button below skips the reveal
  const { puzzle, rec } = game, g = game, r = rec.path.length, before = puzzle.groups.get(rec.path);
  rec.path += i; g.busy = true;
  const after = puzzle.groups.get(rec.path), over = isOver(puzzle, rec.path);
  if (over) finish();
  save(); // saved before the animation, so a reload cannot undo a pick
  const chosen = puzzle.rounds[r][i];
  $("live").textContent = `${chosen.label}: ${rough(after / before)} of your group. Your group is now ${pct(after)} of Americans.`;
  // Show what each trait would have kept. The three are never offered again.
  // In round one the group is everyone, so there is nothing new to show.
  if (r) $("play").querySelector(".cols").lastChild.textContent = "Share of your group";
  [...$("play").querySelectorAll(".opt")].forEach((b, k) => {
    b.classList.add(k === i ? "yes" : "not"); b.setAttribute("aria-disabled", "true");
    if (r) b.lastChild.textContent = rough(puzzle.groups.get(rec.path.slice(0, r) + k) / before);
  });
  const stop = $("play").querySelector(".solid"); stop.removeAttribute("aria-disabled"); stop.tabIndex = 0;
  stop.replaceChildren(over ? "See the result" : "Next round"); stop.onclick = () => advance?.();
  ruler(rec.path); need(after, over);
  const ms = calm.matches ? 0 : 900;
  field.to(after, ms, (t) => { if (game === g) $("share").textContent = pct(t >= 1 || !after ? after : before * (after / before) ** t); });
  const timer = calm.matches ? 0 : setTimeout(() => advance?.(), over ? 2600 : r ? 2100 : 1300);
  advance = () => {
    clearTimeout(timer); advance = null; g.busy = false;
    if (game !== g) return;
    render(); if (over) announceEnd(); else $("play").querySelector(".cols").focus({ preventScroll: true });
  };
}

function finish() {
  const { rec, puzzle } = game; rec.done = true; rec.points = score(puzzle.groups.get(rec.path));
}
function announceEnd() {
  const s = game.puzzle.groups.get(game.rec.path);
  $("live").textContent = `Finished at ${pct(s)} of Americans. ${game.rec.points} points.`;
  scrollTo(0, 0); $("result").querySelector("h2").focus({ preventScroll: true });
}

function renderResult() {
  const { puzzle, rec, mode, n } = game, end = puzzle.groups.get(rec.path), list = steps(puzzle, rec.path), pts = score(end);
  const out = [];
  const h = el("h2", "", el("span", "", verdict(pts, end)), el("span", "", `${pts} points`)); h.tabIndex = -1;
  const b = beaten(puzzle, pts), top = score(puzzle.groups.get(bestLine(puzzle)));
  out.push(h, el("p", "", pts >= top ? `No ending ${mode === "daily" ? "today" : "here"} scores higher.` : b.percent ? `Better than ${b.percent}% of the ${b.all} possible endings.` : end > 0 ? `About ${Math.max(2, Math.round(end > TARGET ? end / TARGET : TARGET / end))} times too ${end > TARGET ? "large" : "small"}.` : "Fewer than 500 survey records match, too few to measure."));

  const acts = el("div", "acts"), note = el("p", "note"); note.setAttribute("role", "status");
  const share = el("button", "solid", "Share result"); share.type = "button"; share.onclick = () => shareResult(note);
  const other = el("button", "line", mode === "daily" ? "Practice" : "Another"); other.type = "button"; other.onclick = () => { scrollTo(0, 0); open("practice"); };
  const second = el("button", "line", mode === "daily" ? "Stats" : "Today’s puzzle"); second.type = "button"; second.onclick = () => (mode === "daily" ? showStats() : (scrollTo(0, 0), open("daily")));
  acts.append(share, other, second); out.push(acts, note);
  if (mode === "daily") {
    const st = stats(finished(), dayNumber());
    note.textContent = `${st.current > 1 ? `${st.current} days in a row. ` : ""}Next puzzle at midnight.`;
  }

  const link = strongestLink(list);
  const others = list.length > 1;
  out.push(el("h3", "", link ? `“${link.label}” fits ${rough(link.share)} of Americans, but ${rough(link.kept)} of your group.` : others ? "Your traits were barely linked." : "You stopped after one trait."));
  if (others) {
    out.push(el("p", "", "How common each trait was among all Americans (ring) and in your group when you picked it (dot)."));
    const ul = el("ul", "links");
    for (const [i, x] of list.entries()) {
      const a = x.share * 100, k = Math.min(100, x.kept * 100), bar = el("div", "dumb"); bar.setAttribute("aria-hidden", "true");
      if (i) { const s = el("s"); s.style.left = Math.min(a, k) + "%"; s.style.width = Math.abs(a - k) + "%"; const ring = el("u"); ring.style.left = a + "%"; bar.append(s, ring); }
      const dot = el("i"); dot.style.left = k + "%"; bar.append(dot);
      const v = el("span"); if (i) v.append(rough(x.share) + " → "); v.append(el("b", "", rough(x.kept)));
      if (i) v.setAttribute("aria-label", `${rough(x.share)} of Americans, ${rough(x.kept)} of your group`);
      ul.append(el("li", "", el("div", "row", el("span", "", x.label), v), bar));
    }
    out.push(ul);
  }
  const route = (rows) => { const ol = el("ol", "route"); for (const [t, s] of rows) ol.append(el("li", "", el("span", "", t), el("span", "", pct(s)))); return ol; };
  if (!isOver(puzzle, rec.path)) {
    const next = puzzle.rounds[rec.path.length].map((t, i) => [t.label, puzzle.groups.get(rec.path + i)]);
    const better = next.filter(([, s]) => score(s) > pts).length;
    out.push(el("h3", "", better ? "One more pick could have helped" : "You were right to stop"), el("p", "", "Where each trait on offer would have taken you."), route(next));
  }
  const best = bestLine(puzzle);
  if (pts < top) out.push(el("h3", "", `The closest route ends at ${pct(puzzle.groups.get(best))}`), route(steps(puzzle, best).map((x) => [x.label, x.after])));
  out.push(el("p", "foot", "Survey estimates for everyone living in the United States in 2024. Source: U.S. Census Bureau, American Community Survey 1-year PUMS. Not endorsed by the Census Bureau."));
  $("result").replaceChildren(...out);
}

async function shareResult(note) {
  const { puzzle, rec, mode, n } = game;
  const url = window.top === window && /^https?:$/.test(location.protocol) ? location.origin + location.pathname : "";
  const text = shareText({ title: `Cross Section ${mode === "daily" ? `No. ${n}` : "practice"}`, puzzle, path: rec.path, url });
  if (navigator.share && matchMedia("(pointer: coarse)").matches) {
    try { await navigator.share({ text }); return; } catch (e) { if (e.name === "AbortError") return; }
  }
  try { await navigator.clipboard.writeText(text); note.textContent = "Copied. It gives away no traits."; }
  catch {
    // No clipboard here: show the text so it can be copied by hand.
    const pre = el("textarea"); pre.value = text; pre.readOnly = true; pre.rows = 4; pre.setAttribute("aria-label", "Result to copy"); pre.style.cssText = "width:100%;font:inherit;background:none;color:inherit;border:1px solid var(--line);padding:8px";
    note.replaceChildren(pre); pre.select();
  }
}

// --- dialogs ----------------------------------------------------------------------
function showStats() {
  const s = stats(finished(), dayNumber()), figs = el("div", "figs"), bands = el("div", "bands"), max = Math.max(1, ...s.bands.map((b) => b.n));
  for (const [v, t] of [[s.played, "Played"], [s.average, "Average"], [s.current, "Streak"], [s.best, "Longest"]]) figs.append(el("div", "", el("b", "", String(v)), t));
  for (const b of [...s.bands].reverse()) { const i = el("i"); i.style.width = (100 * b.n) / max + "%"; if (!b.n) i.style.visibility = "hidden"; bands.append(el("div", "", el("span", "", b.label), i, el("span", "", String(b.n)))); }
  $("stats-body").replaceChildren(figs, el("p", "", "Points"), bands);
  $("stats").showModal();
}
for (const d of document.querySelectorAll("dialog")) {
  d.addEventListener("click", (e) => { if (e.target === d || e.target.closest("[data-close]")) d.close(); });
}
$("help").addEventListener("close", () => { if (!saved.seenRules) { saved.seenRules = true; save(); } });
$("open-help").onclick = () => $("help").showModal();
$("open-stats").onclick = showStats;

// Colours are read when drawing, so redraw if the theme changes.
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", field.redraw);
new MutationObserver(field.redraw).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
// A tab left open overnight moves on, unless a game is under way.
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && game?.mode === "daily" && game.n !== dayNumber() && (game.rec.done || !game.rec.path)) open("daily");
});

await open("daily");
if (!saved.seenRules && !game?.rec.path) $("help").showModal();
