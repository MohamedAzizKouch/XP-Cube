"""XP-Cube, étude 2 : audit de calibration par cellule de cube et recalibration (voir PROTOCOLE.md).

Usage :
  python etude.py real  --data ibm|comma|saudi|adult|credit --reps R --out DIR
  python etude.py sim   --data ibm|comma|saudi --world lin|cat|int|gbm|gbmo --reps R --out DIR [--jobs J]
"""
import argparse, hashlib, json, os, sys, time, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logit
from scipy.stats import norm
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")

HERE = os.path.dirname(os.path.abspath(__file__))
IBM = os.environ.get("XP_IBM", os.path.join(HERE, "..", "data", "WA_Fn-UseC_-HR-Employee-Attrition.csv"))  # données du dépôt XP-Cube
COMMA = os.path.join(HERE, "data", "HR_comma_sep.csv")
SAUDI = os.path.join(HERE, "data", "saudi.csv")   # produit par prepare_saudi.py à partir du fichier Mendeley
ADULT = os.path.join(HERE, "data", "adult.csv")   # produits par fetch_openml.py (OpenML 1590 et 42477)
CREDIT = os.path.join(HERE, "data", "credit.csv")
SHA = {"saudi": "79930c51e34e220828f50527bd5d9fee1b717a8e4a2416132fb2254298029a3f", "ibm": "a5c31e38", "comma": "75c3fa1a5a31d0d13ec70365cd5e1bf2ac6e5fcb4493a7f8a59ddc91d84200e9",
       "adult": "8f970e20c9991979ec0a9ccb65ce97543d678709a2c6f8ef23f7fb32f40adddc",
       "credit": "952104664a60b6bb1a5bfc27de44de12c13d55cd9e43ce81d8ea0616bf884be8"}
NMIN, EMIN = 30, 5
EPS = 1e-6

