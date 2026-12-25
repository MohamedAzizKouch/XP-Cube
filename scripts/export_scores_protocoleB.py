"""Exporte les scores du modele du protocole B pour le cube (meme format que data/scores_70_30.csv).
Modele : regression logistique standardisee, 49 variables (encodage de Jia), C=0,1, L2, sans traitement du desequilibre ;
ProbCalibree = sigmoide (CalibratedClassifierCV, 5 plis). Apprentissage -> INSAMPLE, test -> FINAL.
Usage : python export_scores_protocoleB.py <csv_IBM> <protocoleB_final.json> <sortie.csv>"""
import sys, json, hashlib, numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.pipeline import make_pipeline
csv, jf, out = sys.argv[1:4]
prm = json.load(open(jf))["choix"]["params"]
raw = pd.read_csv(csv); y = (raw.Attrition == "Yes").astype(int)
X = raw.drop(columns=["Attrition", "EmployeeCount", "StandardHours", "Over18", "EmployeeNumber"])
X["Gender"] = (X["Gender"] == "Male").astype(int); X["OverTime"] = (X["OverTime"] == "Yes").astype(int)
X = pd.get_dummies(X, columns=["BusinessTravel", "Department", "EducationField", "JobRole", "MaritalStatus"], dtype=int)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=42)
mk = lambda: make_pipeline(StandardScaler(), LogisticRegression(solver="liblinear", max_iter=1000, random_state=42, C=prm["m__C"], penalty=prm["m__penalty"]))
m = mk().fit(Xtr, ytr); c = CalibratedClassifierCV(mk(), method="sigmoid", cv=5).fit(Xtr, ytr)
d = pd.DataFrame({"EmployeeNumber": raw.EmployeeNumber, "ScoreOrigine": np.where(raw.index.isin(Xte.index), "FINAL", "INSAMPLE"),
                  "ProbBrute": m.predict_proba(X)[:, 1], "ProbCalibree": c.predict_proba(X)[:, 1]}).sort_values("EmployeeNumber")
assert len(d) == 1470 and (d.ScoreOrigine == "FINAL").sum() == 441
d.to_csv(out, index=False, float_format="%.10f", lineterminator="\n")
t = d[d.ScoreOrigine == "FINAL"]; print("E brut", t.ProbBrute.sum().round(2), "E cal", t.ProbCalibree.sum().round(2), "(attendu 76,17 et 68,30)")
print("sha256 csv IBM", hashlib.sha256(open(csv, "rb").read()).hexdigest())
