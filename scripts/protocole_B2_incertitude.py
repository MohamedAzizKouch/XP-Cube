"""Protocole B, suite : incertitude des comparaisons sur le test (aucun reglage, modele FIGE par protocole_B_xpcube.py).
- reconstruit le modele retenu a partir de protocoleB_final.json (verifie qu'on retrouve E brut/calibre)
- bootstrap sur les employes (B=2000) : differences de Brier, ECE, WAPE par niveau ; intervalles percentiles 95 %
- p-valeurs exactes Poisson-binomiale par cellule eligible (N>=30, E>=5, N-E>=5), correction BH sur toutes les cellules eligibles
- ECE a 5 intervalles de meme effectif ; courbe de fiabilite (deciles) -> figure PDF
Usage : python protocole_B2_incertitude.py <csv_IBM> <dossier_B> <dossier_sortie>
"""
import sys, os, json, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.pipeline import make_pipeline
from sklearn.metrics import brier_score_loss
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv, dirB, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
SEED = 42
J = json.load(open(f"{dirB}/protocoleB_final.json"))
assert J["choix"]["modele"] == "LogReg" and J["choix"]["strategie"] == "none"
prm = J["choix"]["params"]

raw = pd.read_csv(csv)
y = (raw["Attrition"] == "Yes").astype(int)
X = raw.drop(columns=["Attrition", "EmployeeCount", "StandardHours", "Over18", "EmployeeNumber"])
X["Gender"] = (X["Gender"] == "Male").astype(int); X["OverTime"] = (X["OverTime"] == "Yes").astype(int)
X = pd.get_dummies(X, columns=["BusinessTravel", "Department", "EducationField", "JobRole", "MaritalStatus"], dtype=int)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=SEED)
mk = lambda: make_pipeline(StandardScaler(), LogisticRegression(solver="liblinear", max_iter=1000, random_state=SEED,
                                                                C=prm["m__C"], penalty=prm["m__penalty"]))
p_raw = mk().fit(Xtr, ytr).predict_proba(Xte)[:, 1]
p_cal = CalibratedClassifierCV(mk(), method="sigmoid", cv=5).fit(Xtr, ytr).predict_proba(Xte)[:, 1]
assert abs(p_raw.sum() - J["test_global"]["brut"]["E"]) < 1e-6 and abs(p_cal.sum() - J["test_global"]["calibre"]["E"]) < 1e-6, "modele non reproduit"
yv = yte.values

meta = raw.loc[Xte.index, ["Department", "JobRole"]].reset_index(drop=True)
mtr = raw.loc[Xtr.index, ["Department", "JobRole"]].assign(y=ytr.values)
g0 = mtr.y.mean(); r1 = mtr.groupby("Department").y.agg(["mean", "size"]); r2 = mtr.groupby(["Department", "JobRole"]).y.agg(["mean", "size"])
b1 = lambda d: r1.loc[d, "mean"] if d in r1.index and r1.loc[d, "size"] >= 10 else g0
b2 = lambda d, r: r2.loc[(d, r), "mean"] if (d, r) in r2.index and r2.loc[(d, r), "size"] >= 10 else b1(d)
P = {"brut": p_raw, "cal": p_cal, "B0": np.full(len(yv), g0), "B1": np.array([b1(d) for d in meta.Department]),
     "B2": np.array([b2(d, r) for d, r in zip(meta.Department, meta.JobRole)])}

def ece_eq(yy, p, M=10):
    b = np.minimum((p * M).astype(int), M - 1); e = 0.0
    for k in range(M):
        i = b == k
        if i.any(): e += i.mean() * abs(yy[i].mean() - p[i].mean())
    return e
def ece_q(yy, p, M=5):
    o = np.argsort(p, kind="stable"); parts = np.array_split(o, M)
    return sum(len(a) / len(p) * abs(yy[a].mean() - p[a].mean()) for a in parts)

dep = meta.Department.values; cell2 = (meta.Department + "|" + meta.JobRole).values
def wape(idx, p, key):
    d = pd.DataFrame({"k": key[idx], "y": yv[idx], "p": p[idx]}).groupby("k").agg(O=("y", "sum"), E=("p", "sum"))
    return np.abs(d.O - d.E).sum() / max(d.O.sum(), 1)
def stats(idx):
    r = {}
    for pol in ("brut", "cal"):
        r[f"brier_{pol}"] = brier_score_loss(yv[idx], P[pol][idx]); r[f"ece10_{pol}"] = ece_eq(yv[idx], P[pol][idx]); r[f"ece5q_{pol}"] = ece_q(yv[idx], P[pol][idx])
    for pol in P:
        r[f"wapeL0_{pol}"] = abs(yv[idx].sum() - P[pol][idx].sum()) / max(yv[idx].sum(), 1)
        r[f"wapeL1_{pol}"] = wape(idx, P[pol], dep); r[f"wapeL2_{pol}"] = wape(idx, P[pol], cell2)
    return r
