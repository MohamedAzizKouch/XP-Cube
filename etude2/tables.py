"""Tableaux LaTeX et données des figures à partir de out/run/analyse.  python tables.py out/run"""
import os, sys, json
import numpy as np, pandas as pd

RUN = sys.argv[1] if len(sys.argv) > 1 else "out/run"
A = os.path.join(RUN, "analyse"); T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "article", "gen"); os.makedirs(T, exist_ok=True)
f3 = lambda x: f"{x:.3f}"; f2 = lambda x: f"{x:.2f}"; f4 = lambda x: f"{x:.4f}"
NAME = {("LR-lin", "none"): "LR-lin", ("LR-lin", "Platt"): "LR-lin + Platt", ("LR-lin", "Iso"): "LR-lin + isotonic",
        ("LR-lin", "CMC"): "LR-lin + CMC", ("LR-lin", "CMC-np"): "LR-lin + CMC-np", ("LR-lin", "MCB"): "LR-lin + MCB",
        ("LR-cat", "none"): "LR-cat (retrained)", ("LR-cat", "Platt"): "LR-cat + Platt", ("LR-cat", "CMC"): "LR-cat + CMC",
        ("LR-cat", "MCB"): "LR-cat + MCB", ("GBM", "none"): "GBM", ("GBM", "Platt"): "GBM + Platt", ("GBM", "Iso"): "GBM + isotonic",
        ("GBM", "CMC"): "GBM + CMC", ("GBM", "MCB"): "GBM + MCB", ("ref", "B0"): "B0 base rate", ("ref", "B1-MDX"): "B1 dept.\\ rate (MDX)"}
ORDER = list(NAME)

def emit(name, s):
    open(os.path.join(T, name), "w", encoding="utf-8").write(s); print("écrit", name)

# ---- classification (énoncé : >= 3 algorithmes)
c = pd.read_csv(os.path.join(A, "classification.csv"))
rows = []
for data, lab in [("ibm", "IBM HR"), ("comma", "HR\\_comma\\_sep"), ("saudi", "Saudi")]:
    for key in [("ref", "B1-MDX"), ("LR-lin", "none"), ("LR-cat", "none"), ("GBM", "none"), ("LR-lin", "Platt"), ("LR-lin", "CMC"), ("LR-lin", "MCB")]:
        r = c[(c.data == data) & (c.base == key[0]) & (c.post == key[1])]
        if r.empty: continue
        r = r.iloc[0]
        if key[0] == "ref":
            rows.append(f"{lab} & {NAME[key]} & {f3(r.accuracy)} & -- & 0 & 0 & {f3(r.AUC)} \\\\")
        else:
            rows.append(f"{lab} & {NAME[key]} & {f3(r.accuracy)} & {f3(r.precision)} & {f3(r.recall)} & {f3(r.F1)} & {f3(r.AUC)}\\,$\\pm${r.AUC_sd:.3f} \\\\")
        lab = ""
    rows.append("\\midrule")
emit("tab_classif.tex", "\n".join(rows[:-1]))

# ---- données réelles : global + cellules
re_ = pd.read_csv(os.path.join(A, "reel_resume.csv"))
rows = []
for data, lab in [("ibm", "IBM HR (discovery, 10 rep.)"), ("comma", "HR\\_comma\\_sep (confirmatory, 3 rep.)"), ("saudi", "Saudi (external, real survey, 10 rep.)")]:
    rows.append(f"\\multicolumn{{11}}{{@{{}}l}}{{\\emph{{{lab}}}}} \\\\")
    for key in ORDER:
        r = re_[(re_.data == data) & (re_.base == key[0]) & (re_.post == key[1])]
        if r.empty: continue
        r = r.iloc[0]
        rows.append(f"{NAME[key]} & {f4(r.brier)} & {f3(r.auc)} & {f3(r.ece)} & {f3(r.MAE_A_f)} & {f2(r.phi_A_f)} & {f2(r.phi_A)} & {f3(r.MAE_X_f)} & {f2(r.phi_X_f)} & {f3(r.MAE_R_f)} & {f2(r.phi_R_f)} \\\\")
    rows.append("\\midrule")
emit("tab_reel.tex", "\n".join(rows[:-1]))

