"""24 - Étude 2 : compare l'audit calculé par le cube (MDX, script 23) à celui de Python, cellule par cellule.

Usage : python 24_comparer_mdx_python.py <dossier des résultats de etude.py> [audit_mdx.csv]
Python part du fichier IBM d'origine et des scores de etude.py (oof_ibm_r0.npz), sans passer par l'entrepôt :
les deux chaînes sont indépendantes. Écrit data/audit_mdx_vs_python.csv et affiche l'écart maximal de N, O, E, V et z.
Les scores chargés dans l'entrepôt sont arrondis à 9 décimales (script 17) : l'écart attendu est de l'ordre de 1e-7.
"""
import os, sys
import numpy as np, pandas as pd
from sklearn.model_selection import StratifiedKFold

RAC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
run = sys.argv[1]; mdx = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAC, "data", "audit_mdx.csv")
d = pd.read_csv(os.path.join(RAC, "data", "WA_Fn-UseC_-HR-Employee-Attrition.csv")); y = (d.Attrition == "Yes").astype(int).values
z = np.load(os.path.join(run, "oof_ibm_r0.npz")); assert (z["y"] == y).all()
pli = np.zeros(len(y), dtype=int); b1 = np.zeros(len(y))
for k, (tr, te) in enumerate(StratifiedKFold(5, shuffle=True, random_state=0).split(np.zeros(len(y)), y)):
    pli[te] = k
    b1[te] = d.Department.iloc[te].map(pd.Series(y[tr]).groupby(d.Department.values[tr]).mean()).values
POL = {"LR brute": z["LR-lin|none"], "Platt": z["LR-lin|Platt"], "Isotonique": z["LR-lin|Iso"], "CMC": z["LR-lin|CMC"],
       "MCB": z["LR-lin|MCB"], "LR-cat": z["LR-cat|none"], "GBM": z["GBM|none"], "B1 MDX": b1}
NIV = {"Total": [], "Niveau": ["JobLevel"], "Departement": ["Department"], "HeuresSup": ["OverTime"], "Deplacement": ["BusinessTravel"],
       "DepartementxHeuresSup": ["Department", "OverTime"], "NiveauxHeuresSup": ["JobLevel", "OverTime"]}
rows = []
for nv, cols in NIV.items():
    cell = d[cols].astype(str).agg("|".join, axis=1) if cols else pd.Series("Total", index=d.index)
    for pol, p in POL.items():
        t = pd.DataFrame({"cellule": cell.values, "pli": pli, "N": 1, "O": y, "E": p, "V": p * (1 - p)})
        g = t.groupby(["cellule", "pli"], as_index=False).sum(); g["niveau"] = nv; g["politique"] = pol; rows.append(g)
py = pd.concat(rows)
m = pd.read_csv(mdx, dtype={"cellule": str}).merge(py, on=["niveau", "cellule", "politique", "pli"], how="outer", suffixes=("_mdx", "_py"), indicator=True)
assert (m["_merge"] == "both").all(), m[m["_merge"] != "both"].head()
for c in "NOEV":
    m["d" + c] = (m[c + "_mdx"] - m[c + "_py"]).abs()
m["z_mdx"] = (m.O_mdx - m.E_mdx) / np.sqrt(m.V_mdx); m["z_py"] = (m.O_py - m.E_py) / np.sqrt(m.V_py); m["dz"] = (m.z_mdx - m.z_py).abs()
m.drop(columns="_merge").to_csv(os.path.join(RAC, "data", "audit_mdx_vs_python.csv"), index=False, lineterminator="\n")
print(f"{len(m)} cellules (niveau x cellule x politique x pli) comparées, {m.niveau.nunique()} niveaux, {m.politique.nunique()} politiques")
print("écart maximal :", {c: float(m["d" + c].max()) for c in ["N", "O", "E", "V", "z"]})
assert m.dN.max() == 0 and m.dO.max() == 0 and m.dE.max() < 1e-6 and m.dV.max() < 1e-6 and m.dz.max() < 1e-6
print("OK : le cube (MDX) et Python donnent les mêmes N, O, E, V et z")
