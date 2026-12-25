"""Analyse de l'étude 2 (PROTOCOLE.md) : hypothèses H1-H5, tableaux et figures.  python analyse.py out/run

Deux versions de chaque test :
- « groupé (préregistré) » : audit sur les prédictions hors échantillon des 5 plis additionnées, comme prévu ;
- « par pli (corrigé) » : audit pli par pli puis moyenne. Écart au protocole déclaré : l'audit groupé est
  mécaniquement biaisé vers E = O pour toute cellule dont le modèle estime le taux (voir test_etude.py).
Complément du 25/12 (PROTOCOLE.md, section « Compléments ») :
- « par pli, cellules communes » : même audit, mais les cellules auditées sont fixées par un score de référence
  (LR-lin + Platt) et sont donc les mêmes pour toutes les méthodes comparées (analyse de sensibilité de H1-H3) ;
- les simulations sont relues dans RUN2 (out/run2 : mêmes graines, colonnes supplémentaires) et comparées à RUN ;
- jeux réels Adult et Credit (exploratoires) ; p de bootstrap = (k + 1)/(B + 1), jamais nul.
"""
import glob, json, os, sys
import numpy as np, pandas as pd
from scipy import stats
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold
import etude as e

RUN = sys.argv[1] if len(sys.argv) > 1 else "out/run"
B = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
RUN2 = os.environ.get("XP_RUN2", "out/run2")
OUT = os.environ.get("XP_OUT", os.path.join(RUN2, "analyse")); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(2026)
res = {}

def ci_paired(d, nb=5000):
    d = np.asarray(d, float); m = d.mean()
    bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(nb)])
    return m, np.percentile(bs, 2.5), np.percentile(bs, 97.5), stats.ttest_1samp(d, 0).pvalue

def one_sided(m, p):
    return p / 2 if m < 0 else 1 - p / 2

# ------------------------------------------------------------------ simulations
S = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(RUN2, "sim_*.csv")) or glob.glob(os.path.join(RUN, "sim_*.csv"))])
for c_ in ["lbfgs_n", "lbfgs_fail"]:
    if c_ not in S: S[c_] = 0
# contrôle de reproductibilité : les colonnes déjà présentes dans RUN (première exécution) doivent être identiques
S1 = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(RUN, "sim_*.csv"))])
kk = ["data", "world", "base", "post", "rep"]; mm = S1.merge(S, on=kk, suffixes=("", "_2"))
old = [c for c in S1.columns if c not in kk]
res["repro_sim"] = dict(lignes_run=len(S1), lignes_communes=len(mm), colonnes=len(old),
                        ecart_max=float(max(np.nanmax(np.abs(mm[c].astype(float) - mm[c + "_2"].astype(float))) for c in old)) if len(mm) else None,
                        lbfgs_appels=int(S.drop_duplicates(["data", "world", "rep"]).lbfgs_n.sum()), lbfgs_echecs=int(S.drop_duplicates(["data", "world", "rep"]).lbfgs_fail.sum()))
S.to_csv(os.path.join(OUT, "sim_toutes.csv"), index=False)
num = [c for c in S.columns if c not in ("base", "post", "rep", "world", "data")]
simtab = S.groupby(["data", "world", "base", "post"])[num].mean().reset_index()
simtab["n_rep"] = S.groupby(["data", "world", "base", "post"]).size().values
simtab.to_csv(os.path.join(OUT, "sim_resume.csv"), index=False)

def pair(data, world, a, b, metric, base_a="LR-lin", base_b="LR-lin"):
    if metric not in S: return np.array([]), np.array([])
    x = S[(S.data == data) & (S.world == world) & (S.base == base_a) & (S.post == a)].set_index("rep")[metric]
    y = S[(S.data == data) & (S.world == world) & (S.base == base_b) & (S.post == b)].set_index("rep")[metric]
    j = x.index.intersection(y.index); return x[j].values, y[j].values