# ---- simulations
s = pd.read_csv(os.path.join(A, "sim_resume.csv"))
rows = []
W = {"lin": "W-lin", "cat": "W-cat", "int": "W-int", "gbm": "W-gbm"}
for data, lab in [("ibm", "IBM HR"), ("comma", "HR\\_comma\\_sep"), ("saudi", "Saudi")]:
    for w in ["lin", "cat", "int", "gbm"]:
        ss = s[(s.data == data) & (s.world == w)]
        if ss.empty: continue
        bases = [b for b in ["LR-lin", "LR-cat", "GBM"] if b in set(ss.base)]
        for b in bases:
            line = [f"{lab if (w == 'lin' and b == bases[0]) else ''}", f"{W[w] if b == bases[0] else ''}", b]
            for post in ["none", "Platt", "Iso", "CMC", "CMC-np", "MCB"]:
                r = ss[(ss.base == b) & (ss.post == post)]
                line.append(f"{100 * r.TCE_A_f.iloc[0]:.2f}" if len(r) else "--")
            r = ss[(ss.base == b) & (ss.post == "MCB")]; r0 = ss[(ss.base == b) & (ss.post == "CMC")]
            line.append(f"{100 * r0.TCE_X_f.iloc[0]:.2f} / {100 * r.TCE_X_f.iloc[0]:.2f}")
            rows.append(" & ".join(line) + " \\\\")
        rows.append("\\cmidrule{2-10}" if w != "gbm" else "")
    rows.append("\\midrule")
emit("tab_sim.tex", "\n".join([r for r in rows[:-1] if r]))

# ---- hypothèses (version corrigée en premier, préregistrée ensuite)
h = pd.read_csv(os.path.join(A, "hypotheses.csv"))
NB = int(os.environ.get("XP_B", 2000))  # nombre de tirages du bootstrap
D = {"ibm": "IBM HR", "comma": "HR\\_comma\\_sep", "saudi": "Saudi"}
rows = []
for ver in ["par pli (corrigé)", "groupé (préregistré)"]:
    hh = h[h.ver == ver]
    if hh.empty: continue
    rows.append(f"\\multicolumn{{8}}{{@{{}}l}}{{\\emph{{{'Per-fold audit (primary, declared deviation)' if ver.startswith('par') else 'Pooled audit (preregistered metric, biased)'}}}}} \\\\")
    for _, r in hh.sort_values(["h", "data", "world"]).iterrows():
        if r.world == "réel":   # intervalle bootstrap « basique » (2*est - q) : le percentile est décalé pour un MAE
            r = r.copy(); r["lo"], r["hi"] = 2 * r.est - r.hi, 2 * r.est - r.lo
        rows.append(f"{r.h} & {D[r.data]} & {W.get(r.world, 'real')} & {100 * r.est:+.2f} & [{100 * r.lo:+.2f}; {100 * r.hi:+.2f}] & {r.ratio:.2f} & {(r.p_holm and f'{r.p_holm:.2g}') or ('$<$'+str(round(1/NB,4)))} & {'yes' if r.verdict == 'confirmée' else 'no'} \\\\")
    rows.append("\\midrule")
emit("tab_hyp.tex", "\n".join(rows[:-1]))

# ---- figure entonnoir (IBM, LR-lin + Platt contre CMC) : O-E en fonction de E
for data in ["ibm", "comma", "saudi"]:
    for m in ["LR-lin_Platt", "LR-lin_CMC", "LR-cat_none", "LR-lin_MCB"]:
        p = os.path.join(A, f"cellules_{data}_{m}.csv")
        if not os.path.exists(p): continue
        a = pd.read_csv(p); a = a[a.level != "Total"]
        a["d"] = a.O - a.E; a["band"] = 1.96 * np.sqrt(a.V)
        a[["level", "kind", "E", "d", "band", "z", "flag"]].assign(flag=a.flag.astype(int)).to_csv(os.path.join(T, f"funnel_{data}_{m}.csv"), index=False)
