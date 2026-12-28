"""Draw, judge and schedule the puzzles.

usage: python3 pipeline/generate.py WORK_DIR OUT_DIR [N_DAILY] [N_PRACTICE]

1. Draw random slates: six rounds of three traits, no trait family in two rounds.
2. Judge each on a one-in-ten sample of the survey, with the simulated players.
3. Recompute the survivors on every record and judge them again.
4. Schedule them so that traits do not come back within a few days.
Everything is seeded, so the same inputs give the same files.
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
import sys, json, time, numpy as np
from multiprocessing import Pool
from engine import *

R, SEED, CHUNK = 6, 20261228, 60
# People have livelier intuitions about jobs, ages and places than about heating fuel.
FAM_WEIGHT = {"age": 3, "place": 4, "job": 6, "educ": 2, "field": 2, "marital": 1.6, "commute": 1.6, "hours": 1.5, "employer": 1.3,
    "school": 1.6, "income": 1.3, "ctime": 1.4, "leave": 1.4, "building": 1.2, "sex": 0.5, "tenure": 0.35, "power": 0.25, "heat": 0.35,
    "devices": 0.35, "lot": 0.45, "birth": 0.4, "invest": 0.4, "insure": 0.7, "status": 0.7, "vehicles": 0.7, "hincome": 0.8, "service": 0.5}
# Narrowest trait allowed in each round. Openings are broad, so a game takes several
# picks; the deep cuts that can ruin a good position arrive late.
FLOOR = [0.18, 0.12, 0.08, 0.04, 0.02, 0.02]
D = None

def setup(work, sub):
    global D, P, F, FI, W0
    D = Data(work, sub); P = D.p
    F, FI = np.unique([t["fam"] for t in D.traits], return_inverse=True)
    W0 = (np.array([FAM_WEIGHT.get(f, 1) for f in F], float) / np.bincount(FI))[FI]  # a family's weight, split among its traits

# Each round offers a deep cut and a shallow one, and no two traits of a size.
def three(rng, weight, tries=48):
    "Many weighted draws of three different traits at once (Gumbel top-k)."
    with np.errstate(divide="ignore"): keys = np.log(weight) + rng.gumbel(size=(tries, len(weight)))
    return np.argsort(-keys, axis=1)[:, :3]

def draw(rng, tw):
    "tw: how readily each trait is drawn. Traits that turn up too often are drawn less."
    while True:
        used, slates = np.zeros(len(P), bool), []
        for r in range(R):
            for _ in range(8):
                w = np.where(used | (P < FLOOR[r]), 0.0, W0 * tw)
                same = rng.random() < (0.12 if r == 0 else 0.25)
                if same:  # one-family round, such as three states
                    fw = np.bincount(FI, w); w = w * (FI == rng.choice(len(F), p=fw / fw.sum()))
                    if (w > 0).sum() < 3: continue
                c = three(rng, w); f = FI[c]; q = np.sort(P[c], axis=1)
                ok = (q[:, 2] >= 0.25) & (q[:, 0] <= 0.35) & (q[:, 1] / q[:, 0] > 1.15) & (q[:, 2] / q[:, 1] > 1.15)
                if not same: ok &= (f[:, 0] != f[:, 1]) & (f[:, 0] != f[:, 2]) & (f[:, 1] != f[:, 2])
                if ok.any(): break
            else: break
            c = c[int(ok.argmax())]; used |= np.isin(FI, FI[c]); slates.append([int(x) for x in c])
        if len(slates) == R: return slates

def judge(slates, tab, V, rng, n=12):
    "Return quality figures, or None if a cheap test already fails."
    m = lambda kind, sg=0.5, k=n: float(np.mean([score(play(tab, P, slates, V, kind, sg, rng)[1]) for _ in range(k)]))
    # Several multiplying players, each a little different, so that no single habit is
    # what fails. Four first, because most draws are turned down here.
    if m("naive", 0.3, 4) > 62: return None
    naive = m("naive", 0.3, 2 * n)
    if naive > 52: return None
    keep = []
    N = nodes(tab)
    for r in range(R):
        i = 0
        for s in N[r][1]:
            if s < TARGET: continue
            keep += [k / s for k in N[r + 1][1][i:i + 3]]; i += 3
    keep = np.array(keep)
    if (keep < 0.01).mean() > 0.10 or (keep > 0.97).mean() > 0.04: return None
    allshares = np.concatenate([S for _, S in N[1:]]); sc = score(allshares)
    if sc.max() < 98 or (sc >= 95).sum() < 3: return None
    # Skill must start with the first pick: more than one opening leads somewhere good.
    good = {p[0] for (Ps, S) in N[1:] for p, s in zip(Ps, S) if score(s) >= 95}
    if len(good) < 2: return None
    rand = m("random", k=2 * n)
    if rand > 40: return None
    inf = m("informed")
    if inf < 62 or inf < rand + 25 or inf < naive + 18: return None
    exp = m("informed", 0.2)
    if exp < 72: return None
    return dict(naive=round(naive, 1), random=round(rand, 1), informed=round(inf, 1), expert=round(exp, 1), best=int(sc.max()), excellent=int((sc >= 95).sum()))

def screen(a):
    i, V, tw = a; rng = np.random.default_rng([SEED, i]); out = []
    for _ in range(50):
        s = draw(rng, tw); t = D.tables(s)
        if judge(s, t, V, rng, 8): out.append(s)
    return out

def final(a):
    i, slates, V = a; rng = np.random.default_rng([SEED, 1, i])
    tab, cnt = D.tables(slates, True)
    code = quantise(tab, cnt); q = judge(slates, dequantise(code), V, rng, 20)
    if not q: return None
    codes, prev = [], [()]
    for r in range(R):
        nxt = [p + (k,) for p in prev for k in range(OPTS)]
        cs = [int(code[p + (3,) * (R - r - 1)]) for p in nxt]; codes += cs
        prev = [p for p, c in zip(nxt, cs) if dequantise(np.array(c)) >= TARGET]
    return dict(s=slates, t=text(codes), q=q)

if __name__ == "__main__":
    work, out = sys.argv[1:3]; nd, npr = [int(x) for x in (sys.argv[3:5] or (1461, 400))]
    t0 = time.time(); setup(work, 10); rng = np.random.default_rng(SEED)
    V = learn([(s, D.tables(s)) for s in (draw(rng, np.ones(len(P))) for _ in range(50))], P, R, rng)
    need = int((nd + npr) * 1.65); cands, b, tw = [], 0, np.ones(len(P))
    with Pool(4, setup, (work, 10)) as pool:
        while len(cands) < need:
            for c in pool.map(screen, [(i, V, tw) for i in range(b, b + 40)], chunksize=1): cands += c
            seen = np.bincount(np.array(cands).ravel(), minlength=len(P)) if cands else np.zeros(len(P))
            tw = np.clip((seen + 5) / (seen.mean() + 5), 0.5, 6) ** -0.8
            b += 40; print(f"{b*50} drawn, {len(cands)} kept, {time.time()-t0:.0f}s", flush=True)
    with Pool(4, setup, (work, None)) as pool:
        done = [x for x in pool.map(final, [(i, s, V) for i, s in enumerate(cands)], chunksize=8) if x]
    print(f"{len(done)} pass on full data, {time.time()-t0:.0f}s", flush=True)
    assert len(done) >= nd + npr, "not enough puzzles: raise the margin"
    # Schedule: take the puzzle whose traits were seen longest ago and least often.
    TR = np.array([[t for sl in x["s"] for t in sl] for x in done]); free = np.ones(len(done), bool)
    last, uses, order = np.full(len(P), -99.0), np.zeros(len(P)), []
    for day in range(nd + npr):
        pen = 10 / (day - last) ** 2 + 400 * (uses / (day + 10)) ** 2
        c = pen[TR].sum(1); c[~free] = np.inf; k = int(c.argmin())
        free[k] = False; order.append(done[k]); last[TR[k]] = day; uses[TR[k]] += 1
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith(".json"): os.remove(f"{out}/{f}")
    for kind, L in (("d", order[:nd]), ("p", order[nd:])):
        for c in range(0, len(L), CHUNK):
            json.dump([dict(s=x["s"], t=x["t"]) for x in L[c:c + CHUNK]], open(f"{out}/{kind}{c // CHUNK}.json", "w"), separators=(",", ":"))
    json.dump(dict(source="U.S. Census Bureau, 2024 American Community Survey 1-year PUMS", population=int(np.load(f"{work}/w.npy").sum()),
        rounds=R, daily=nd, practice=npr, chunk=CHUNK, minRecords=MIN_RECORDS,
        traits=[[t["id"], t["label"], float(f"{t['share']:.5g}")] for t in D.traits]), open(f"{out}/meta.json", "w"), ensure_ascii=False, indent=0)
    json.dump([x["q"] for x in order], open(f"{work}/quality.json", "w"))
    Q = {k: np.mean([x["q"][k] for x in order]).round(1) for k in order[0]["q"]}
    print("averages", Q, f"{time.time()-t0:.0f}s"); print("trait uses", int(uses.min()), int(uses.max()), "median", int(np.median(uses)))