n = len(yv); full = stats(np.arange(n))
rng = np.random.default_rng(SEED); B = 2000
bs = pd.DataFrame([stats(rng.integers(0, n, n)) for _ in range(B)])
rows = []
def add(name, a, b=None):
    pt = full[a] - (full[b] if b else 0); v = bs[a] - (bs[b] if b else 0)
    lo, hi = np.percentile(v, [2.5, 97.5]); rows.append(dict(quantite=name, estimation=pt, ic_bas=lo, ic_haut=hi, zero_exclu=bool(lo > 0 or hi < 0) if b else np.nan))
add("Brier brut", "brier_brut"); add("Brier calibre", "brier_cal"); add("Brier calibre - brut", "brier_cal", "brier_brut")
add("ECE10 brut", "ece10_brut"); add("ECE10 calibre", "ece10_cal"); add("ECE10 calibre - brut", "ece10_cal", "ece10_brut")
add("ECE5q brut", "ece5q_brut"); add("ECE5q calibre", "ece5q_cal"); add("ECE5q calibre - brut", "ece5q_cal", "ece5q_brut")
for L in ("L0", "L1", "L2"):
    for pol in P: add(f"WAPE {L} {pol}", f"wape{L}_{pol}")
    add(f"WAPE {L} calibre - brut", f"wape{L}_cal", f"wape{L}_brut")
    add(f"WAPE {L} brut - B0", f"wape{L}_brut", f"wape{L}_B0")
    add(f"WAPE {L} calibre - B0", f"wape{L}_cal", f"wape{L}_B0")
pd.DataFrame(rows).to_csv(f"{out}/protocoleB2_bootstrap.csv", index=False)

# ---- p-valeurs exactes Poisson-binomiale (programmation dynamique) + Benjamini-Hochberg
def pb_pmf(p):
    f = np.zeros(len(p) + 1); f[0] = 1.0
    for q in p:
        f[1:] = f[1:] * (1 - q) + f[:-1] * q; f[0] *= (1 - q)
    return f
def pval(O, p):
    f = pb_pmf(p); return float(f[f <= f[O] + 1e-12].sum())   # somme des probabilites <= P(O) (test bilateral exact)
cells = []
for niv, key in (("L1", dep), ("L2", cell2)):
    for k in np.unique(key):
        i = key == k
        for pol in ("brut", "cal"):
            p = P[pol][i]; O = int(yv[i].sum()); E = p.sum(); Nn = i.sum()
            elig = Nn >= 30 and E >= 5 and Nn - E >= 5
            cells.append(dict(niveau=niv, cellule=k.replace("|", " / "), politique=pol, N=int(Nn), O=O, E=E, V=float((p * (1 - p)).sum()),
                              eligible=elig, p_exacte=pval(O, p) if elig else np.nan))
C = pd.DataFrame(cells); C["z"] = (C.O - C.E) / np.sqrt(C.V)
for pol in ("brut", "cal"):
    m = (C.politique == pol) & C.eligible; pv = C.loc[m, "p_exacte"].values; o = np.argsort(pv); q = np.empty(len(pv))
    adj = pv[o] * len(pv) / (np.arange(len(pv)) + 1); adj = np.minimum.accumulate(adj[::-1])[::-1]; q[o] = np.minimum(adj, 1)
    C.loc[m, "q_BH"] = q
C.to_csv(f"{out}/protocoleB2_cellules_pvaleurs.csv", index=False)

# ---- courbe de fiabilite (deciles de proba) -> figure
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.1))
for a, (pol, titre) in zip(ax, (("brut", "Probabilités brutes"), ("cal", "Probabilités calibrées (sigmoïde)"))):
    p = P[pol]; o = np.argsort(p, kind="stable"); parts = np.array_split(o, 5)
    mx = [p[i].mean() for i in parts]; my = [yv[i].mean() for i in parts]
    se = [np.sqrt(max(yv[i].mean() * (1 - yv[i].mean()), 1e-9) / len(i)) for i in parts]
    a.plot([0, 0.6], [0, 0.6], "k--", lw=0.8); a.errorbar(mx, my, yerr=1.96 * np.array(se), fmt="o-", ms=3.5, lw=1, capsize=2)
    a.set_xlabel("Probabilité moyenne prédite"); a.set_title(titre, fontsize=8); a.tick_params(labelsize=7); a.set_xlim(0, 0.6); a.set_ylim(-0.05, 0.75)
ax[0].set_ylabel("Fréquence observée de départs")
plt.tight_layout(); plt.savefig(f"{out}/fig_fiabilite.pdf"); plt.savefig(f"{out}/fig_fiabilite.png", dpi=150)
print(pd.DataFrame(rows).round(4).to_string()); print(C[C.eligible].round(4).to_string())
