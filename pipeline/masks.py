"""Turn the working file into a weight vector and a trait matrix.
usage: python3 pipeline/masks.py WORK_DIR   (reads df.pkl, writes masks.npy, w.npy, traits.json)"""
import sys, json, numpy as np, pandas as pd
from traits import build
W = sys.argv[1]
d = pd.read_pickle(f"{W}/df.pkl")
T = build(d); w = d.PWGTP.values.astype("float64"); tot = w.sum()
assert len({t[0] for t in T}) == len(T) and len({t[2] for t in T}) == len(T)
M = np.stack([t[3] for t in T], 1)
np.save(f"{W}/masks.npy", M); np.save(f"{W}/w.npy", w)
out = [dict(id=t[0], fam=t[1], label=t[2], share=float(w[t[3]].sum()/tot), n=int(t[3].sum())) for t in T]
json.dump(out, open(f"{W}/traits.json", "w"), ensure_ascii=False, indent=0)
for t in out: print(f"{t['share']*100:6.2f} {t['n']:8d} {t['id']:12s} {len(t['label']):3d} {t['label']}")
print(len(out), "traits,", len({t['fam'] for t in out}), "families")
