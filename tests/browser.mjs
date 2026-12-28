// Plays the game in Chromium at phone sizes. usage: node tests/browser.mjs [screenshot folder]
// Needs Playwright (npm i --no-save playwright) and takes no other setup.
import assert from "node:assert/strict";
import { readFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { serve } from "../serve.mjs";
import * as c from "../src/core.js";
const { chromium } = createRequire(import.meta.url)("playwright");
const J = (n) => JSON.parse(readFileSync(new URL(`../data/${n}.json`, import.meta.url)));
const meta = J("meta"), daily = (n) => { const a = c.locate(n, meta.daily, meta.chunk); return c.unpack(J("d" + a.file)[a.index], meta.traits); };
const shots = process.argv[2]; if (shots) mkdirSync(shots, { recursive: true });
const server = await serve(0), base = `http://127.0.0.1:${server.address().port}/`, browser = await chromium.launch();
const sizes = { tall: { width: 390, height: 844 }, small: { width: 360, height: 640 } };

async function start(size, opt = {}) {
  const ctx = await browser.newContext({ viewport: sizes[size], deviceScaleFactor: 2, isMobile: true, hasTouch: true, permissions: ["clipboard-read", "clipboard-write"], ...opt });
  const page = await ctx.newPage(), errors = [];
  page.on("pageerror", (e) => errors.push(e.message)); page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  await page.clock.install({ time: opt.time ?? new Date(2026, 11, 28, 9) });
  await page.addInitScript(() => { navigator.share = undefined; });
  await page.goto(base);
  const g = {
    page, errors,
    reload: async () => { await page.reload(); await page.locator("main:not([aria-busy])").waitFor(); },
    rules: async () => { await page.locator("#help[open] [data-close]").tap(); assert.equal(await page.locator("#help[open]").count(), 0); },
    snap: (name) => shots && page.screenshot({ path: `${shots}/${name}-${size}.png` }),
    full: (name) => shots && page.screenshot({ path: `${shots}/${name}-${size}.png`, fullPage: true }),
    pick: async (i) => { await page.locator(".opt").nth(i).tap(); await page.clock.runFor(1000); },
    next: async () => { await page.clock.runFor(3000); await page.clock.runFor(100); },
    play: async (path) => { for (const k of path) { await g.pick(+k); await g.next(); } },
    share: async () => (await page.locator("#share").textContent()),
    stop: () => page.locator("#play .solid").tap(),
    points: async () => parseInt(await page.locator("#result h2 span:last-child").textContent(), 10),
    layout: async (fits) => {
      const m = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, w: innerWidth, sh: document.documentElement.scrollHeight, h: innerHeight,
        small: [...document.querySelectorAll("button, summary")].filter((b) => b.offsetParent && b.getBoundingClientRect().height < 44).map((b) => b.textContent) }));
      assert.ok(m.sw <= m.w, `scrolls sideways: ${m.sw}`); assert.deepEqual(m.small, [], "touch targets under 44px");
      if (fits) assert.ok(m.sh <= m.h, `needs scrolling: ${m.sh} > ${m.h}`);
    },
    end: async () => { assert.deepEqual(errors, []); await ctx.close(); },
  };
  return g;
}

