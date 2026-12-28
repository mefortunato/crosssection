"""Extract the 80 replicate person weights, in the same record order as extract.py.
usage: python3 -I pipeline/replicates.py RAW_DIR OUT.npy"""
import sys, zipfile, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
cols = [f"PWGTP{i}" for i in range(1, 81)]
def one(name):
    with zipfile.ZipFile(f"{sys.argv[1]}/csv_pus.zip") as z, z.open(name) as f:
        return np.concatenate([c[cols].values for c in pd.read_csv(f, usecols=cols, dtype="int16", chunksize=400_000)])
with ThreadPoolExecutor(2) as ex:
    np.save(sys.argv[2], np.concatenate(list(ex.map(one, ["psam_pusa.csv", "psam_pusb.csv"]))))