# ---------------------------------------------------------------- données et cube
def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def load(name):
    """Renvoie (y, Xlin, Xcat, cube, attrsA, crosses, reserved)."""
    if name == "ibm":
        assert sha256(IBM).startswith(SHA["ibm"]), "empreinte IBM inattendue"
        d = pd.read_csv(IBM)
        y = (d.Attrition == "Yes").astype(int).values
        d = d.drop(columns=["Attrition", "EmployeeNumber", "EmployeeCount", "Over18", "StandardHours"])
        cube = pd.DataFrame({
            "Department": d.Department, "JobRole": d.JobRole, "JobLevel": d.JobLevel.astype(str),
            "Tenure": pd.cut(d.YearsAtCompany, [-1, 2, 5, 10, 100], labels=["0-2", "3-5", "6-10", "11+"]).astype(str),
            "OverTime": d.OverTime, "BusinessTravel": d.BusinessTravel, "StockOptionLevel": d.StockOptionLevel.astype(str),
            "Gender": d.Gender, "MaritalStatus": d.MaritalStatus,
            "AgeBand": pd.cut(d.Age, [0, 30, 40, 50, 100], labels=["<=30", "31-40", "41-50", ">50"]).astype(str),
            "EnvSat": d.EnvironmentSatisfaction.astype(str)})
        A = ["Department", "JobRole", "JobLevel", "Tenure", "OverTime", "BusinessTravel", "StockOptionLevel"]
        X = [("Department", "OverTime"), ("JobLevel", "OverTime"), ("JobRole", "OverTime"), ("Department", "Tenure")]
        R = ["Gender", "MaritalStatus", "AgeBand", "EnvSat"]
        Xlin = pd.get_dummies(d, drop_first=True).astype(float)   # ordinaux en entiers, nominaux en indicatrices
    elif name == "saudi":
        assert sha256(SAUDI) == SHA["saudi"], "empreinte saudi.csv inattendue"
        d = pd.read_csv(SAUDI)
        d = d[~d.drop(columns="ID").duplicated()].reset_index(drop=True)          # un doublon exact
        y = (d.Attrition == "Yes").astype(int).values
        yrs = {"Less than 5 years": 0, "From 5 to 10 years": 1, "From 11 to 15 years": 2, "From 16 to 20 years": 3,
               "From 21 to 25 years": 4, "From 26 to 30 years": 5, "From 31 to 35 years": 6}
        sal = {"Less than 5000": 0, "From 5000 to 10000": 1, "From 11000 to 15000": 2, "From 16000 to 20000": 3,
               "From 21000 to 25000": 4, "From 26000 to 30000": 5, "31000 - and more": 6}
        trn = {"I did not receive any training": 0, "From 1 to 3 training programs": 1, "From 4 to 6 training programs": 2,
               "From 7 training programs to more": 3}
        lmh = {"Low": 0, "Medium": 1, "High": 2, "Difficult": 0, "Easy": 2, "Close": 0, "Far": 2, "No": 0, "Sometimes": 1, "Yes": 2,
               "Not satisfied": 0, "Satisfied": 1, "Very satisfied": 2}
        age = {"21 to 30": 0, "31 to 40": 1, "41 to 50": 2, "51 to 60": 3}
        def top(s, n=20):                                              # petites modalités regroupées
            c = s.value_counts(); return s.where(s.map(c) >= n, "Other")
        ten = d.Years_experience_lastorganization.map(yrs)
        cube = pd.DataFrame({
            "Sector": top(d.Sector), "Department": top(d.Department),
            "Tenure": ten.clip(upper=3).map({0: "<5", 1: "5-10", 2: "11-15", 3: "16+"}),
            "Salary": d.MonthlySalary.map(sal).clip(upper=3).map({0: "<5k", 1: "5-10k", 2: "11-15k", 3: "16k+"}),
            "Training": d.Training_programs_During_last_three_years.map(trn).astype(str),
            "Gender": d.Gender, "AgeBand": d.Age, "MaritalStatus": d.Maritalstatus, "Degree": d.Academic_degree})
        A = ["Sector", "Department", "Tenure", "Salary", "Training"]
        X = [("Sector", "Tenure"), ("Department", "Tenure")]
        R = ["Gender", "AgeBand", "MaritalStatus", "Degree"]
        f = d.drop(columns=["ID", "Attrition", "JobTitle"])
        f["Age"] = f.Age.map(age); f["Years_Experience"] = f.Years_Experience.map(yrs); f["Years_experience_lastorganization"] = ten
        f["MonthlySalary"] = f.MonthlySalary.map(sal); f["Training_programs_During_last_three_years"] = f.Training_programs_During_last_three_years.map(trn)
        for c in ["Job_Support", "Emotional_Commitment", "Job_Engagement", "Distance_to_work", "Work_Live_Balance", "Physical_Stress",
                  "Psychological_Exhaustion", "Environment_Satisfaction", "Job_Satisfaction"]:
            f[c] = f[c].map(lmh)
        f["Sector"] = top(f.Sector); f["Department"] = top(f.Department)
        assert not f.select_dtypes("number").isna().any().any(), "modalité ordinale inconnue"
        Xlin = pd.get_dummies(f, drop_first=True).astype(float)       # ordinaux en entiers, nominaux en indicatrices
    elif name == "adult":
        # Adult (recensement américain de 1994, 48 842 lignes) : revenu > 50 000 $. Complément du 25/12 (PROTOCOLE.md).
        assert sha256(ADULT) == SHA["adult"], "empreinte adult.csv inattendue"
        d = pd.read_csv(ADULT).drop_duplicates().reset_index(drop=True)
        y = (d["class"] == ">50K").astype(int).values
        d = d.drop(columns=["class", "fnlwgt", "education"]).fillna("missing")   # education double education-num
        d["native-country"] = np.where(d["native-country"] == "United-States", "US", "other")
        edu = pd.cut(d["education-num"], [0, 8, 9, 10, 12, 13, 16], labels=["<HS", "HS", "some-college", "assoc", "bachelor", "graduate"]).astype(str)
        cube = pd.DataFrame({
            "Education": edu, "Occupation": d.occupation, "Workclass": d.workclass,
            "Hours": pd.cut(d["hours-per-week"], [0, 34, 40, 50, 100], labels=["<35", "35-40", "41-50", ">50"]).astype(str),
            "AgeBand": pd.cut(d.age, [0, 25, 35, 45, 55, 100], labels=["<=25", "26-35", "36-45", "46-55", ">55"]).astype(str),
            "Sex": d.sex, "Race": d.race, "Marital": d["marital-status"], "Native": d["native-country"]})
        A = ["Education", "Occupation", "Workclass", "Hours", "AgeBand"]
        X = [("Education", "AgeBand"), ("Occupation", "Hours"), ("Workclass", "Education")]
        R = ["Sex", "Race", "Marital", "Native"]
        Xlin = pd.get_dummies(d, drop_first=True).astype(float)       # âge, années d'études, heures : effets linéaires
    elif name == "credit":
        # Default of Credit Card Clients (Taïwan, 2005, 30 000 lignes, 29 965 sans doublons) : défaut de paiement le mois suivant.
        assert sha256(CREDIT) == SHA["credit"], "empreinte credit.csv inattendue"
        d = pd.read_csv(CREDIT).drop_duplicates().reset_index(drop=True)
        y = d.y.values.astype(int)
        d = d.drop(columns=["y"])
        # x1 plafond, x2 sexe, x3 études, x4 situation familiale, x5 âge, x6 état de paiement du dernier mois
        cube = pd.DataFrame({
            "PayStatus": d.x6.clip(lower=-1, upper=3).astype(str), "Education": d.x3.where(d.x3.isin([1, 2, 3]), 4).astype(str),
            "Limit": pd.qcut(d.x1, 5, labels=["Q1", "Q2", "Q3", "Q4", "Q5"]).astype(str),
            "AgeBand": pd.cut(d.x5, [0, 25, 35, 45, 100], labels=["<=25", "26-35", "36-45", ">45"]).astype(str),
            "Sex": d.x2.astype(str), "Marriage": d.x4.where(d.x4.isin([1, 2]), 3).astype(str),
            "PayPrev": d.x7.clip(lower=-1, upper=3).astype(str),
            "BillQ": pd.qcut(d.x12, 4, labels=["Q1", "Q2", "Q3", "Q4"]).astype(str)})
        A = ["PayStatus", "Education", "Limit", "AgeBand"]
        X = [("PayStatus", "Limit"), ("Education", "AgeBand"), ("PayStatus", "AgeBand")]
        R = ["Sex", "Marriage", "PayPrev", "BillQ"]
        Xlin = d.astype(float)                                        # tout en entiers, comme dans le fichier d'origine
    else:
        assert sha256(COMMA) == SHA["comma"], "empreinte HR_comma_sep inattendue"
        d = pd.read_csv(COMMA).drop_duplicates().reset_index(drop=True)
        y = d.left.values.astype(int)
        d = d.drop(columns=["left"])
        q = lambda s: pd.qcut(s, 4, labels=["Q1", "Q2", "Q3", "Q4"]).astype(str)
        cube = pd.DataFrame({
            "Department": d.Department, "salary": d.salary, "number_project": d.number_project.astype(str),
            "tenure": d.time_spend_company.clip(upper=7).astype(str),
            "Work_accident": d.Work_accident.astype(str), "promotion": d.promotion_last_5years.astype(str),
            "SatQ": q(d.satisfaction_level), "HoursQ": q(d.average_montly_hours), "EvalQ": q(d.last_evaluation)})
        A = ["Department", "salary", "number_project", "tenure"]
        X = [("Department", "salary"), ("salary", "number_project"), ("number_project", "tenure")]
        R = ["Work_accident", "promotion", "SatQ", "HoursQ", "EvalQ"]
        d = d.assign(salary=d.salary.map({"low": 0, "medium": 1, "high": 2}))  # ordinal en entier
        Xlin = pd.get_dummies(d, drop_first=True).astype(float)
    G = pd.get_dummies(cube[A].astype(str)).astype(float)
    Xcat = pd.concat([Xlin, G.add_prefix("cat_")], axis=1)
    return y, Xlin.values, Xcat.values, cube.reset_index(drop=True), A, X, R