H = []
for suf, ver in [("", "groupé (préregistré)"), ("_f", "par pli (corrigé)"), ("_fx", "par pli, cellules communes")]:
    for data in ["ibm", "comma", "saudi"]:
        sub = S[S.data == data]
        if sub.empty or f"TCE_A{suf}" not in sub or sub[f"TCE_A{suf}"].isna().all():
            continue
        for world in ["cat", "int"]:
            x, y = pair(data, world, "CMC", "Platt", f"TCE_A{suf}")
            if not len(x): continue
            m, lo, hi, p = ci_paired(x - y)
            H.append(dict(ver=ver, h="H1", data=data, world=world, est=m, lo=lo, hi=hi, p_one=one_sided(m, p), ref=y.mean(), ratio=x.mean() / y.mean(), n=len(x)))
        x, y = pair(data, "lin", "CMC", "Platt", f"TCE_A{suf}")
        if len(x):
            m, lo, hi, p = ci_paired(x - 1.10 * y)
            H.append(dict(ver=ver, h="H2", data=data, world="lin", est=m, lo=lo, hi=hi, p_one=one_sided(m, p), ref=y.mean(), ratio=x.mean() / y.mean(), n=len(x)))
        x, y = pair(data, "int", "MCB", "CMC", f"TCE_X{suf}")
        if len(x):
            m, lo, hi, p = ci_paired(x - y)
            H.append(dict(ver=ver, h="H3", data=data, world="int", est=m, lo=lo, hi=hi, p_one=one_sided(m, p), ref=y.mean(), ratio=x.mean() / y.mean(), n=len(x)))

# exploratoire : dans W-gbm et W-gbm-oof (vérité hors échantillon), CMC contre Platt sur le GBM, niveaux de A
for world in ["gbm", "gbmo"]:
    for suf in ["_f", "_fx"]:
        x, y = pair("ibm", world, "CMC", "Platt", f"TCE_A{suf}", "GBM", "GBM")
        if len(x):
            m, lo, hi, p = ci_paired(x - y)
            res[f"ibm_explo_{world}_CMC_vs_Platt_GBM{suf}"] = dict(est=m, lo=lo, hi=hi, p_two=p, cmc=x.mean(), platt=y.mean(), n=len(x))

# ------------------------------------------------------------------ données réelles
def fold_vector(y, r):
    f = np.zeros(len(y), int)
    for k, (tr, te) in enumerate(StratifiedKFold(5, shuffle=True, random_state=r).split(np.zeros(len(y)), y)):
        f[te] = k
    return f

