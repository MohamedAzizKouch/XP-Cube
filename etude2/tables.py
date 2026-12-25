"""Tableaux LaTeX et données des figures à partir de out/run2/analyse.  python tables.py out/run
(scores des jeux d'origine dans out/run, compléments du 25/12 dans out/run2 ; XP_RUN2 et XP_B modifient les défauts)"""
import os, sys, json
import numpy as np, pandas as pd

RUN = sys.argv[1] if len(sys.argv) > 1 else "out/run"
RUN2 = os.environ.get("XP_RUN2", "out/run2")
A = os.environ.get("XP_OUT", os.path.join(RUN2, "analyse")); T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "article", "gen"); os.makedirs(T, exist_ok=True)
f3 = lambda x: f"{x:.3f}"; f2 = lambda x: f"{x:.2f}"; f4 = lambda x: f"{x:.4f}"
NAME = {("LR-lin", "none"): "LR-lin", ("LR-lin", "Platt"): "LR-lin + Platt", ("LR-lin", "Iso"): "LR-lin + isotonic",
        ("LR-lin", "CMC"): "LR-lin + CMC", ("LR-lin", "CMC-np"): "LR-lin + CMC-np", ("LR-lin", "MCB"): "LR-lin + MCB",
        ("LR-cat", "none"): "LR-cat (retrained)", ("LR-cat", "Platt"): "LR-cat + Platt", ("LR-cat", "CMC"): "LR-cat + CMC",
        ("LR-cat", "MCB"): "LR-cat + MCB", ("GBM", "none"): "GBM", ("GBM", "Platt"): "GBM + Platt", ("GBM", "Iso"): "GBM + isotonic",
        ("GBM", "CMC"): "GBM + CMC", ("GBM", "MCB"): "GBM + MCB", ("ref", "B0"): "B0 base rate", ("ref", "B1-MDX"): "B1 dept.\\ rate (MDX)"}
ORDER = list(NAME)

DATA3 = [("ibm", "IBM HR"), ("comma", "HR\\_comma\\_sep"), ("saudi", "Saudi"), ("credit", "Credit"), ("adult", "Adult")]

def emit(name, s):
    open(os.path.join(T, name), "w", encoding="utf-8").write(s); print("écrit", name)

# ---- classification (énoncé : >= 3 algorithmes)
c = pd.read_csv(os.path.join(A, "classification.csv"))
rows = []
for data, lab in DATA3:
    for key in [("ref", "B1-MDX"), ("LR-lin", "none"), ("LR-cat", "none"), ("GBM", "none"), ("LR-lin", "Platt"), ("LR-lin", "CMC"), ("LR-lin", "MCB")]:
        r = c[(c.data == data) & (c.base == key[0]) & (c.post == key[1])]
        if r.empty: continue
        r = r.iloc[0]
        if key[0] == "ref" and r.recall == 0:      # B1 ne prédit aucun positif au seuil 0,5 : précision indéfinie
            rows.append(f"{lab} & {NAME[key]} & {f3(r.accuracy)} & -- & 0 & 0 & {f3(r.AUC)} \\\\")
        else:
            rows.append(f"{lab} & {NAME[key]} & {f3(r.accuracy)} & {f3(r.precision)} & {f3(r.recall)} & {f3(r.F1)} & {f3(r.AUC)}\\,$\\pm${r.AUC_sd:.3f} \\\\")
        lab = ""
    rows.append("\\midrule")
emit("tab_classif.tex", "\n".join(rows[:-1]))

# ---- données réelles : global + cellules
re_ = pd.read_csv(os.path.join(A, "reel_resume.csv"))
rows = []
for data, lab in [("ibm", "IBM HR (discovery, 10 rep.)"), ("comma", "HR\\_comma\\_sep (confirmatory, 3 rep.)"), ("saudi", "Saudi (external, real survey, 10 rep.)"),
                  ("credit", "Credit (real, 29\\,965 rows, exploratory, 3 rep.)"), ("adult", "Adult (real, 48\\,790 rows, exploratory, 3 rep.)")]:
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
W = {"lin": "W-lin", "cat": "W-cat", "int": "W-int", "gbm": "W-gbm", "gbmo": "W-gbm-oof"}
for data, lab in DATA3:
    for w in ["lin", "cat", "int", "gbm", "gbmo"]:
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
        rows.append("\\cmidrule{2-10}" if w != "gbmo" else "")
    rows.append("\\midrule")