def levels(A, X, R):
    L = {"Total": []}
    L.update({a: [a] for a in A}); L.update({f"{a}x{b}": [a, b] for a, b in X}); L.update({r: [r] for r in R})
    kind = {"Total": "T"}; kind.update({a: "A" for a in A}); kind.update({f"{a}x{b}": "X" for a, b in X}); kind.update({r: "R" for r in R})
    return L, kind

_IDS = {}
def cell_ids(cube, cols):
    key = (id(cube), tuple(cols))
    if key not in _IDS:
        _IDS[key] = _cell_ids(cube, cols)
    return _IDS[key]

def _cell_ids(cube, cols):
    if not cols:
        return np.zeros(len(cube), dtype=int)
    return cube[cols].astype(str).groupby(list(cols), sort=False).ngroup().values  # mêmes étiquettes que factorize, 500x plus rapide

# ---------------------------------------------------------------- modèles de base
class LR:
    def __init__(self, Cs=(0.01, 0.1, 1, 10), seed=0):
        self.Cs, self.seed = Cs, seed
    def fit(self, X, y):
        self.sc = StandardScaler().fit(X); Z = self.sc.transform(X)
        best = None
        for C in self.Cs:
            ll = []
            for a, b in StratifiedKFold(5, shuffle=True, random_state=self.seed).split(Z, y):
                m = LogisticRegression(C=C, max_iter=2000).fit(Z[a], y[a])
                ll.append(log_loss(y[b], m.predict_proba(Z[b])[:, 1], labels=[0, 1]))
            if best is None or np.mean(ll) < best[0]:
                best = (np.mean(ll), C)
        self.C = best[1]; self.m = LogisticRegression(C=self.C, max_iter=2000).fit(Z, y); return self
    def predict(self, X):
        return self.m.predict_proba(self.sc.transform(X))[:, 1]

