"""Protocole A : reproduction aussi fidele que possible de Jia (2026), IBM HR Analytics.
Source de la description : article Sci. Rep. 16, 31038 (voir CR3 v3, Tab. 1).
Ce qui n'est PAS precise par Jia (a completer avec le depot Zenodo) est marque  # [NP].
Usage : python protocole_A_jia.py <chemin_csv_IBM> <dossier_sortie>
"""
import sys, json, hashlib, time, platform
import numpy as np, pandas as pd
import sklearn, xgboost, lightgbm, imblearn
from sklearn.model_selection import train_test_split, StratifiedKFold, GridSearchCV
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from imblearn.pipeline import Pipeline
from imblearn.over_sampling import SMOTE
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

csv, out = sys.argv[1], sys.argv[2]
SEED = 42

# Valeurs publiees par Jia (Tab. 3) : ROC-AUC, PR-AUC avec IC95 %, Brier
JIA = {
    "XGBoost": dict(roc=(0.773, 0.716, 0.828), pr=(0.479, 0.368, 0.594), brier=0.119),
    "RandomForest": dict(roc=(0.752, 0.689, 0.811), pr=(0.412, 0.305, 0.524), brier=0.129),
    "LightGBM": dict(roc=(0.741, 0.674, 0.804), pr=(0.427, 0.314, 0.542), brier=0.138),
    "LogReg": dict(roc=(0.803, 0.738, 0.866), pr=(0.573, 0.466, 0.677), brier=0.173),
}

raw = pd.read_csv(csv)
sha = hashlib.sha256(open(csv, "rb").read()).hexdigest()
y = (raw["Attrition"] == "Yes").astype(int)
X = raw.drop(columns=["Attrition", "EmployeeCount", "StandardHours", "Over18", "EmployeeNumber"])
X["Gender"] = (X["Gender"] == "Male").astype(int)       # [NP] sens du codage
X["OverTime"] = (X["OverTime"] == "Yes").astype(int)
nominal = ["BusinessTravel", "Department", "EducationField", "JobRole", "MaritalStatus"]
X = pd.get_dummies(X, columns=nominal, dtype=int)         # [NP] pas de drop_first (24 colonnes d'apres Jia)
assert X.shape[1] == 49, X.shape

Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=SEED)  # [NP] appel exact
assert len(yte) == 441 and int((yte == 0).sum()) == 370 and int(yte.sum()) == 71

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)  # [NP] shuffle / graine
smote = lambda: SMOTE(random_state=SEED)                           # [NP] k_neighbors, sampling_strategy

models = {
    "XGBoost": (Pipeline([("smote", smote()), ("m", XGBClassifier(random_state=SEED, eval_metric="logloss", n_jobs=1))]),
                {"m__max_depth": [3, 5, 7], "m__learning_rate": [0.05, 0.1], "m__n_estimators": [200, 400],
                 "m__subsample": [0.8, 1.0], "m__colsample_bytree": [0.8, 1.0]}),
    "RandomForest": (Pipeline([("smote", smote()), ("m", RandomForestClassifier(random_state=SEED, n_jobs=1))]),
                     {"m__n_estimators": [200, 500], "m__max_depth": [10, 15, None], "m__min_samples_split": [2, 5, 10]}),
    "LightGBM": (Pipeline([("smote", smote()), ("m", LGBMClassifier(random_state=SEED, verbose=-1, n_jobs=1))]),
                 {"m__num_leaves": [15, 31, 63], "m__learning_rate": [0.05, 0.1], "m__n_estimators": [200, 400],
                  "m__subsample": [0.8, 1.0]}),
    "LogReg": (Pipeline([("scaler", StandardScaler()), ("smote", smote()),
                         ("m", LogisticRegression(solver="liblinear", max_iter=1000, random_state=SEED))]),
               {"m__C": [0.01, 0.1, 1, 10], "m__penalty": ["l1", "l2"]}),
}

rng = np.random.default_rng(SEED)  # [NP] graine du bootstrap
pos, neg = np.where(yte.values == 1)[0], np.where(yte.values == 0)[0]
def boot_ci(p, B=1000):
    r, a, b = [], [], []
    for _ in range(B):
        idx = np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])
        yy, pp = yte.values[idx], p[idx]
        r.append(roc_auc_score(yy, pp)); a.append(average_precision_score(yy, pp)); b.append(brier_score_loss(yy, pp))
    q = lambda v: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
    return q(r), q(a), q(b)

rows, scores = [], pd.DataFrame({"EmployeeNumber": raw.loc[yte.index, "EmployeeNumber"].values, "y": yte.values})
for name, (pipe, grid) in models.items():
    t0 = time.time()
    gs = GridSearchCV(pipe, grid, scoring="roc_auc", cv=cv, n_jobs=2, refit=True).fit(Xtr, ytr)
    p = gs.predict_proba(Xte)[:, 1]
    scores[name] = p
    (rl, rh), (al, ah), (bl, bh) = boot_ci(p)
    roc, pr, br = roc_auc_score(yte, p), average_precision_score(yte, p), brier_score_loss(yte, p)
    j = JIA[name]
    rows.append(dict(modele=name, cv_roc_auc=gs.best_score_, roc_auc=roc, roc_ic_bas=rl, roc_ic_haut=rh,
                     pr_auc=pr, pr_ic_bas=al, pr_ic_haut=ah, brier=br, proba_moyenne=float(p.mean()),
                     prevalence_test=float(yte.mean()),
                     jia_roc=j["roc"][0], jia_pr=j["pr"][0], jia_brier=j["brier"],
                     roc_dans_IC_Jia=bool(j["roc"][1] <= roc <= j["roc"][2]),
                     pr_dans_IC_Jia=bool(j["pr"][1] <= pr <= j["pr"][2]),
                     brier_ecart_Jia=br - j["brier"], params=json.dumps(gs.best_params_, default=str),
                     secondes=round(time.time() - t0)))
    print(rows[-1], flush=True)

import os; os.makedirs(out, exist_ok=True)
pd.DataFrame(rows).to_csv(f"{out}/protocoleA_resultats.csv", index=False)
scores.to_csv(f"{out}/protocoleA_scores_test.csv", index=False)
json.dump(dict(sha256_csv=sha, python=platform.python_version(), sklearn=sklearn.__version__, xgboost=xgboost.__version__,
               lightgbm=lightgbm.__version__, imblearn=imblearn.__version__, pandas=pd.__version__, numpy=np.__version__,
               jia_versions=dict(python="3.12", sklearn="1.8.0", xgboost="3.2.0", lightgbm="4.6.0", imblearn="0.14.1"),
               n_variables=int(X.shape[1]), n_train=int(len(ytr)), n_test=int(len(yte))),
          open(f"{out}/protocoleA_run.json", "w"), indent=2)
