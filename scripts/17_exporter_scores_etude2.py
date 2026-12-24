"""17 - Exporte les scores hors échantillon de l'étude 2 (IBM, répétition 0) pour le script SQL 15.

Usage : python 17_exporter_scores_etude2.py <dossier des résultats de etude.py> [sortie]
Sortie : EmployeeNumber,PolitiqueKey,Pli,Prob (8 politiques x 1 470 employés ; Pli = pli de test qui a produit le score), dans l'ordre du fichier source.
Chaque score vient d'un modèle (et d'une recalibration) qui n'a pas vu l'employé : origine OOF.
"""
import sys, os, hashlib
import numpy as np, pandas as pd
from sklearn.model_selection import StratifiedKFold

SRC = "C:/XP-Cube/data/WA_Fn-UseC_-HR-Employee-Attrition.csv"
run = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else "C:/XP-Cube/data/scores_etude2.csv"
assert hashlib.sha256(open(SRC, "rb").read()).hexdigest().startswith("a5c31e38")
d = pd.read_csv(SRC); y = (d.Attrition == "Yes").astype(int).values
z = np.load(os.path.join(run, "oof_ibm_r0.npz"))
assert (z["y"] == y).all(), "ordre des employés différent de etude.py"
POL = {1: "LR-lin|none", 2: "LR-lin|Platt", 3: "LR-lin|Iso", 4: "LR-lin|CMC", 5: "LR-lin|MCB", 6: "LR-cat|none", 7: "GBM|none"}
# 8 = B1 « MDX » : taux de départ du département sur le pli d'entraînement (mêmes plis que la répétition 0)
b1 = np.zeros(len(y)); pli = np.zeros(len(y), dtype=int)
for k, (tr, te) in enumerate(StratifiedKFold(5, shuffle=True, random_state=0).split(np.zeros(len(y)), y)):
    pli[te] = k
    b1[te] = d.Department.iloc[te].map(pd.Series(y[tr]).groupby(d.Department.values[tr]).mean()).values
if "folds" in z: assert (z["folds"] == pli).all(), "plis différents de etude.py"
rows = [pd.DataFrame({"EmployeeNumber": d.EmployeeNumber, "PolitiqueKey": k, "Pli": pli, "Prob": z[v]}) for k, v in POL.items()]
rows.append(pd.DataFrame({"EmployeeNumber": d.EmployeeNumber, "PolitiqueKey": 8, "Pli": pli, "Prob": b1}))
s = pd.concat(rows); assert s.Prob.between(0, 1).all() and not s.duplicated(["EmployeeNumber", "PolitiqueKey"]).any()
s.to_csv(out, index=False, float_format="%.9f", lineterminator="\n")
print(out, len(s), "lignes"); print(s.groupby("PolitiqueKey").Prob.agg(["size", "sum"]).round(2).to_string())