class GBM:
    def __init__(self, seed=0):
        self.seed = seed
    def fit(self, X, y):
        self.m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, l2_regularization=1.0,
                                                early_stopping=False, random_state=self.seed).fit(X, y); return self
    def predict(self, X):
        return self.m.predict_proba(X)[:, 1]

def make_base(kind, seed):
    return GBM(seed) if kind == "GBM" else LR(seed=seed)

# ---------------------------------------------------------------- recalibrations
def lg(p):
    p = np.clip(p, EPS, 1 - EPS); return np.log(p / (1 - p))

class Platt:
    def fit(self, p, y, G=None):
        self.m = LogisticRegression(C=1e6, max_iter=1000).fit(lg(p)[:, None], y); return self
    def predict(self, p, G=None):
        return self.m.predict_proba(lg(p)[:, None])[:, 1]

class Iso:
    def fit(self, p, y, G=None):
        self.m = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(p, y); return self
    def predict(self, p, G=None):
        return np.clip(self.m.predict(p), 1e-4, 1 - 1e-4)

LBFGS = [0, 0]   # appels et échecs de convergence de L-BFGS depuis la dernière remise à zéro

def _ridge_logit(l, G, y, lam):
    """log-cotes = a + b*l + G@g, pénalité lam/2*||g||² (a, b libres)."""
    k = G.shape[1]
    def f(w):
        a, b, g = w[0], w[1], w[2:]
        eta = a + b * l + G @ g; p = expit(eta)
        ll = np.sum(np.logaddexp(0, eta) - y * eta) + 0.5 * lam * g @ g
        r = p - y
        return ll, np.concatenate([[r.sum(), r @ l], G.T @ r + lam * g])
    w0 = np.zeros(k + 2); w0[1] = 1.0
    r = minimize(f, w0, jac=True, method="L-BFGS-B", options={"maxiter": 500})
    LBFGS[0] += 1; LBFGS[1] += int(not r.success)     # contrôle de convergence (colonnes lbfgs_n et lbfgs_fail)
    return r.x