const P1 = daily(1), best = c.bestLine(P1), find = (f) => [...P1.groups].find(([k, s]) => k && f(k, s))[0];
const cases = {
  async "good result, share and stats"(size) {
    const g = await start(size); await g.snap("rules"); await g.layout(); await g.rules(); await g.snap("start"); await g.layout(true);
    for (const [i, k] of [...best].entries()) { await g.pick(+k); await g.snap(`pick${i + 1}`); await g.next(); if (i < best.length - 1) { await g.snap(`round${i + 2}`); await g.layout(i < 2); } }
    if (await g.page.locator("#play").isVisible()) await g.stop();
    assert.ok((await g.points()) >= 98); assert.equal(await g.share(), c.pct(P1.groups.get(best)));
    await g.snap("good"); await g.full("good-full"); await g.layout();
    await g.page.getByRole("button", { name: "Share result" }).tap();
    await g.page.getByText("Copied.").waitFor();
    const text = await g.page.evaluate(() => navigator.clipboard.readText());
    assert.match(text, /^Cross Section No\. 1\n/); for (const t of P1.rounds.flat()) assert.ok(!text.includes(t.label));
    await g.page.locator("#open-stats").tap(); await g.snap("stats"); await g.layout();
    assert.match(await g.page.locator("#stats-body").textContent(), /1Played.*1Streak/);
    await g.end();
  },
  async "stopping early scores what the button promised"(size) {
    const g = await start(size); await g.rules(); const p = find((k, s) => k.length === 2 && s > 0.013);
    await g.play(p); const promised = parseInt(await g.page.locator("#play .solid span").textContent(), 10);
    await g.stop(); assert.equal(await g.points(), promised); await g.full("early"); await g.end();
  },
  async "going under 1% ends the game"(size) {
    const g = await start(size); await g.rules(); await g.play(find((k, s) => s < 0.004));
    assert.ok(await g.page.locator("#result").isVisible()); assert.ok((await g.points()) < 40); await g.snap("over"); await g.full("over-full");
    await g.reload(); await g.page.locator("#result h2").waitFor(); // a finished daily stays finished
    await g.end();
  },
  async "reload keeps every pick, even mid-animation"(size) {
    const g = await start(size); await g.rules(); const p = find((k, s) => k.length === 2 && s > 0.011);
    await g.play(p[0]); await g.page.locator(".opt").nth(+p[1]).tap(); await g.reload();
    assert.equal(await g.share(), c.pct(P1.groups.get(p))); assert.match(await g.page.locator(".cols").textContent(), /Round 3/);
    assert.equal(await g.page.locator("#help[open]").count(), 0, "rules are shown once"); await g.end();
  },
  async "double taps cannot spend two picks"(size) {
    const g = await start(size); await g.rules(); const o = find((k, s) => k.length === 1 && s >= 0.01);
    await g.page.locator(".opt").nth(+o).tap(); for (let i = 0; i < 3; i++) await g.page.locator(".opt").nth(i).tap({ force: true }); await g.next();
    assert.equal(await g.share(), c.pct(P1.groups.get(o))); await g.end();
  },
  async "practice, then back to the daily"(size) {
    const g = await start(size); await g.rules(); await g.play(find((k, s) => s < 0.01));
    await g.page.getByRole("button", { name: "Practice" }).tap(); await g.page.getByText("Pick a trait to begin").waitFor();
    assert.equal(await g.page.locator("#edition").textContent(), "Practice"); await g.pick(0); await g.next(); await g.snap("practice");
    if (await g.page.locator("#play").isVisible()) await g.stop();
    await g.page.getByRole("button", { name: "Today’s puzzle" }).tap(); await g.page.getByText("Practice", { exact: true }).waitFor();
    const s = await g.page.evaluate(() => JSON.parse(localStorage.getItem("cross-section-v1"))); assert.equal(Object.keys(s.daily).length, 1); await g.end();
  },
  async "the next day brings a new puzzle and a longer streak"(size) {
    const g = await start(size); await g.rules(); await g.play(find((k, s) => s < 0.01));
    await g.page.clock.setSystemTime(new Date(2026, 11, 29, 9)); await g.reload(); await g.page.locator(".opt").first().waitFor();
    assert.equal(await g.page.locator("#edition").textContent(), "No. 2");
    const P2 = daily(2); await g.play([...P2.groups].find(([, s]) => s < 0.01)[0]);
    await g.page.getByText("2 days in a row.").waitFor(); await g.end();
  },
  async "reduced motion and dark theme"(size) {
    const g = await start(size, { reducedMotion: "reduce", colorScheme: "dark" }); await g.rules(); await g.page.locator(".opt").first().tap();
    assert.equal(await g.share(), c.pct(P1.groups.get("0")), "no count-down animation"); await g.snap("dark");
    assert.match(await g.page.locator("#live").textContent(), /of your group/);
    await g.stop(); assert.match(await g.page.locator(".cols").textContent(), /Round 2/, "the player moves on by hand");
    await g.end();
  },
  async "damaged saved data is ignored"(size) {
    const g = await start(size); for (const bad of ["{", "null", '{"daily":{"1":{"path":"99x","done":true}}}']) {
      await g.page.evaluate((b) => localStorage.setItem("cross-section-v1", b), bad); await g.reload(); await g.page.locator(".opt").first().waitFor(); }
    await g.end();
  },
};
let failed = 0;
const jobs = Object.entries(cases).flatMap(([name, f]) => Object.keys(sizes).map((s) => ({ name: `${name} (${s})`, run: () => f(s) })));
await Promise.all(Array.from({ length: 4 }, async () => { for (let j; (j = jobs.shift()); ) try { await j.run(); console.log("ok   ", j.name); } catch (e) { failed++; console.log("FAIL ", j.name, "\n", e.message); } }));
await browser.close(); server.close(); console.log(failed ? `${failed} failed` : "all passed"); process.exit(failed ? 1 : 0);