class LevelStats:
    """MAE moyen par type de niveau (A, X, R), groupé ou pli par pli, vectorisé sur tous les tirages de bootstrap.
    Les cellules auditables sont fixées sur l'échantillon d'origine."""
    def __init__(self, y, cube, L, kind, folds_list, p_ref):
        from scipy import sparse
        self.y, self.kind, self.folds_list = y, kind, folds_list
        self.C = {}
        for Ln, c in L.items():
            if kind[Ln] not in "AXR": continue
            i_ = e.cell_ids(cube, c)
            self.C[Ln] = sparse.csr_matrix((np.ones(len(y)), (np.arange(len(y)), i_)))
        def keep(m):
            return {Ln: (np.asarray(m @ C).ravel() >= e.NMIN) & (np.asarray((m * p_ref) @ C).ravel() >= e.EMIN) for Ln, C in self.C.items()}
        self.keep_pool = keep(np.ones(len(y)))
        self.keep_fold = [{k: keep((f == k).astype(float)) for k in range(5)} for f in folds_list]
        self._rows = [{k: np.where(f == k)[0] for k in range(5)} for f in folds_list]; self._cache = {}
    def _stack(self, keep, rows, key):
        """Toutes les cellules retenues de tous les niveaux dans une seule matrice creuse (lignes : individus du pli)."""
        if key not in self._cache:
            from scipy import sparse
            mats, segs, n0 = [], [], 0
            for Ln, C in self.C.items():
                c = np.where(keep[Ln])[0]
                if not len(c): continue
                M = C[:, c] if rows is None else C[rows][:, c]
                mats.append(M); segs.append((self.kind[Ln], n0, n0 + len(c))); n0 += len(c)
            self._cache[key] = (sparse.hstack(mats).tocsc() if mats else None, segs)
        return self._cache[key]
    def _mae(self, p, W, keep, rows=None, key=None):
        """W : (B, n) poids. Renvoie {A, X, R: (B,)}. rows : individus du pli (les autres ont un poids nul)."""
        out = {"A": [], "X": [], "R": []}
        M, segs = self._stack(keep, rows, key)
        y = self.y
        if rows is not None:
            W, y, p = W[:, rows], self.y[rows], p[rows]
        if M is not None:
            Mt = M.T.tocsr()
            N = np.asarray(Mt @ W.T).T; O = np.asarray(Mt @ (W * y).T).T; E = np.asarray(Mt @ (W * p).T).T
            with np.errstate(invalid="ignore", divide="ignore"):
                r = np.where(N > 0, np.abs(O - E) / N, np.nan)
                for k_, i0, i1 in segs:
                    out[k_].append(np.nanmean(r[:, i0:i1], axis=1))
        return {k: (np.nanmean(np.vstack(v), axis=0) if v else np.full(W.shape[0], np.nan)) for k, v in out.items()}
    def pooled(self, plist, W):
        r = [self._mae(p, W, self.keep_pool, None, "pool") for p in plist]
        return {k: np.nanmean(np.vstack([x[k] for x in r]), axis=0) for k in "AXR"}
    def perfold(self, plist, W):
        r = []
        for j, (p, f, kf) in enumerate(zip(plist, self.folds_list, self.keep_fold)):
            for k in range(5):
                r.append(self._mae(p, W, kf[k], self._rows[j][k], (j, k)))
        return {k: np.nanmean(np.vstack([x[k] for x in r]), axis=0) for k in "AXR"}

