// The field: 10,000 points, one per 0.01% of the population. A section line sweeps across
// and the points that are no longer in the group drop out behind it.
import { DOTS } from "./core.js";

// A fixed shuffle, so a smaller group is always part of the larger one before it.
const rank = (() => {
  const a = Uint16Array.from({ length: DOTS }, (_, i) => i);
  let s = 20261228;
  const rnd = () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  for (let i = DOTS - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
})();

// Near-square spacing, nudged to the column count that leaves the last row fullest.
function columns(aspect) {
  const ideal = Math.sqrt(DOTS * aspect);
  let best = 0, waste = Infinity;
  for (let c = Math.max(1, Math.ceil(ideal * 0.94)); c <= Math.max(1, ideal * 1.06); c++) {
    const w = Math.ceil(DOTS / c) * c - DOTS;
    if (w < waste) { waste = w; best = c; }
  }
  return best || Math.max(1, Math.round(ideal));
}

export function createField(canvas) {
  const ctx = canvas.getContext("2d");
  let shown = 1, from = 1, sweep = 1, frame = 0, W = 0, H = 0;
  const count = (s) => (s > 0 ? Math.max(1, Math.round(s * DOTS)) : 0);

  function draw() {
    if (!W || !H) return;
    const css = getComputedStyle(canvas), ink = css.borderTopColor, hot = css.color;
    const cols = columns(W / H), rows = Math.ceil(DOTS / cols), px = W / cols, py = H / rows, pitch = Math.min(px, py);
    const nA = count(from), nB = count(shown), x0 = sweep * (W + 30) - 15;
    const radius = (n) => Math.min(pitch * 0.36 * Math.max(1, (DOTS / Math.max(n, 1)) ** 0.29), 4.2);
    const rA = radius(nA), rB = radius(nB), g = pitch * 0.2;
    ctx.clearRect(0, 0, W, H);
    const ghosts = new Path2D(), live = new Path2D();
    const dot = (p, x, y, r) => { if (r < 1.3) p.rect(x - r * 0.9, y - r * 0.9, r * 1.8, r * 1.8); else { p.moveTo(x + r, y); p.arc(x, y, r, 0, 7); } };
    for (let i = 0; i < DOTS; i++) {
      const x = ((i % cols) + 0.5) * px, y = (Math.floor(i / cols) + 0.5) * py;
      const passed = sweep >= 1 || x < x0, k = passed ? nB : nA;
      if (rank[i] < k) dot(live, x, y, passed ? rB : rA); else dot(ghosts, x, y, g);
    }
    ctx.fillStyle = ink; ctx.fill(ghosts);
    ctx.fillStyle = hot; ctx.fill(live);
    if (sweep < 1) ctx.fillRect(x0 - 0.5, 0, 1, H);
  }
  function resize() {
    const r = canvas.getBoundingClientRect(), d = Math.min(3, devicePixelRatio || 1);
    if (r.width === W && r.height === H) return;
    W = r.width; H = r.height; canvas.width = Math.round(W * d); canvas.height = Math.round(H * d);
    ctx.setTransform(d, 0, 0, d, 0, 0); draw();
  }
  new ResizeObserver(resize).observe(canvas);
  return {
    redraw: draw,
    // tick(progress) lets the readout count down with the sweep
    to(share, ms, tick = () => {}) {
      cancelAnimationFrame(frame);
      from = shown; shown = share;
      if (!ms) { sweep = 1; draw(); tick(1); return; }
      const start = performance.now();
      const step = (now) => {
        const t = Math.min(1, Math.max(0, (now - start) / ms));
        sweep = t < 0.5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2;
        draw(); tick(sweep);
        if (t < 1) frame = requestAnimationFrame(step);
      };
      frame = requestAnimationFrame(step);
    },
  };
}