class CMC:
    """Recalibration régularisée par attributs du cube (décalage de log-cotes par modalité)."""
    def __init__(self, lams=(0.1, 0.3, 1, 3, 10, 30, 100), seed=0):
        self.lams, self.seed = lams, seed
    def fit(self, p, y, G):
        l = lg(p)
        if len(self.lams) == 1:
            self.lam = self.lams[0]
        else:
            sc = []
            for lam in self.lams:
                ll = []
                for a, b in StratifiedKFold(5, shuffle=True, random_state=self.seed).split(l, y):
                    w = _ridge_logit(l[a], G[a], y[a], lam)
                    ll.append(log_loss(y[b], expit(w[0] + w[1] * l[b] + G[b] @ w[2:]), labels=[0, 1]))
                sc.append(np.mean(ll))
            self.lam = self.lams[int(np.argmin(sc))]
        self.w = _ridge_logit(l, G, y, self.lam); return self
    def predict(self, p, G):
        return expit(self.w[0] + self.w[1] * lg(p) + G @ self.w[2:])

class MCB:
    """Multicalibration par boosting (variante log-cotes de Hébert-Johnson et al., 2018) sur des cellules données."""
    def __init__(self, eta=0.5, zmin=2.0, tmax=300, seed=0):
        self.eta, self.zmin, self.tmax, self.seed = eta, zmin, tmax, seed
    def _path(self, l, y, M, tmax):
        l = l.copy(); steps = []
        for _ in range(tmax):
            p = expit(l); r = M.T @ (y - p); v = M.T @ (p * (1 - p)) + 1e-9
            z = np.abs(r) / np.sqrt(v); j = int(np.argmax(z))
            if z[j] < self.zmin:
                break
            d = self.eta * r[j] / v[j]; l = l + d * M[:, j]; steps.append((j, d))
        return steps
    def fit(self, p, y, M):
        l = lg(p); rng = np.random.default_rng(self.seed)
        idx = rng.permutation(len(y)); h = idx[: int(0.3 * len(y))]; t = idx[int(0.3 * len(y)):]
        st = self._path(l[t], y[t], M[t], self.tmax)
        lh = l[h].copy(); best, bt = log_loss(y[h], expit(lh), labels=[0, 1]), 0
        for k, (j, d) in enumerate(st, 1):
            lh = lh + d * M[h, j]; s = log_loss(y[h], expit(lh), labels=[0, 1])
            if s < best - 1e-9:
                best, bt = s, k
        self.steps = self._path(l, y, M, bt) if bt > 0 else []
        return self
    def predict(self, p, M):
        l = lg(p)
        for j, d in self.steps:
            l = l + d * M[:, j]
        return expit(l)

def design(cube, A, X, idx_fit=None):
    """G : indicatrices des modalités de A ; M : indicatrices des cellules de A et des croisements (N >= 30 sur le fit)."""
    G = pd.get_dummies(cube[A].astype(str)).astype(float).values
    cols = []
    for a in A:
        cols.append(cube[a].astype(str))
    for a, b in X:
        cols.append(cube[a].astype(str) + "|" + cube[b].astype(str))
    M = pd.concat([pd.get_dummies(c, prefix=str(i)) for i, c in enumerate(cols)], axis=1).astype(float).values
    keep = M[idx_fit].sum(0) >= NMIN if idx_fit is not None else M.sum(0) >= NMIN
    return G, M[:, keep] if idx_fit is None else M

POST = ["none", "Platt", "Iso", "CMC", "CMC-np", "MCB"]

def one_fold(base_kind, Xtr, ytr, Xte, Gtr, Gte, Mtr, Mte, seed):
    """Scores du pli de test pour toutes les recalibrations ; tout est appris sur le pli d'entraînement."""
    inner = np.zeros(len(ytr))
    for a, b in StratifiedKFold(5, shuffle=True, random_state=seed).split(Xtr, ytr):
        inner[b] = make_base(base_kind, seed).fit(Xtr[a], ytr[a]).predict(Xtr[b])
    f = make_base(base_kind, seed).fit(Xtr, ytr); pte = f.predict(Xte)
    keep = Mtr.sum(0) >= NMIN; Mtr, Mte = Mtr[:, keep], Mte[:, keep]
    out = {"none": pte}
    out["Platt"] = Platt().fit(inner, ytr).predict(pte)
    out["Iso"] = Iso().fit(inner, ytr).predict(pte)
    c = CMC(seed=seed).fit(inner, ytr, Gtr); out["CMC"] = c.predict(pte, Gte)
    out["CMC-np"] = CMC(lams=(1e-6,)).fit(inner, ytr, Gtr).predict(pte, Gte)
    out["MCB"] = MCB(seed=seed).fit(inner, ytr, Mtr).predict(pte, Mte)
    info = {"C": getattr(f, "C", None), "lam": c.lam}
    return out, info