real_rows, cls_rows = [], []
for data in (sys.argv[3].split(",") if len(sys.argv) > 3 else ["ibm", "comma"]):
    y, Xl, Xc, cube, A, X, R = e.load(data); L, kind = e.levels(A, X, R)
    files = sorted(glob.glob(os.path.join(RUN, f"oof_{data}_r*.npz")) or glob.glob(os.path.join(RUN2, f"oof_{data}_r*.npz")),
                   key=lambda s: int(s.split("_r")[-1][:-4]))
    if not files: continue
    reps = [int(f.split("_r")[-1][:-4]) for f in files]
    Z = [dict(np.load(f)) for f in files]; keys = [k for k in Z[0] if k not in ("y", "folds")]
    folds = [fold_vector(y, r) for r in reps]
    for z, f in zip(Z, folds):
        if "folds" in z: assert (z["folds"] == f).all()
    # tableau global + audit (groupé et par pli), recalculé à partir des scores pour toutes les répétitions
    rows = []
    for z, f, r in zip(Z, folds, reps):
        ev = e.evaluate({tuple(k.split("|")): z[k] for k in keys}, y, cube, L, kind, folds=f); ev["rep"] = r; rows.append(ev)
    # références sans ML : B0 (taux global) et B1 (taux du département : calcul « approximatif en MDX »)
    DEP = "Department" if "Department" in cube else A[0]   # B1 : taux par département (premier attribut de A sinon)
    PB = {"B0": [], "B1-MDX": []}
    for f in folds:
        for nm in PB:
            pb = np.zeros(len(y))
            for k in range(5):
                tr, te = f != k, f == k
                pb[te] = y[tr].mean() if nm == "B0" else cube[DEP][te].map(pd.Series(y[tr]).groupby(cube[DEP].values[tr]).mean()).values
            PB[nm].append(pb)
    for nm, lst in PB.items():
        for pb, f, r in zip(lst, folds, reps):
            ev = e.evaluate({("ref", nm): pb}, y, cube, L, kind, folds=f); ev["rep"] = r; rows.append(ev)
    ev = pd.concat(rows)
    tab = ev.groupby(["base", "post"]).mean(numeric_only=True).drop(columns="rep").reset_index(); tab["n_rep"] = len(Z); tab["data"] = data
    real_rows.append(tab)
    # classification au seuil 0,5 (énoncé : >= 3 algorithmes)
    allP = {k: [z[k] for z in Z] for k in keys}; allP.update({f"ref|{k}": v for k, v in PB.items()})
    for k, lst in allP.items():
        mets = np.array([[accuracy_score(y, p >= 0.5), precision_score(y, p >= 0.5, zero_division=0), recall_score(y, p >= 0.5),
                          f1_score(y, p >= 0.5), roc_auc_score(y, p)] for p in lst])
        b, q = k.split("|")
        d = dict(data=data, base=b, post=q)
        for i, n in enumerate(["accuracy", "precision", "recall", "F1", "AUC"]):
            d[n] = mets[:, i].mean(); d[n + "_sd"] = mets[:, i].std()
        cls_rows.append(d)
    # bootstrap apparié par salarié
    LS = LevelStats(y, cube, L, kind, folds, np.mean(allP["LR-lin|Platt"], axis=0))
    one = np.ones(len(y))
    rngW = np.random.default_rng([2026, len(y)])   # générateur propre au jeu : le bootstrap ne dépend pas des simulations lues avant
    if len(y) <= 20000:
        W = rngW.multinomial(len(y), np.ones(len(y)) / len(y), size=B).astype(float)
        Wc = lambda i: W[i:i + 100]
    else:   # grands jeux : poids tirés par blocs de 100 (graine propre au bloc), pour ne pas garder B x n en mémoire
        Wc = lambda i: np.random.default_rng([2026, len(y), i]).multinomial(len(y), one / len(y), size=100).astype(float)
    def contrast(ka, kb, fac=1.0, which="A", mode="perfold"):
        fn = getattr(LS, mode)
        if mode == "pooled":   # protocole : probabilités moyennées entre répétitions
            pa, pb = [np.mean(allP[ka], axis=0)], [np.mean(allP[kb], axis=0)]
        else:
            pa, pb = allP[ka], allP[kb]
        va, vb = fn(pa, one[None, :])[which][0], fn(pb, one[None, :])[which][0]
        bs = []
        for i in range(0, B, 100):
            w = Wc(i); bs.append(fn(pa, w)[which] - fac * fn(pb, w)[which])
        bs = np.concatenate(bs)[:B]
        return va - fac * vb, np.percentile(bs, 2.5), np.percentile(bs, 97.5), float((np.sum(bs >= 0) + 1) / (len(bs) + 1)), vb, va
    for mode, ver in [("pooled", "groupé (préregistré)"), ("perfold", "par pli (corrigé)")]:
        est, lo, hi, p, ref, va = contrast("LR-lin|CMC", "LR-lin|Platt", 1.0, "A", mode)
        rowA = dict(ver=ver, h="H4", data=data, world="réel", est=est, lo=lo, hi=hi, p_one=p, ref=ref, ratio=va / ref, n=len(y))
        est, lo, hi, p, ref, va = contrast("LR-lin|CMC", "LR-lin|Platt", 1.10, "R", mode)
        rowR = dict(ver=ver, h="H5", data=data, world="réel", est=est, lo=lo, hi=hi, p_one=p, ref=ref, ratio=va / ref, n=len(y))
        if data == "comma":
            H += [rowA, rowR]
            if mode == "perfold":   # H4 et H5 utilisent déjà des cellules fixées par LR-lin + Platt : mêmes lignes dans la 3e version
                H += [dict(rowA, ver="par pli, cellules communes"), dict(rowR, ver="par pli, cellules communes")]
        else:
            res[f"{data}_explo_H4_{mode}"] = rowA; res[f"{data}_explo_H5_{mode}"] = rowR
        # contrôle exploratoire : recalibrer (CMC sur LR-lin) contre réentraîner (LR-cat)
        est, lo, hi, p, ref, va = contrast("LR-lin|CMC", "LR-cat|none", 1.0, "A", mode)
        res[f"{data}_explo_CMC_vs_LRcat_A_{mode}"] = dict(est=est, lo=lo, hi=hi, cmc=va, lrcat=ref)
        if mode == "perfold":
            for b_ in ["LR-lin", "GBM"]:
                for wh in "AXR":
                    est, lo, hi, p, ref, va = contrast(f"{b_}|CMC", f"{b_}|Platt", 1.0, wh, mode)
                    res[f"{data}_explo_{b_}_CMC_vs_Platt_{wh}"] = dict(est=est, lo=lo, hi=hi, p_one=p, cmc=va, platt=ref, ratio=va / ref)
        est, lo, hi, p, ref, va = contrast("LR-lin|MCB", "LR-lin|CMC", 1.0, "X", mode)
        res[f"{data}_explo_MCB_vs_CMC_X_{mode}"] = dict(est=est, lo=lo, hi=hi, mcb=va, cmc=ref)
    # cellules pour les figures en entonnoir : répétition 0, pli 0 (prédictions indépendantes des étiquettes du pli)
    m0 = (folds[0] == 0)
    for k in ["LR-lin|none", "LR-lin|Platt", "LR-lin|CMC", "LR-lin|MCB", "LR-cat|none", "GBM|none"]:
        if k not in allP: continue
        a = e.audit(allP[k][0], y, cube, L, w=m0, ref=allP["LR-lin|Platt"][0]); a["kind"] = a.level.map(kind); a["method"] = k; a["data"] = data
        a.to_csv(os.path.join(OUT, f"cellules_{data}_{k.replace('|', '_')}.csv"), index=False)
    np.savez(os.path.join(OUT, f"roc_{data}.npz"), **{k: np.array(roc_curve(y, allP[k][0])[:2]) for k in ["LR-lin|none", "LR-cat|none", "GBM|none"] if k in allP})
    print(data, "fini", flush=True)

