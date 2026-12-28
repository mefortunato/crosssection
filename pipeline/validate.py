"""Compare trait shares computed from the microdata with separately published 2024 ACS
1-year tables. The published tables use the full sample; the microdata is a subsample of
it, so small differences are expected.

usage: python3 pipeline/validate.py WORK_DIR PUBLISHED_DIR OUT.md
PUBLISHED_DIR holds the table-based summary files (see pipeline/fetch.sh).
"""
import sys, json, math, numpy as np, pandas as pd
W, PUB, OUT = sys.argv[1:4]
M = np.load(f"{W}/masks.npy"); w = np.load(f"{W}/w.npy"); rep = np.load(f"{W}/rep.npy", mmap_mode="r")
ids = {t["id"]: i for i, t in enumerate(json.load(open(f"{W}/traits.json")))}
d = pd.read_pickle(f"{W}/df.pkl"); age = d.AGEP.values
m = lambda k: M[:, ids[k]]

def est(table, cells):
    "Sum of published cells with the 90% margin of error of the sum."
    with open(f"{PUB}/{table.lower()}.dat") as f:
        head = f.readline().strip().split("|")
        row = next(l for l in f if l.startswith("0100000US|")).strip().split("|")
    r = dict(zip(head, row)); g = lambda c, k: float(r[f"{table}_{k}{c:03d}"])
    return sum(g(c, "E") for c in cells), math.sqrt(sum(max(g(c, "M"), 0) ** 2 for c in cells))

civ = ~np.isin(d.ESR.values, (4, 5)); inst = d.RELSHIPP.values == 37
ba25 = age >= 25; fod = d.FOD1P.values
C = [ # description, microdata group, table, cells
 ("Usually works from home", m("com_home"), "B08301", [21]),
 ("Drives to work alone", m("com_solo"), "B08301", [3]),
 ("Carpools to work", m("com_pool"), "B08301", [4]),
 ("Commutes an hour or more", m("com_60"), "B08303", [12, 13]),
 ("Commutes under 10 minutes", m("com_10"), "B08303", [2, 3]),
 ("Leaves for work midnight to 6 a.m.", m("dep_6"), "B08302", [2, 3, 4]),
 ("Leaves for work 7 to 8 a.m.", m("dep_7"), "B08302", [7, 8]),
 ("Leaves for work noon to midnight", m("dep_12"), "B08302", [14, 15]),
 ("In a home someone there owns", m("ten_own"), "B25008", [2]),
 ("In a mobile home", m("bld_mob"), "B25033", [6, 12]),
 ("Bachelor’s or higher, 25+", m("ed_ba") & ba25, "B15003", [22, 23, 24, 25]),
 ("Master’s highest, 25+", m("ed_ma") & ba25, "B15003", [23]),
 ("High school only, 25+", m("ed_hs") & ba25, "B15003", [17, 18]),
 ("Business degree (first major), 25+", (fod >= 6200) & (fod <= 6299) & ba25, "B15011", [6, 12, 18, 25, 31, 37]),
 ("Divorced", m("mar_div"), "B12001", [10, 19]),
 ("Widowed", m("mar_wid"), "B12001", [9, 18]),
 ("Never married, 15+", m("mar_nev"), "B12001", [3, 12]),
 ("Married two or more times", m("mar_twice"), "B12505", [6, 7, 12, 13]),
 ("Past active duty, 18+", m("vet") & (age >= 18), "B21001", [2]),
 ("Enrolled in school or college", m("sch_any"), "B14001", [2]),
 ("Enrolled in college or graduate school", m("sch_col"), "B14001", [8, 9]),
 ("Lived in a different state a year ago", m("mig_st"), "B07003", [13]),
 ("Born in state of residence", m("born_here"), "B05002", [3]),
 ("Manager (civilian)", m("job_mgr") & civ, "C24010", [5, 41]),
 ("Sales job", m("job_sale") & civ, "C24010", [28, 64]),
 ("Construction or extraction job", m("job_con") & civ, "C24010", [32, 68]),
 ("Medicare (civilian, noninstitutional)", m("ins_care") & civ & ~inst, "B27006", [4,7,10,13,16,19,22,25,28,32,35,38,41,44,47,50,53,56]),
 ("Aged 65 or older", m("age_65p"), "B01001", list(range(20, 26)) + list(range(44, 50))),
]
pop = w.sum(); rows = []
for name, g, tab, cells in C:
    e = w[g].sum(); se = math.sqrt(4 / 80 * ((rep[g].sum(0, dtype="float64") - e) ** 2).sum())
    p, moe = est(tab, cells)
    rows.append((name, tab, 100 * e / pop, 100 * p / pop, 100 * (e / p - 1), (e - p) / math.sqrt(se**2 + (moe / 1.645) ** 2 + 1)))

# Control totals the Census Bureau publishes so that users can check their microdata work.
u = pd.read_csv(f"{PUB}/pums_estimates_24.csv"); u = u[u.STATE == "US"].set_index("CHARACTERISTIC").PUMS_EST_24.astype(float)
exact = [("Total population", w.sum()), ("Total females (SEX=2)", w[m("sex_f")].sum()),
         ("Age 25-34", w[m("age_25_34")].sum()), ("Age 35-44", w[m("age_35_44")].sum()), ("Age 0-4", w[m("age_u5")].sum())]
with open(OUT, "w") as f:
    f.write("# Data checks\n\nWritten by `pipeline/validate.py`. Source: 2024 ACS 1-year PUMS against published 2024 ACS 1-year figures.\n\n")
    f.write("## Census control totals for the microdata\n\nThese must match exactly.\n\n| Figure | Published | Ours | Match |\n|---|---:|---:|---|\n")
    for k, v in exact: f.write(f"| {k} | {u[k]:,.0f} | {v:,.0f} | {'yes' if u[k] == v else 'NO'} |\n")
    f.write("\n## Trait shares against published tables\n\nShares are of the whole population. The last column is the gap in standard errors, treating the two estimates as independent. They are not, because the microdata is part of the full sample, so this is a rough guide.\n\n| Trait | Table | Published | Ours | Relative gap | Gap in SEs |\n|---|---|---:|---:|---:|---:|\n")
    for n, t, a, b, r, z in rows: f.write(f"| {n} | {t} | {b:.3f}% | {a:.3f}% | {r:+.2f}% | {z:+.1f} |\n")
    f.write(f"\nLargest relative gap: {max(abs(r[4]) for r in rows):.2f}%.\n")
print(open(OUT).read())