# ---------------------------------------------------------------- audit
def ece(p, y, b=10):
    o = np.argsort(p); bins = np.array_split(o, b)
    return sum(len(i) / len(p) * abs(y[i].mean() - p[i].mean()) for i in bins)

def audit(p, y, cube, L, truth=None, w=None, ref=None):
    """Audit par cellule ; w (0/1) restreint l'audit à un sous-ensemble (un pli de test) sans recalculer les cellules.
    ref : score de référence qui fixe les cellules auditées (N >= 30 et E_ref >= 5), le même pour toutes les méthodes ;
    sans ref, la règle du protocole s'applique au score audité lui-même (les cellules dépendent alors de la méthode)."""
    rows = []
    w = np.ones(len(p)) if w is None else np.asarray(w, dtype=float)
    for name, cols in L.items():
        g = cell_ids(cube, cols)
        N = np.bincount(g, w); O = np.bincount(g, w * y); E = np.bincount(g, w * p); V = np.bincount(g, w * p * (1 - p))
        T = np.bincount(g, w * truth) if truth is not None else None
        ok = (N >= NMIN) & ((E if ref is None else np.bincount(g, w * ref)) >= EMIN)
        for c in np.where(ok)[0]:
            rows.append((name, c, N[c], O[c], E[c], V[c], T[c] if T is not None else np.nan))
    a = pd.DataFrame(rows, columns=["level", "cell", "N", "O", "E", "V", "Tr"])
    a["z"] = (a.O - a.E) / np.sqrt(a.V)
    a["p"] = 2 * norm.sf(np.abs(a.z))
    m = len(a); r = a.p.rank(method="first"); a["bh"] = (a.p * m / r)
    a["bh"] = np.minimum.accumulate(a.bh.values[np.argsort(-r.values)])[np.argsort(np.argsort(-r.values))].clip(max=1)
    a["flag"] = a.bh < 0.05
    a["flag_by"] = a.bh * np.sum(1.0 / np.arange(1, m + 1)) < 0.05 if m else False   # Benjamini-Yekutieli (dépendance quelconque)
    return a

def summarize(a, kind):
    s = a.assign(mae=(a.O - a.E).abs() / a.N, tce=(a.E - a.Tr).abs() / a.N, z2=a.z ** 2).groupby("level").agg(
        K=("cell", "size"), MAE=("mae", "mean"), TCE=("tce", "mean"), phi=("z2", "mean"), nflag=("flag", "sum"))
    s["kind"] = s.index.map(kind)
    return s

def glob(p, y, truth=None):
    d = dict(brier=brier_score_loss(y, p), logloss=log_loss(y, np.clip(p, EPS, 1 - EPS)), auc=roc_auc_score(y, p), ece=ece(p, y))
    if truth is not None:
        d["mse_true"] = float(np.mean((p - truth) ** 2))
    return d

# ---------------------------------------------------------------- exécution sur un tirage
BASES = ["LR-lin", "LR-cat", "GBM"]

def run_split(y, Xlin, Xcat, cube, A, X, seed, bases, truth=None):
    G, M = design(cube, A, X, idx_fit=np.arange(len(y)))
    P = {(b, q): np.zeros(len(y)) for b in bases for q in POST}; infos = []
    for k, (tr, te) in enumerate(StratifiedKFold(5, shuffle=True, random_state=seed).split(Xlin, y)):
        for b in bases:
            Xb = Xcat if b == "LR-cat" else Xlin
            out, info = one_fold("GBM" if b == "GBM" else "LR", Xb[tr], y[tr], Xb[te], G[tr], G[te], M[tr], M[te], seed * 10 + k)
            for q in POST:
                P[(b, q)][te] = out[q]
            infos.append(dict(base=b, fold=k, **info))
    folds = np.zeros(len(y), dtype=int)
    for k, (tr, te) in enumerate(StratifiedKFold(5, shuffle=True, random_state=seed).split(Xlin, y)):
        folds[te] = k
    return P, infos, folds