emit("tab_sim.tex", "\n".join([r for r in rows[:-1] if r]))
if "TCE_A_fx" in s:
    rows = []
    for data, lab in DATA3:
        for w in ["lin", "cat", "int", "gbm", "gbmo"]:
            ss = s[(s.data == data) & (s.world == w)]
            if ss.empty: continue
            bases = [b for b in ["LR-lin", "LR-cat", "GBM"] if b in set(ss.base)]
            for b in bases:
                line = [f"{lab if (w == 'lin' and b == bases[0]) else ''}", f"{W[w] if b == bases[0] else ''}", b]
                for post in ["none", "Platt", "Iso", "CMC", "CMC-np", "MCB"]:
                    r = ss[(ss.base == b) & (ss.post == post)]
                    line.append(f"{100 * r.TCE_A_fx.iloc[0]:.2f}" if len(r) else "--")
                r = ss[(ss.base == b) & (ss.post == "MCB")]; r0 = ss[(ss.base == b) & (ss.post == "CMC")]
                line.append(f"{100 * r0.TCE_X_fx.iloc[0]:.2f} / {100 * r.TCE_X_fx.iloc[0]:.2f}")
                rows.append(" & ".join(line) + " \\\\")
            rows.append("\\cmidrule{2-10}" if w != "gbmo" else "")
        rows.append("\\midrule")
    emit("tab_sim_fx.tex", "\n".join([r for r in rows[:-1] if r]))

# ---- hypothèses (version corrigée en premier, préregistrée ensuite)
h = pd.read_csv(os.path.join(A, "hypotheses.csv"))
NB = int(os.environ.get("XP_B", 2000))  # nombre de tirages du bootstrap
D = {"ibm": "IBM HR", "comma": "HR\\_comma\\_sep", "saudi": "Saudi"}
rows = []
VLAB = {"par pli (corrigé)": "Fold-wise audit, method-specific cells (primary, declared deviation)",
        "par pli, cellules communes": "Fold-wise audit, common cells (sensitivity analysis, added after the runs)",
        "groupé (préregistré)": "Pooled audit (metric of the protocol, biased)"}
def fmt_p(p):
    return "$<$0.001" if p < 0.001 else f"{p:.2g}"
def basic(r):   # données réelles : intervalle bootstrap « basique » (2*est - q) ; le percentile est décalé pour un MAE
    if r.world == "réel":
        r = r.copy(); r["lo"], r["hi"] = 2 * r.est - r.hi, 2 * r.est - r.lo
    return r
rows = []
for ver in ["par pli (corrigé)", "par pli, cellules communes", "groupé (préregistré)"]:
    hh = h[h.ver == ver]
    if hh.empty: continue
    rows.append(f"\\multicolumn{{8}}{{@{{}}l}}{{\\emph{{{VLAB[ver]}}}}} \\\\")
    for _, r in hh.sort_values(["h", "data", "world"]).iterrows():
        r = basic(r)
        rows.append(f"{r.h} & {D[r.data]} & {W.get(r.world, 'real')} & {100 * r.est:+.2f} & [{100 * r.lo:+.2f}; {100 * r.hi:+.2f}] & {r.ratio:.2f} & {fmt_p(r.p_holm)} & {'yes' if r.verdict == 'confirmée' else 'no'} \\\\")
    rows.append("\\midrule")
emit("tab_hyp_full.tex", "\n".join(rows[:-1]))
rows = []; k4 = ["h", "data", "world"]
hp = h[h.ver == "par pli (corrigé)"].merge(h[h.ver == "par pli, cellules communes"][k4 + ["ratio", "p_holm", "verdict"]], on=k4, how="left", suffixes=("", "_c"))
for _, r in hp.sort_values(k4).iterrows():
    r = basic(r)
    com = f"{r.ratio_c:.2f} & {fmt_p(r.p_holm_c)} & {'yes' if r.verdict_c == 'confirmée' else 'no'}" if not pd.isna(r.ratio_c) else "-- & -- & --"
    rows.append(f"{r.h} & {D[r.data]} & {W.get(r.world, 'real')} & {100 * r.est:+.2f} & [{100 * r.lo:+.2f}; {100 * r.hi:+.2f}] & {r.ratio:.2f} & {fmt_p(r.p_holm)} & {'yes' if r.verdict == 'confirmée' else 'no'} & {com} \\\\")
emit("tab_hyp.tex", "\n".join(rows))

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
    for w in ["lin", "cat", "int", "gbm", "gbmo"]:
        ss = s[(s.data == data) & (s.world == w)]
        if ss.empty: continue
        g = lambda b, q: 100 * ss[(ss.base == b) & (ss.post == q)].TCE_A_f.iloc[0]
        gx = lambda b, q: 100 * ss[(ss.base == b) & (ss.post == q)].TCE_X_f.iloc[0]
        b0 = "GBM" if w in ("gbm", "gbmo") else "LR-lin"
        ref = ("GBM", "none") if w in ("gbm", "gbmo") else ("LR-cat", "none")
        rows.append(dict(data=data, world=W[w], platt=g(b0, "Platt"), cmc=g(b0, "CMC"), mcb=g(b0, "MCB"), retrain=g(*ref) if w not in ("gbm", "gbmo") else g("LR-lin", "CMC"),
                         platt_x=gx(b0, "Platt"), cmc_x=gx(b0, "CMC"), mcb_x=gx(b0, "MCB")))
