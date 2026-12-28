"""Read the raw PUMS zips and keep only the columns the traits need, as numeric arrays.

usage: python3 -I pipeline/extract.py RAW_DIR OUT.pkl
RAW_DIR holds csv_pus.zip and csv_hus.zip (see pipeline/fetch.sh). The output is a
working file for the later steps. It is microdata, so it never goes in the repository.
"""
import sys, zipfile
import numpy as np, pandas as pd

P = """SERIALNO STATE PWGTP AGEP SEX MAR MARHT MARHM SCH SCHG SCHL FOD1P FOD2P ESR COW OCCP INDP
WKHP WKWN JWTRNS JWRIP JWMNP JWDP PINCP WAGP SSP RETP INTP SEMP ADJINC MIL MIG MIGSP POBP RELSHIPP
HINS1 HINS2 HINS3 HINS5""".split()
H = """SERIALNO TYPEHUGQ NP ACR BDSP BLD TEN VEH HFL YRBLT MV VALP RNTP HINCP ELEP
HUPAC R65 MULTG HHT2 PARTNER LAPTOP TABLET RMSP CONP""".split()

def read(path, cols):
    parts = []
    with zipfile.ZipFile(path) as z:
        for name in sorted(n for n in z.namelist() if n.endswith(".csv")):
            with z.open(name) as f:
                for c in pd.read_csv(f, usecols=cols, dtype={"SERIALNO": str}, chunksize=400_000, low_memory=False):
                    for k in c.columns:
                        if k != "SERIALNO":
                            c[k] = pd.to_numeric(c[k], errors="coerce").astype("float32")
                    parts.append(c)
            print("read", name, flush=True)
    return pd.concat(parts, ignore_index=True)

if __name__ == "__main__":
    raw, out = sys.argv[1:3]
    hus = read(f"{raw}/csv_hus.zip", H)
    pus = read(f"{raw}/csv_pus.zip", P)
    df = pus.merge(hus, on="SERIALNO", how="left", validate="m:1")
    assert len(df) == len(pus) and df.TYPEHUGQ.notna().all()
    # Serial numbers only matter for the join above.
    df["HH"] = pd.factorize(df.pop("SERIALNO"))[0].astype("int32")
    df.to_pickle(out)
    print(len(df), "records; weighted population", int(df.PWGTP.astype("int64").sum()))
