"""Shares for every path through a puzzle, and simulated players to judge it."""
import json, numpy as np

TARGET, OPTS = 0.01, 3
SEL = np.array([[(k >> i) & 1 for k in range(8)] for i in range(3)] + [[1] * 8], dtype="float64")  # 3 options + "not used yet"

def score(s):
    "100 at 1%, minus 50 points for each doubling or halving away. Same rule as src/core.js."
    s = np.maximum(np.asarray(s, dtype="float64"), 1e-9)
    return np.maximum(0, np.floor(100 - 50 * np.abs(np.log2(s / TARGET)) + 0.5))

class Data:
    def __init__(self, work, sub=None):
        self.traits = json.load(open(f"{work}/traits.json"))
        M, w = np.load(f"{work}/masks.npy"), np.load(f"{work}/w.npy")
        if sub: M, w = M[sub // 2::sub], w[sub // 2::sub]
        self.cols = np.ascontiguousarray(M.T).astype(np.uint8)
        self.w, self.total, self.p = w, w.sum(), np.array([t["share"] for t in self.traits])
    def tables(self, slates, counts=False):
        """Weighted share (and record count) for every choice of option-or-none per round.
        Result has one axis per round; index 3 means no trait from that round."""
        R = len(slates); key = np.zeros(len(self.w), dtype=np.int32)
        for t in reversed([t for s in slates for t in s]):
            np.left_shift(key, 1, out=key); np.bitwise_or(key, self.cols[t], out=key)
        # Round 0 is the lowest three bits, so it is the last axis: transpose to put it first.
        def roll(h):
            h = h.reshape((8,) * R).transpose()
            for ax in range(R): h = np.moveaxis(np.tensordot(SEL, h, axes=(1, ax)), 0, ax)
            return h
        s = roll(np.bincount(key, self.w, 8 ** R)) / self.total
        return (s, np.rint(roll(np.bincount(key, minlength=8 ** R).astype("float64")))) if counts else s

def nodes(tab):
    "All reachable states by round: list of (paths, shares). A group under 1% is final."
    R = tab.ndim; out = [([()], np.array([1.0]))]
    for r in range(R):
        P, S = out[-1]; NP, NS = [], []
        for p, s in zip(P, S):
            if s < TARGET: continue  # the game ends here
            for i in range(OPTS):
                q = p + (i,); NP.append(q); NS.append(tab[q + (3,) * (R - r - 1)])
        out.append((NP, np.array(NS)))
    return out

# --- compact storage: two characters per share, on a log scale from 0.001% to 100% -----
AB = "".join(chr(c) for c in range(35, 127) if chr(c) not in "\\"); BASE = len(AB); TOP = BASE * BASE - 1
MIN_RECORDS = 500  # a group resting on fewer survey records is never given a figure

def quantise(tab, cnt):
    "Integer codes; 0 means too few records to report."
    c = np.rint(1 + (np.log10(np.maximum(tab, 1e-5)) + 5) / 5 * (TOP - 1)).astype(int)
    return np.where(cnt < MIN_RECORDS, 0, c)
def dequantise(c): return np.where(c == 0, 0.0, 10.0 ** ((c - 1) / (TOP - 1) * 5 - 5))
def text(codes): return "".join(AB[c // BASE] + AB[c % BASE] for c in codes)

# --- simulated players -------------------------------------------------------------
class Value:
    """What a group of share s is worth with k rounds left, learned from play over many
    puzzles. Players do not know the later rounds, so they can only use this average."""
    def __init__(self, R):
        self.x = np.linspace(-2, 0, 41); self.v = np.tile(score(10 ** self.x), (R + 1, 1))
    def __call__(self, s, k):
        s = np.asarray(s, dtype="float64")
        return np.where(s < TARGET, score(s), np.interp(np.log10(np.maximum(s, 1e-9)), self.x, self.v[k]))

GRID = np.array([-1.28, -0.52, 0, 0.52, 1.28])
def sig(x): return 1 / (1 + np.exp(-x))
def logit(p): p = np.clip(p, 1e-6, 1 - 1e-6); return np.log(p / (1 - p))

def play(tab, p_nat, slates, V, kind, sigma=0.5, rng=None, start=()):
    """One game. kind: 'random' (coin flips, including when to stop), 'steady' (random
    picks, sensible stopping), 'naive' (multiplies the national shares), 'informed' (knows
    how the traits are linked). sigma is the error in each guess, in log-odds."""
    R = tab.ndim; path = start; s = tab[path + (3,) * (R - len(path))]
    while len(path) < R and s >= TARGET:
        r = len(path); left = R - r - 1; kids = np.array([tab[path + (i,) + (3,) * left] for i in range(OPTS)])
        if kind == "random":
            a = rng.integers(0, OPTS + (r > 0))
            if a == OPTS: break
        else:
            belief = kids / s if kind == "informed" else p_nat[slates[r]]
            est = sig(logit(belief)[:, None] + rng.normal(0, sigma, OPTS)[:, None] + GRID * max(sigma, 0.2))
            ev = V(s * est, left).mean(1)
            if r and score(s) >= ev.max(): break
            a = rng.integers(0, OPTS) if kind == "steady" else int(ev.argmax())
        path += (int(a),); s = kids[int(a)]
    return path, float(s)

def learn(puzzles, p_nat, R, rng, rounds=3, sigma=0.5):
    "Fit Value by letting informed players play on from every reachable state."
    V = Value(R)
    for _ in range(rounds):
        acc = [([], []) for _ in range(R + 1)]
        for slates, tab in puzzles:
            for r, (P, S) in enumerate(nodes(tab)):
                if r == R: continue
                for j in rng.permutation(len(P))[:12]:
                    if S[j] >= TARGET:
                        _, e = play(tab, p_nat, slates, V, "informed", sigma, rng, P[j])
                        acc[R - r][0].append(np.log10(S[j])); acc[R - r][1].append(score(e))
        for k in range(1, R + 1):
            x, y = map(np.array, acc[k])
            if len(x) < 50: continue
            wt = np.exp(-0.5 * ((V.x[:, None] - x) / 0.08) ** 2) + 1e-9
            V.v[k] = np.maximum((wt * y).sum(1) / wt.sum(1), score(10 ** V.x))
    return V