pd.DataFrame(rows).round(3).to_csv(os.path.join(T, "bars_sim.csv"), index=False)
print(pd.DataFrame(rows).round(2).to_string())

# ---- matrices de confusion au seuil 0,5 (moyenne par répétition, sur toutes les prédictions hors échantillon)
import glob
rows = []
for data, lab in DATA3:
    fs = sorted(glob.glob(os.path.join(RUN, f"oof_{data}_r*.npz")) or glob.glob(os.path.join(RUN2, f"oof_{data}_r*.npz")))
    if not fs: continue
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
MAIN = [("LR-lin", "none"), ("LR-lin", "Platt"), ("LR-lin", "CMC"), ("LR-lin", "MCB"), ("LR-cat", "none"), ("GBM", "none")]
rows = []
for data, lab in [("comma", "HR\\_comma\\_sep"), ("credit", "Credit (real)"), ("adult", "Adult (real)"), ("ibm", "IBM HR"), ("saudi", "Saudi (real)")]:
    first = True
    for key in MAIN:
        r = re_[(re_.data == data) & (re_.base == key[0]) & (re_.post == key[1])]
        if r.empty: continue
        r = r.iloc[0]
        rows.append(f"{lab if first else ''} & {NAME[key]} & {f3(r.auc)} & {f3(r.ece)} & {f3(r.MAE_A_f)} & {f2(r.phi_A_f)} & {f2(r.phi_A)} & {f2(r.phi_X_f)} & {f2(r.phi_R_f)} \\\\"); first = False
    rows.append("\\midrule")
emit("tab_reel_main.tex", "\n".join(rows[:-1]))

# ---- nombres cités dans les paragraphes ajoutés le 25/12 : macros LaTeX, pour que le texte suive les sorties
N = {}
def put(name, val, fmt="{:.2f}"):
    N[name] = fmt.format(val) if not isinstance(val, str) else val
for data, tag in [("credit", "Credit"), ("adult", "Adult")]:
    rr = re_[re_.data == data]
    if rr.empty: continue
    g = lambda b, q, c: rr[(rr.base == b) & (rr.post == q)][c].iloc[0]
    put(f"n{tag}EceLin", g("LR-lin", "none", "ece"), "{:.3f}"); put(f"n{tag}EceCmc", g("LR-lin", "CMC", "ece"), "{:.3f}")
    put(f"n{tag}AucLin", g("LR-lin", "none", "auc"), "{:.3f}"); put(f"n{tag}AucCmc", g("LR-lin", "CMC", "auc"), "{:.3f}")
    put(f"n{tag}AucCat", g("LR-cat", "none", "auc"), "{:.3f}"); put(f"n{tag}AucGbm", g("GBM", "none", "auc"), "{:.3f}")
    for q, t_ in [("none", "Lin"), ("Platt", "Platt"), ("Iso", "Iso"), ("CMC", "Cmc"), ("MCB", "Mcb")]:
        put(f"n{tag}Phi{t_}", g("LR-lin", q, "phi_A_f")); put(f"n{tag}Mae{t_}", 100 * g("LR-lin", q, "MAE_A_f"), "{:.1f}")
        put(f"n{tag}PhiX{t_}", g("LR-lin", q, "phi_X_f")); put(f"n{tag}PhiR{t_}", g("LR-lin", q, "phi_R_f"))
    put(f"n{tag}PhiCat", g("LR-cat", "none", "phi_A_f")); put(f"n{tag}PhiGbm", g("GBM", "none", "phi_A_f")); put(f"n{tag}PhiGbmCmc", g("GBM", "CMC", "phi_A_f"))
    put(f"n{tag}PoolCat", g("LR-cat", "none", "phi_A"), "{:.3f}"); put(f"n{tag}PoolCmc", g("LR-lin", "CMC", "phi_A"), "{:.2f}"); put(f"n{tag}PoolLin", g("LR-lin", "none", "phi_A"), "{:.0f}")
    put(f"n{tag}FlagsPlatt", g("LR-lin", "Platt", "flags_A_f"), "{:.0f}"); put(f"n{tag}FlagsCmc", g("LR-lin", "CMC", "flags_A_f"), "{:.1f}"); put(f"n{tag}Cells", g("LR-lin", "Platt", "cells_A_f"), "{:.0f}")
    for wh in "AXR":
        k = f"{data}_explo_LR-lin_CMC_vs_Platt_{wh}"
        if k in ex:   # intervalle basique, en points
            v = ex[k]; put(f"n{tag}Ratio{wh}", v["ratio"]); put(f"n{tag}Diff{wh}", f"{100 * v['est']:.2f}".replace("-", "$-$"))
            put(f"n{tag}Ci{wh}", f"[{100 * (2 * v['est'] - v['hi']):.2f}; {100 * (2 * v['est'] - v['lo']):.2f}]".replace("-", "$-$"))
    k = f"{data}_explo_CMC_vs_LRcat_A_perfold"
    if k in ex:
        v = ex[k]; put(f"n{tag}VsCat", 100 * v["est"], "{:.2f}"); put(f"n{tag}VsCatCi", f"[{100 * (2 * v['est'] - v['hi']):.2f}; {100 * (2 * v['est'] - v['lo']):.2f}]".replace("-", "$-$"))
