# Cross Section

A daily puzzle for phones. Build a group that makes up exactly 1% of Americans.

Each round offers three traits, such as an age band, a job or a kind of home. You pick one, and your group shrinks to the people who have it along with everything you picked before. Each trait shows its share of all Americans, but what matters is its share of *your group*, and those can be far apart. Stop as close to 1% as you can. There is no undo.

Everyone gets the same puzzle on the same date. There is also a practice mode, streaks and stats, and a shared result that names no traits.

## Run it

The game is a static site with no build step and no dependencies.

```sh
npm start              # then open http://localhost:8080
```

Opening `index.html` straight from disk does not work, because browsers block modules and `fetch` there.

## Test it

```sh
npm test                                     # rules, dates, data checks and simulated players (Node 20+)
npm i --no-save playwright && npx playwright install chromium
npm run test:browser                         # plays the game at 390x844 and 360x640
node tests/browser.mjs /tmp/shots            # the same, saving screenshots
```

## Deploy it

**GitHub Pages:** `.github/workflows/deploy.yml` tests and publishes the site on every push to `main`, or by hand from the Actions tab. It needs one setting, once: in the repository, open Settings > Pages and set Source to "GitHub Actions". The site is then at `https://mefortunato.github.io/crosssection/`.

**Anywhere else:** copy these to any static host: `index.html`, `icon.svg`, `src/`, `fonts/`, `data/`. All paths are relative, so a subfolder works. Nothing is sent anywhere: progress stays in the browser's `localStorage`.

## How it plays

- **Rounds:** up to six, three traits each. Everyone sees the same traits in the same round, whatever they picked.
- **Score:** 100 at 1%, minus 50 for each doubling or halving away. So 2% and 0.5% both score 50. Distance is measured by ratio because 0.5% is as wrong as 2%.
- **What you see:** the exact share after every pick. The skill is in judging what the *next* trait will do to this particular group.
- **The end:** you stop, you go under 1%, or the rounds run out. The result shows how each trait was linked to your group, what one more pick would have done, and the closest possible route.

## How puzzles are made

`pipeline/generate.py` does this ahead of time, with a fixed seed. Puzzle No. 1 is 28 December 2026. `data/` holds 1,461 dailies (four years) and 400 practice puzzles. After the last daily the list starts again.

1. **Draw** six rounds of three traits. Traits are grouped in families (age, place, job, commute and so on), and a family never appears in two rounds, so you are not offered Texas after picking Florida. Opening rounds use broad traits. The narrow ones that can wreck a good position come later.
2. **Judge** each draw by working out every possible path and letting simulated players loose on it. A puzzle is kept only if:
   - some ending scores 98 or more, and at least two different openings can reach 95;
   - players who just multiply the printed national shares average 52 or less;
   - someone who understands how the traits are linked, with realistic error, averages at least 62, at least 18 more than the multipliers and at least 25 more than random play;
   - few picks keep nearly nobody or nearly everybody.
3. **Recompute** the survivors on every survey record and judge them again.
4. **Schedule** them so the same trait does not come back within a couple of days or turn up too often.

`npm test` repeats the important checks on every shipped puzzle with its own separate players.

## Data

**Source:** U.S. Census Bureau, 2024 American Community Survey (ACS) 1-year Public Use Microdata Sample (PUMS), person and housing files, released December 2025. It was the newest 1-year file available when this was built. As a work of the U.S. government it is not subject to copyright in the United States (17 U.S.C. § 105).

This product uses Census Bureau data but is not endorsed or certified by the Census Bureau.

**Population:** everyone living in the 50 states and Washington, D.C. in 2024, including children and people in group quarters: 340,110,990 people, from 3,422,888 records. Puerto Rico is not included.

**Method:** a share is the sum of person weights (`PWGTP`) for people with every trait, divided by the total. Dollar amounts are adjusted with `ADJINC`. Trait definitions are in `pipeline/traits.py`.

**Accuracy:** the microdata control totals match the Census Bureau's published ones exactly, and 28 trait shares were compared with separately published ACS tables. The largest relative gap is under 0.5%. See [docs/data-checks.md](docs/data-checks.md). Margins of error were worked out with the 80 replicate weights: for groups near 1% the 90% margin is about 1 to 2% of the figure, or up to 0.02 points.

**Small groups:** a group with fewer than 500 records gets no figure. The game shows `<0.03%` and scores it 0.

**What ships:** shares of groups on a possible path, trait names and national shares. No survey records. Do not commit the raw or working files; `.gitignore` covers them.

**Left out on purpose:** race, ethnicity, ancestry, religion, disability, citizenship, immigration, language, public assistance and same-sex couple status.

### Rebuild the data

Needs Python 3.11+ with NumPy and pandas, about 8 GB of memory and 5 GB of disk. The puzzle step takes about ten minutes on four cores.

```sh
W=/path/outside/the/repo
pipeline/fetch.sh $W                              # about 900 MB
python3 pipeline/extract.py $W/raw $W/df.pkl
python3 pipeline/replicates.py $W/raw $W/rep.npy
python3 pipeline/masks.py $W                      # prints every trait with its share
python3 pipeline/validate.py $W $W/pub docs/data-checks.md
python3 pipeline/generate.py $W data
```

Rebuilding with other data or settings changes every daily, past ones included. To move to a new survey year, update the year in `fetch.sh`, `validate.py`, `generate.py` and the text in `index.html`.

## Other material

[Instrument Sans](https://github.com/Instrument/instrument-sans), under the SIL Open Font License 1.1 (`fonts/OFL.txt`).