# ---- ROC (répétition 0), sous-échantillonnée
for data in ["ibm", "comma", "saudi"]:
    p = os.path.join(A, f"roc_{data}.npz")
    if not os.path.exists(p): continue
    z = np.load(p)
    for k in z.files:
        fpr, tpr = z[k]; idx = np.unique(np.linspace(0, len(fpr) - 1, 120).astype(int))
        pd.DataFrame({"fpr": fpr[idx], "tpr": tpr[idx]}).to_csv(os.path.join(T, f"roc_{data}_{k.replace('|', '_')}.csv"), index=False)
ex = json.load(open(os.path.join(A, "exploratoire.json")))
emit("explo.json", json.dumps(ex, indent=1))

# ---- barres des simulations : TCE_A par pli (en points de pourcentage)
rows = []
for data in ["ibm", "comma", "saudi"]:
    for w in ["lin", "cat", "int", "gbm"]:
        ss = s[(s.data == data) & (s.world == w)]
        if ss.empty: continue
        g = lambda b, q: 100 * ss[(ss.base == b) & (ss.post == q)].TCE_A_f.iloc[0]
        gx = lambda b, q: 100 * ss[(ss.base == b) & (ss.post == q)].TCE_X_f.iloc[0]
        b0 = "GBM" if w == "gbm" else "LR-lin"
        ref = ("GBM", "none") if w == "gbm" else ("LR-cat", "none")
        rows.append(dict(data=data, world=W[w], platt=g(b0, "Platt"), cmc=g(b0, "CMC"), mcb=g(b0, "MCB"), retrain=g(*ref) if w != "gbm" else g("LR-lin", "CMC"),
                         platt_x=gx(b0, "Platt"), cmc_x=gx(b0, "CMC"), mcb_x=gx(b0, "MCB")))
pd.DataFrame(rows).round(3).to_csv(os.path.join(T, "bars_sim.csv"), index=False)
print(pd.DataFrame(rows).round(2).to_string())

# ---- matrices de confusion au seuil 0,5 (moyenne par répétition, sur toutes les prédictions hors échantillon)
import glob
rows = []
for data, lab in [("ibm", "IBM HR"), ("comma", "HR\\_comma\\_sep"), ("saudi", "Saudi")]:
    fs = sorted(glob.glob(os.path.join(RUN, f"oof_{data}_r*.npz")))
    for key in ["LR-lin|none", "LR-cat|none", "GBM|none", "LR-lin|CMC", "LR-lin|MCB"]:
        m = np.zeros(4)
        for f in fs:
            z = np.load(f); y = z["y"].astype(int); yh = (z[key] >= 0.5).astype(int)
            m += [((y == 0) & (yh == 0)).sum(), ((y == 0) & (yh == 1)).sum(), ((y == 1) & (yh == 0)).sum(), ((y == 1) & (yh == 1)).sum()]
        m /= len(fs)
        b, q = key.split("|")
        rows.append(f"{lab} & {NAME[(b, q)]} & {m[0]:.0f} & {m[1]:.0f} & {m[2]:.0f} & {m[3]:.0f} \\\\"); lab = ""
    rows.append("\\midrule")
emit("tab_confusion.tex", "\n".join(rows[:-1]))

# ---- tableau réel condensé pour l'article (le complet va dans le supplément)
MAIN = [("LR-lin", "none"), ("LR-lin", "Platt"), ("LR-lin", "CMC"), ("LR-lin", "MCB"), ("LR-cat", "none"), ("GBM", "none"), ("GBM", "Platt"), ("GBM", "CMC"), ("ref", "B1-MDX")]
rows = []
for data, lab in [("ibm", "IBM HR"), ("comma", "HR\\_comma\\_sep"), ("saudi", "Saudi (real)")]:
    first = True
    for key in MAIN:
        r = re_[(re_.data == data) & (re_.base == key[0]) & (re_.post == key[1])]
        if r.empty: continue
        r = r.iloc[0]
        rows.append(f"{lab if first else ''} & {NAME[key]} & {f3(r.auc)} & {f3(r.ece)} & {f3(r.MAE_A_f)} & {f2(r.phi_A_f)} & {f2(r.phi_A)} & {f2(r.phi_X_f)} & {f2(r.phi_R_f)} \\\\"); first = False
    rows.append("\\midrule")
emit("tab_reel_main.tex", "\n".join(rows[:-1]))
