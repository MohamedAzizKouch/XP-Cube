"""Contrôles de l'étude 2 : python -m pytest -q test_etude.py"""
import numpy as np, pandas as pd
from scipy.special import expit
import etude as e

rng = np.random.default_rng(0)

def toy(n=3000):
    cube = pd.DataFrame({"a": rng.choice(list("xyz"), n), "b": rng.choice(list("pq"), n)})
    G = pd.get_dummies(cube).astype(float).values
    eta = -1.5 + 0.8 * (cube.a == "x") - 0.6 * (cube.b == "q") + rng.normal(0, 0.5, n)
    y = np.asarray(rng.random(n) < expit(np.asarray(eta))).astype(int)
    p = expit(-1.5 + rng.normal(0, 0.5, n))   # score qui ignore a et b : mal calibré par cellule
    return cube, G, y, p

def test_rollup_exact():
    cube, G, y, p = toy()
    ida = e._cell_ids(cube, ["a"]); idab = e._cell_ids(cube, ["a", "b"])
    for arr in [np.ones(len(y)), y, p, p * (1 - p)]:
        child = pd.Series(arr).groupby(idab).sum()
        parent_of = pd.Series(ida).groupby(idab).first()
        assert np.allclose(child.groupby(parent_of).sum().sort_index().values, np.bincount(ida, arr))

def test_cmc_first_order_conditions():
    cube, G, y, p = toy()
    for lam in [1e-6, 3.0]:
        m = e.CMC(lams=(lam,)).fit(p, y, G); q = m.predict(p, G)
        assert abs((y - q).sum()) < 1e-3
        resid = G.T @ (y - q)
        assert np.allclose(resid, lam * m.w[2:], atol=1e-3)   # Proposition 2 : O - E = lambda * gamma

def test_platt_cannot_fix_cells():
    cube, G, y, p = toy()
    q = e.Platt().fit(p, y).predict(p); ida = e._cell_ids(cube, ["a"])
    gap = np.abs(np.bincount(ida, y) - np.bincount(ida, q)) / np.bincount(ida)
    q2 = e.CMC(lams=(1e-6,)).fit(p, y, G).predict(p, G)
    gap2 = np.abs(np.bincount(ida, y) - np.bincount(ida, q2)) / np.bincount(ida)
    assert gap.max() > 0.03 and gap2.max() < 1e-3

def test_mcb_stops_below_threshold():
    cube, G, y, p = toy()
    M = G.copy(); m = e.MCB(tmax=500); steps = m._path(e.lg(p), y, M, 500)
    l = e.lg(p).copy()
    for j, d in steps: l = l + d * M[:, j]
    q = expit(l); z = np.abs(M.T @ (y - q)) / np.sqrt(M.T @ (q * (1 - q)))
    assert len(steps) < 500 and z.max() < 2.0

def test_z_null_distribution():
    n = 2000; cube = pd.DataFrame({"a": rng.choice(list("abcdefgh"), n)})
    zs = []
    for r in range(300):
        p = rng.uniform(0.05, 0.4, n); y = (rng.random(n) < p).astype(int)
        a = e.audit(p, y, cube, {"a": ["a"]}); zs += list(a.z)
    zs = np.array(zs)
    assert abs(zs.mean()) < 0.05 and abs(zs.var() - 1) < 0.1

def test_bh_adjustment_monotone():
    n = 2000; cube = pd.DataFrame({"a": rng.choice(list("abcdefgh"), n)})
    p = rng.uniform(0.05, 0.4, n); y = (rng.random(n) < p).astype(int)
    a = e.audit(p, y, cube, {"a": ["a"]}).sort_values("p")
    assert (np.diff(a.bh.values) >= -1e-12).all() and (a.bh >= a.p - 1e-12).all()

def test_one_fold_never_sees_test_labels():
    cube, G, y, p = toy(1500); X = np.c_[p, G]; idx = np.arange(len(y)); tr, te = idx[:1200], idx[1200:]
    y2 = y.copy(); y2[te] = 1 - y2[te]           # changer les étiquettes du test ne doit rien changer
    o1, _ = e.one_fold("LR", X[tr], y[tr], X[te], G[tr], G[te], G[tr], G[te], 0)
    o2, _ = e.one_fold("LR", X[tr], y2[tr], X[te], G[tr], G[te], G[tr], G[te], 0)
    for k in o1: assert np.allclose(o1[k], o2[k])

def test_pooled_oof_artifact_and_per_fold_fix():
    """Taux de cellule estimé sur l'entraînement, prédictions hors échantillon groupées : E = O exactement."""
    from sklearn.model_selection import KFold
    n = 2000; cube = pd.DataFrame({"a": rng.choice(list("abcd"), n)})
    y = (rng.random(n) < 0.2).astype(int); p = np.zeros(n); folds = np.zeros(n, int)
    for k, (tr, te) in enumerate(KFold(5, shuffle=True, random_state=1).split(y)):
        rate = pd.Series(y[tr]).groupby(cube.a.values[tr]).mean(); p[te] = cube.a.iloc[te].map(rate).values; folds[te] = k
    ida = e._cell_ids(cube, ["a"])
    # avec 5 plis de taille égale par cellule l'identité est exacte ; ici approximative car les tailles varient
    pooled = np.abs(np.bincount(ida, y) - np.bincount(ida, p)) / np.bincount(ida)
    L = {"a": ["a"]}; kind = {"a": "A"}
    pf = e.per_fold(p, y, cube, L, kind, None, folds)
    a = e.audit(p, y, cube, L)
    assert (a.z ** 2).mean() < 0.2            # groupé : dispersion très inférieure à 1, biais
    assert pf["phi_A_f"] > 0.5                # par pli : dispersion proche de 1
    assert pooled.max() < pf["MAE_A_f"]

def test_common_cells_same_for_all_methods():
    """Complément du 25/12 : avec un score de référence, toutes les méthodes sont auditées sur les mêmes cellules."""
    cube, G, y, p = toy(1200)
    L = {"Total": [], "a": ["a"], "b": ["b"], "axb": ["a", "b"]}
    q = np.clip(p * 0.2, 1e-4, 1)                      # score très bas : moins de cellules avec E >= 5
    w = (np.arange(len(y)) % 5 == 0).astype(float)     # un « pli » de 240 individus
    own_p, own_q = e.audit(p, y, cube, L, w=w), e.audit(q, y, cube, L, w=w)
    assert len(own_q) < len(own_p)                     # sans référence, les ensembles de cellules diffèrent
    fx_p, fx_q = e.audit(p, y, cube, L, w=w, ref=p), e.audit(q, y, cube, L, w=w, ref=p)
    assert list(zip(fx_p.level, fx_p.cell)) == list(zip(fx_q.level, fx_q.cell)) == list(zip(own_p.level, own_p.cell))
    assert np.allclose(fx_p.z, own_p.z)                # la référence auditée par elle-même : audit d'origine

def test_benjamini_yekutieli_is_more_conservative():
    cube, G, y, p = toy()
    a = e.audit(p, y, cube, {"a": ["a"], "b": ["b"], "axb": ["a", "b"]})
    assert a.flag.sum() > 0 and (a.flag_by <= a.flag).all()

def test_lbfgs_counter():
    cube, G, y, p = toy(500)
    e.LBFGS[:] = [0, 0]; e.CMC(lams=(1.0,)).fit(p, y, G)
    assert e.LBFGS == [1, 0]
