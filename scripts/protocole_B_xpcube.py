"""Protocole B (extension XP-Cube) : selection du modele final et calibration SANS utiliser le test.
Etapes (CR3 v3, section 7) :
  1. decoupage 7:3 stratifie, graine 42 (meme que Jia) ; le test F n'est pas touche avant l'etape 5
  2. pour chaque (modele, strategie de desequilibre) : reglage des hyperparametres par CV 5 plis (ROC-AUC) sur T
  3. evaluation interne de 36 candidats (4 modeles x 3 strategies x {brut, sigmoide, isotonique}) par CV 5x2 sur T
  4. regle de selection figee (PR-AUC, ROC-AUC a 1 ET du meilleur ; puis Brier ; puis simplicite)
  5. refit sur T, evaluation UNIQUE sur F : Brier, ECE, erreurs par cellule OLAP, baselines B0-B2
Limite declaree : les hyperparametres sont regles sur T entier, puis evalues par CV sur T (leger optimisme interne).
Usage : python protocole_B_xpcube.py <csv_IBM> <dossier_sortie>
"""
import sys, os, json, warnings, time, platform
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
import sklearn
from sklearn.model_selection import train_test_split, StratifiedKFold, RepeatedStratifiedKFold, GridSearchCV
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.base import clone
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from imblearn.pipeline import Pipeline
from imblearn.over_sampling import SMOTE
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

csv, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
SEED = 42

raw = pd.read_csv(csv)
y = (raw["Attrition"] == "Yes").astype(int)
X = raw.drop(columns=["Attrition", "EmployeeCount", "StandardHours", "Over18", "EmployeeNumber"])
X["Gender"] = (X["Gender"] == "Male").astype(int)
X["OverTime"] = (X["OverTime"] == "Yes").astype(int)
X = pd.get_dummies(X, columns=["BusinessTravel", "Department", "EducationField", "JobRole", "MaritalStatus"], dtype=int)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=SEED)
meta = raw.loc[:, ["EmployeeNumber", "Department", "JobRole"]]
assert len(yte) == 441 and int(yte.sum()) == 71
spw = float((ytr == 0).sum() / (ytr == 1).sum())

def make(model, strat):
    steps = []
    if model == "LogReg": steps.append(("scaler", StandardScaler()))
    if strat == "smote": steps.append(("smote", SMOTE(random_state=SEED)))
    w = strat == "poids"
    if model == "LogReg": m = LogisticRegression(solver="liblinear", max_iter=1000, random_state=SEED, class_weight="balanced" if w else None)
    elif model == "RandomForest": m = RandomForestClassifier(random_state=SEED, n_jobs=1, class_weight="balanced" if w else None)
    elif model == "XGBoost": m = XGBClassifier(random_state=SEED, eval_metric="logloss", n_jobs=1, scale_pos_weight=spw if w else 1.0)
    else: m = LGBMClassifier(random_state=SEED, verbose=-1, n_jobs=1, class_weight="balanced" if w else None)
    steps.append(("m", m))
    return Pipeline(steps)

GRIDS = {
    "LogReg": {"m__C": [0.01, 0.1, 1, 10], "m__penalty": ["l1", "l2"]},
    "RandomForest": {"m__n_estimators": [200, 500], "m__max_depth": [10, 15, None], "m__min_samples_split": [2, 5, 10]},
    "XGBoost": {"m__max_depth": [3, 5, 7], "m__learning_rate": [0.05, 0.1], "m__n_estimators": [200, 400],
                "m__subsample": [0.8, 1.0], "m__colsample_bytree": [0.8, 1.0]},
    "LightGBM": {"m__num_leaves": [15, 31, 63], "m__learning_rate": [0.05, 0.1], "m__n_estimators": [200, 400], "m__subsample": [0.8, 1.0]},
}
SIMPL_MODEL = {"LogReg": 0, "RandomForest": 1, "XGBoost": 2, "LightGBM": 3}
SIMPL_STRAT = {"none": 0, "poids": 1, "smote": 2}
SIMPL_CAL = {"brut": 0, "sigmoid": 1, "isotonic": 2}

def ece(yv, p, M=10):
    b = np.minimum((p * M).astype(int), M - 1)
    e = 0.0
    for k in range(M):
        i = b == k
        if i.any(): e += i.mean() * abs(yv[i].mean() - p[i].mean())
    return e

# ---------- etape 2 : reglage des hyperparametres sur T
cv5 = StratifiedKFold(5, shuffle=True, random_state=SEED)
best = {}
for mdl in GRIDS:
    for st in SIMPL_STRAT:
        t0 = time.time()
        gs = GridSearchCV(make(mdl, st), GRIDS[mdl], scoring="roc_auc", cv=cv5, n_jobs=2).fit(Xtr, ytr)
        best[(mdl, st)] = gs.best_params_
        print("grille", mdl, st, round(gs.best_score_, 3), round(time.time() - t0), "s", flush=True)

