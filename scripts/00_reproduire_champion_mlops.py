"""Reproduit le champion MLOps (LR C=1, sans poids, seuil 0,5) a partir de dataset.yaml,
sans importer le code du depot MLOps (lecture seule). Sortie : scores des 1470 employes."""
import hashlib, json, sys, csv
from datetime import datetime
import numpy as np, pandas as pd, yaml, sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

csv_path, ds_yaml, out = sys.argv[1], sys.argv[2], sys.argv[3]
ds = yaml.safe_load(open(ds_yaml, encoding="utf-8"))
sha = hashlib.sha256(open(csv_path, "rb").read()).hexdigest()
assert sha == ds["source"]["sha256"], "SHA-256 different de dataset.yaml"
num, cat = ds["features"]["numeric"], ds["features"]["categorical"]
sens = [s["column"] for s in ds["sensitive"]]
df = pd.read_csv(csv_path, encoding="utf-8-sig")
y = (df[ds["target"]["column"]].astype(str) == ds["target"]["positive_class"]).astype(int)
cols = ["EmployeeNumber", *num, *cat, ds["target"]["column"], *sens]
d = df[cols]
tr, te = train_test_split(d, test_size=ds["split"]["test_size"], random_state=ds["split"]["random_state"], stratify=y)
print("train", len(tr), "test", len(te), "Yes test", int(y.loc[te.index].sum()))
pre = ColumnTransformer([
    ("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), num),
    ("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                      ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), cat)])
def X(f):
    x = f[[*num, *cat]].copy(); x[num] = x[num].astype("float64"); return x
m = Pipeline([("preprocess", pre), ("model", LogisticRegression(C=1.0, class_weight=None, max_iter=1000, random_state=42))])
m.fit(X(tr), y.loc[tr.index])
p_te = m.predict_proba(X(te))[:, 1]
auc = roc_auc_score(y.loc[te.index], p_te)
print("ROC AUC test = %.10f (champion v7 publie : 0.8368507193)" % auc)
print("Brier test = %.4f | sklearn %s" % (brier_score_loss(y.loc[te.index], p_te), sklearn.__version__))
p = m.predict_proba(X(d))[:, 1]
res = pd.DataFrame({"EmployeeNumber": d.EmployeeNumber.values, "ProbBrute": p, "ProbCalibree": p,
                    "Jeu": np.where(d.index.isin(te.index), "Test", "Apprentissage"), "Attrition": y.values,
                    "Department": d.Department.values})
res["ScoreOrigine"] = np.where(res.Jeu == "Test", "FINAL", "INSAMPLE")
res[["EmployeeNumber", "ProbBrute", "ProbCalibree", "ScoreOrigine"]].to_csv(out + "/scores.csv", index=False)
res[["EmployeeNumber", "Jeu"]].to_csv(out + "/split.csv", index=False)
chk = res.groupby(["Jeu", "Department"]).agg(N=("Attrition", "size"), O=("Attrition", "sum"), E=("ProbCalibree", "sum")).round(3)
chk.to_csv(out + "/controle_python_N_O_E.csv"); print(chk)
json.dump({"algorithme": "LogisticRegression (champion MLOps v7, reproduit)", "calibration": "aucune",
  "parametres": {"C": 1.0, "class_weight": None, "max_iter": 1000, "random_state": 42, "split": "80/20 stratifie, graine 42", "seuil_decision": 0.5},
  "graine": 42, "versions": {"scikit-learn": sklearn.__version__, "pandas": pd.__version__, "origine": "reproduction locale depuis dataset.yaml du depot syrinemrf/mlops-cours-2026 (HEAD 3f5c357)", "mlflow_alias": "champion=v7 (journal MLOps)"},
  "fichier_donnees": csv_path, "statut": "provisoire"}, open(out + "/run.json", "w"), ensure_ascii=False, indent=1)