def per_fold(p, y, cube, L, kind, truth, folds, ref=None):
    """Audit pli par pli : les prédictions d'un pli viennent d'un modèle indépendant de ses étiquettes.
    (Additionner les prédictions hors échantillon des 5 plis sur une cellule dont le modèle estime le taux
    donne mécaniquement E = O : l'audit groupé est biaisé vers une calibration parfaite.)"""
    acc = {}; cnt = {}
    for f in np.unique(folds):
        a = audit(p, y, cube, L, truth, w=(folds == f)); s = summarize(a, kind)
        for k_ in ["A", "X", "R"]:
            ss = s[s.kind == k_]
            for m, v in [("MAE", ss.MAE.mean()), ("phi", ss.phi.mean()), ("TCE", ss.TCE.mean())]:
                acc.setdefault(f"{m}_{k_}_f", []).append(v)
            cnt[f"flags_{k_}_f"] = cnt.get(f"flags_{k_}_f", 0) + int(ss["nflag"].sum())
            cnt[f"cells_{k_}_f"] = cnt.get(f"cells_{k_}_f", 0) + int(ss.K.sum())
        if truth is not None:
            bad = (a.E - a.Tr).abs() / a.N > 0.02
            for nm, v in [("true_bad_f", bad.sum()), ("hit_f", (a.flag & bad).sum()), ("false_flag_f", (a.flag & ~bad).sum()),
                          ("hit_by_f", (a.flag_by & bad).sum()), ("false_flag_by_f", (a.flag_by & ~bad).sum())]:
                cnt[nm] = cnt.get(nm, 0) + int(v)
        if ref is not None:    # mêmes mesures sur des cellules communes à toutes les méthodes (suffixe _fx)
            s = summarize(audit(p, y, cube, L, truth, w=(folds == f), ref=ref), kind)
            for k_ in ["A", "X", "R"]:
                ss = s[s.kind == k_]
                for m, v in [("MAE", ss.MAE.mean()), ("phi", ss.phi.mean()), ("TCE", ss.TCE.mean())]:
                    acc.setdefault(f"{m}_{k_}_fx", []).append(v)
                cnt[f"cells_{k_}_fx"] = cnt.get(f"cells_{k_}_fx", 0) + int(ss.K.sum())
    out = {k: float(np.nanmean(v)) for k, v in acc.items()}; out.update(cnt)
    return out

REF = ("LR-lin", "Platt")   # score de référence des cellules communes (le même que pour H4 et H5 dans analyse.py)

def evaluate(P, y, cube, L, kind, truth=None, folds=None):
    rows = []; ref = P.get(REF)
    for (b, q), p in P.items():
        a = audit(p, y, cube, L, truth); s = summarize(a, kind)
        g = glob(p, y, truth)
        for k_ in ["A", "X", "R"]:
            ss = s[s.kind == k_]
            g[f"MAE_{k_}"] = ss.MAE.mean(); g[f"phi_{k_}"] = ss.phi.mean(); g[f"TCE_{k_}"] = ss.TCE.mean()
            g[f"flags_{k_}"] = int(ss["nflag"].sum()); g[f"cells_{k_}"] = int(ss.K.sum())
        if truth is not None:   # signalements corrects : cellule vraiment décalée (|E-T|/N > 0,02 ou |T/N - E/N|)
            bad = (a.E - a.Tr).abs() / a.N > 0.02
            g["true_bad"] = int(bad.sum()); g["hit"] = int((a.flag & bad).sum()); g["false_flag"] = int((a.flag & ~bad).sum())
        if folds is not None:
            g.update(per_fold(p, y, cube, L, kind, truth, folds, ref=ref))
        rows.append(dict(base=b, post=q, **g))
    return pd.DataFrame(rows)