# ---------- etape 3 : evaluation interne des candidats (CV 5x2 sur T)
rcv = RepeatedStratifiedKFold(n_splits=5, n_repeats=2, random_state=SEED)
folds = list(rcv.split(Xtr, ytr))
res = []
for (mdl, st), prm in best.items():
    acc = {c: [] for c in SIMPL_CAL}
    for a, b in folds:
        pipe = make(mdl, st).set_params(**prm)
        Xa, ya, Xb, yb = Xtr.iloc[a], ytr.iloc[a], Xtr.iloc[b], ytr.iloc[b].values
        pr = clone(pipe).fit(Xa, ya).predict_proba(Xb)[:, 1]
        P = {"brut": pr}
        for c in ("sigmoid", "isotonic"):
            P[c] = CalibratedClassifierCV(clone(pipe), method=c, cv=5).fit(Xa, ya).predict_proba(Xb)[:, 1]
        for c, p in P.items():
            acc[c].append([average_precision_score(yb, p), roc_auc_score(yb, p), brier_score_loss(yb, p), ece(yb, p), p.mean(), yb.mean()])
    for c, v in acc.items():
        v = np.array(v); mu, sd = v.mean(0), v.std(0, ddof=1) / np.sqrt(len(v))
        res.append(dict(modele=mdl, strategie=st, calibration=c, pr_auc=mu[0], pr_se=sd[0], roc_auc=mu[1], roc_se=sd[1],
                        brier=mu[2], brier_se=sd[2], ece10=mu[3], proba_moy=mu[4], prevalence=mu[5], params=json.dumps(prm, default=str)))
    print("cv", mdl, st, flush=True)
R = pd.DataFrame(res)
R["rang_simpl"] = [(SIMPL_MODEL[a], SIMPL_STRAT[b], SIMPL_CAL[c]) for a, b, c in zip(R.modele, R.strategie, R.calibration)]

# ---------- etape 4 : regle de selection (figee)
bp, br = R.loc[R.pr_auc.idxmax()], R.loc[R.roc_auc.idxmax()]
S1 = R[(R.pr_auc >= bp.pr_auc - bp.pr_se) & (R.roc_auc >= br.roc_auc - br.roc_se)]
b2 = S1.loc[S1.brier.idxmin()]
S2 = S1[S1.brier <= b2.brier + b2.brier_se]
chosen = S2.sort_values("rang_simpl").iloc[0]
R.drop(columns="rang_simpl").to_csv(f"{out}/protocoleB_candidats.csv", index=False)
print("CHOIX:", chosen.modele, chosen.strategie, chosen.calibration, "| candidats S1:", len(S1), "S2:", len(S2), flush=True)

# ---------- etape 5 : evaluation unique sur F
prm = best[(chosen.modele, chosen.strategie)]
pipe = make(chosen.modele, chosen.strategie).set_params(**prm)
p_raw = clone(pipe).fit(Xtr, ytr).predict_proba(Xte)[:, 1]
cal_method = chosen.calibration if chosen.calibration != "brut" else "sigmoid"
p_cal = CalibratedClassifierCV(clone(pipe), method=cal_method, cv=5).fit(Xtr, ytr).predict_proba(Xte)[:, 1]
yv = yte.values
glob = {k: dict(brier=brier_score_loss(yv, p), ece10=ece(yv, p), roc_auc=roc_auc_score(yv, p), pr_auc=average_precision_score(yv, p),
                E=float(p.sum()), O=int(yv.sum())) for k, p in (("brut", p_raw), ("calibre", p_cal))}

# baselines (taux appris sur T uniquement, repli sur le parent si < 10 employes)
dtr = meta.loc[Xtr.index].assign(y=ytr.values)
dte = meta.loc[Xte.index].assign(y=yv, brut=p_raw, cal=p_cal)
g0 = dtr.y.mean()
r1 = dtr.groupby("Department").y.agg(["mean", "size"])
r2 = dtr.groupby(["Department", "JobRole"]).y.agg(["mean", "size"])
def b1(dep): return r1.loc[dep, "mean"] if dep in r1.index and r1.loc[dep, "size"] >= 10 else g0
def b2f(dep, rol):
    return r2.loc[(dep, rol), "mean"] if (dep, rol) in r2.index and r2.loc[(dep, rol), "size"] >= 10 else b1(dep)
dte["B0"] = g0
dte["B1"] = [b1(d) for d in dte.Department]
dte["B2"] = [b2f(d, r) for d, r in zip(dte.Department, dte.JobRole)]

rows = []
for niv, keys in (("L0", None), ("L1_Departement", ["Department"]), ("L2_Departement_Poste", ["Department", "JobRole"])):
    grp = [((), dte)] if keys is None else list(dte.groupby(keys))
    for key, g in grp:
        for pol in ("brut", "cal", "B0", "B1", "B2"):
            p = g[pol].values
            rows.append(dict(niveau=niv, cellule=str(key), politique=pol, N=len(g), O=int(g.y.sum()), E=float(p.sum()),
                             V=float((p * (1 - p)).sum()) if pol in ("brut", "cal") else np.nan))
C = pd.DataFrame(rows)
C["delta"] = C.O - C.E
C["fiable"] = (C.N >= 30) & (C.E >= 5) & (C.N - C.E >= 5)
C["z"] = C.delta / np.sqrt(C.V)
C.to_csv(f"{out}/protocoleB_cellules_test.csv", index=False)
summ = []
for (niv, pol), g in C.groupby(["niveau", "politique"]):
    summ.append(dict(niveau=niv, politique=pol, cellules=len(g), fiables=int(g.fiable.sum()), MAE_comptage=g.delta.abs().mean(),
                     MAE_proportion=(g.delta.abs() / g.N).mean(), WAPE=g.delta.abs().sum() / g.O.sum(),
                     MAE_comptage_fiables=g.loc[g.fiable, "delta"].abs().mean()))
pd.DataFrame(summ).to_csv(f"{out}/protocoleB_resume_niveaux.csv", index=False)
json.dump(dict(choix=dict(modele=chosen.modele, strategie=chosen.strategie, calibration=chosen.calibration, params=prm),
               n_S1=len(S1), n_S2=len(S2), test_global=glob, versions=dict(python=platform.python_version(), sklearn=sklearn.__version__),
               taux_apprentissage=float(g0)), open(f"{out}/protocoleB_final.json", "w"), indent=2, default=str)
print(json.dumps(glob, indent=1))