for data, tag in [("ibm", "Ibm"), ("comma", "Comma"), ("saudi", "Saudi")]:   # réentraîner (LR-cat) contre recalibrer (CMC), niveaux de A
    k = f"{data}_explo_CMC_vs_LRcat_A_perfold"
    if k in ex:
        v = ex[k]; put(f"n{tag}VsCat", 100 * v["est"], "{:.2f}"); put(f"n{tag}VsCatCi", f"[{100 * (2 * v['est'] - v['hi']):.2f}; {100 * (2 * v['est'] - v['lo']):.2f}]".replace("-", "$-$"))
# mondes GBM
for w, tag in [("gbm", "Gbm"), ("gbmo", "Gbmo")]:
    ss = s[(s.data == "ibm") & (s.world == w)]
    if ss.empty: continue
    for q, t_ in [("none", "None"), ("Platt", "Platt"), ("CMC", "Cmc"), ("MCB", "Mcb")]:
        put(f"n{tag}{t_}", 100 * ss[(ss.base == "GBM") & (ss.post == q)].TCE_A_f.iloc[0])
    put(f"n{tag}LinCmc", 100 * ss[(ss.base == "LR-lin") & (ss.post == "CMC")].TCE_A_f.iloc[0])
    put(f"n{tag}Rep", int(ss.n_rep.max()), "{:d}")
# fiabilité de l'audit : faux signalements par tirage dans W-lin (BH et BY), puissance dans W-cat sur HR_comma_sep
for data, tag in [("ibm", "Ibm"), ("comma", "Comma"), ("saudi", "Saudi")]:
    r = s[(s.data == data) & (s.world == "lin") & (s.base == "LR-lin") & (s.post == "none")]   # comme dans la première version de l'article
    if len(r) and "false_flag_by_f" in r:
        put(f"nFalse{tag}Bh", r.false_flag_f.iloc[0]); put(f"nFalse{tag}By", r.false_flag_by_f.iloc[0])
r = s[(s.data == "comma") & (s.world == "cat") & (s.base == "LR-lin") & (s.post == "Platt")]
if len(r) and "hit_by_f" in r:
    put("nPowBh", 100 * r.hit_f.iloc[0] / r.true_bad_f.iloc[0], "{:.0f}"); put("nPowBy", 100 * r.hit_by_f.iloc[0] / r.true_bad_f.iloc[0], "{:.0f}")
    put("nPowFalseBh", r.false_flag_f.iloc[0], "{:.1f}"); put("nPowFalseBy", r.false_flag_by_f.iloc[0], "{:.1f}")
# reproductibilité de la seconde exécution et convergence
rp_ = ex.get("repro_sim", {})
if rp_:
    put("nReproRows", f"{rp_['lignes_communes']:,}".replace(",", "\\,")); put("nReproCols", rp_["colonnes"], "{:d}")
    put("nReproMax", "0" if rp_["ecart_max"] == 0 else f"{rp_['ecart_max']:.1e}")
    put("nLbfgsCalls", f"{rp_['lbfgs_appels']:,}".replace(",", "\\,")); put("nLbfgsFail", rp_["lbfgs_echecs"], "{:d}")
# hypothèses : nombre de confirmées par version
for ver, tag in [("par pli (corrigé)", "Prim"), ("par pli, cellules communes", "Comm"), ("groupé (préregistré)", "Pool")]:
    hh = h[h.ver == ver]
    if len(hh): put(f"nConf{tag}", int((hh.verdict == "confirmée").sum()), "{:d}"); put(f"nTests{tag}", len(hh), "{:d}")
import re, glob as _g
used = set()
for f in _g.glob(os.path.join(os.path.dirname(T), "*.tex")):
    used |= set(re.findall(r"\\(n[A-Z][A-Za-z]+)", open(f, encoding="utf-8").read()))
manq = sorted(used - set(N))
if manq: print("ATTENTION, macros sans valeur (sorties incomplètes) :", manq)
for k in manq: N[k] = "\\textbf{??}"
emit("nums.tex", "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in N.items()) + "\n")