# ---------------------------------------------------------------- mondes simulés
def truth_world(world, y, Xlin, Xcat, cube, A, X, seed=12345):
    if world == "lin":
        eta = lg(LR(seed=seed).fit(Xlin, y).predict(Xlin))
    elif world in ("cat", "int"):
        eta = lg(LR(seed=seed).fit(Xcat, y).predict(Xcat))
        if world == "int":
            a, b = X[1] if len(X) > 1 else X[0]
            if "JobLevel" in A:
                a, b = "JobLevel", "OverTime"
            ids = cell_ids(cube, [a, b]); rng = np.random.default_rng(7)
            u = rng.choice([-0.8, 0.8], size=ids.max() + 1); sh = u[ids]; sh = sh - sh.mean()
            eta = eta + sh
    elif world == "gbm":
        eta = lg(np.clip(GBM(seed).fit(Xlin, y).predict(Xlin), 0.005, 0.995))
    elif world == "gbmo":   # complément du 25/12 : probabilités du GBM hors échantillon (5 plis), donc non surajustées
        p = np.zeros(len(y))
        for a, b in StratifiedKFold(5, shuffle=True, random_state=seed).split(Xlin, y):
            p[b] = GBM(seed).fit(Xlin[a], y[a]).predict(Xlin[b])
        eta = lg(np.clip(p, 0.005, 0.995))
    # recentrer l'intercept pour garder la prévalence réelle
    from scipy.optimize import brentq
    c = brentq(lambda c: expit(eta + c).mean() - y.mean(), -10, 10)
    return expit(eta + c)

def sim_rep(args):
    r, world, data, bases = args
    y0, Xlin, Xcat, cube, A, X, R = load(data)
    L, kind = levels(A, X, R)
    pt = truth_world(world, y0, Xlin, Xcat, cube, A, X)
    y = (np.random.default_rng(1000 + r).random(len(pt)) < pt).astype(int)
    LBFGS[:] = [0, 0]
    P, infos, folds = run_split(y, Xlin, Xcat, cube, A, X, seed=r, bases=bases, truth=pt)
    ev = evaluate(P, y, cube, L, kind, truth=pt, folds=folds); ev["rep"] = r
    ev["lbfgs_n"], ev["lbfgs_fail"] = LBFGS
    return ev

# ---------------------------------------------------------------- programmes
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["real", "sim"]); ap.add_argument("--data", default="ibm")
    ap.add_argument("--world", default="lin"); ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--start", type=int, default=0); ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--bases", default=",".join(BASES)); ap.add_argument("--out", required=True)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); bases = a.bases.split(",")
    t0 = time.time()
    if a.mode == "real":
        y, Xlin, Xcat, cube, A, X, R = load(a.data); L, kind = levels(A, X, R)
        allP, evs, infos = [], [], []
        for r in range(a.start, a.start + a.reps):
            LBFGS[:] = [0, 0]
            P, inf, folds = run_split(y, Xlin, Xcat, cube, A, X, seed=r, bases=bases)
            ev = evaluate(P, y, cube, L, kind, folds=folds); ev["rep"] = r; ev["lbfgs_n"], ev["lbfgs_fail"] = LBFGS; evs.append(ev)
            infos += [dict(rep=r, **i) for i in inf]; allP.append(P)
            np.savez_compressed(os.path.join(a.out, f"oof_{a.data}_r{r}.npz"), **{f"{b}|{q}": p for (b, q), p in P.items()}, y=y, folds=folds)
            print(f"rep {r} {time.time() - t0:.0f}s", flush=True)
        pd.concat(evs).to_csv(os.path.join(a.out, f"real_{a.data}_r{a.start}.csv"), index=False)
        pd.DataFrame(infos).to_csv(os.path.join(a.out, f"real_{a.data}_info_r{a.start}.csv"), index=False)
    else:
        from joblib import Parallel, delayed
        tasks = [(r, a.world, a.data, bases) for r in range(a.start, a.start + a.reps)]
        evs = Parallel(n_jobs=a.jobs)(delayed(sim_rep)(t) for t in tasks)
        ev = pd.concat(evs); ev["world"] = a.world; ev["data"] = a.data
        ev.to_csv(os.path.join(a.out, f"sim_{a.data}_{a.world}_r{a.start}.csv"), index=False)
    print(f"fini en {time.time() - t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()