pd.concat(real_rows).to_csv(os.path.join(OUT, "reel_resume.csv"), index=False)
pd.DataFrame(cls_rows).to_csv(os.path.join(OUT, "classification.csv"), index=False)

# ------------------------------------------------------------------ Holm sur H1-H5, séparément pour chaque version
out = []
HH = pd.DataFrame(H)
EX = HH[~HH.data.isin(["ibm", "comma"])]          # jeux ajoutés après le protocole fixé à l'avance : exploratoires, hors Holm
VK = {"groupé (préregistré)": "pooled", "par pli (corrigé)": "perfold", "par pli, cellules communes": "perfold_fx"}
for _, r in EX.iterrows():
    res[f"{r.data}_explo_{r.h}_{r.world}_{VK[r.ver]}"] = r.drop(["ver"]).to_dict()
for ver, Hd in HH[HH.data.isin(["ibm", "comma"])].groupby("ver"):
    Hd = Hd.sort_values("p_one").reset_index(drop=True); m = len(Hd)
    Hd["p_holm"] = np.minimum(np.maximum.accumulate([(m - i) * p for i, p in enumerate(Hd.p_one)]), 1)
    Hd["verdict"] = np.where(Hd.p_holm < 0.05, "confirmée", "non confirmée"); Hd["m_tests"] = m; out.append(Hd)
Hd = pd.concat(out).sort_values(["ver", "h", "data", "world"])
Hd.to_csv(os.path.join(OUT, "hypotheses.csv"), index=False)
json.dump(res, open(os.path.join(OUT, "exploratoire.json"), "w"), indent=1, default=float)
pd.set_option("display.width", 250)
print(Hd.round(4).to_string()); print(json.dumps(res, indent=1, default=float))
