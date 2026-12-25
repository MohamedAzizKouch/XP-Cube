"""Explicabilite SHAP du modele retenu (regression logistique, protocole B) sur le test final.
- LinearExplainer (exact pour un modele lineaire, perturbation interventionnelle, fond = apprentissage), echelle : log-odds
- verifie l'additivite : base + somme des phi = sortie brute (log-odds) ; sigmoide = probabilite brute
- resomme les colonnes one-hot par variable d'origine (30 variables, comme Jia)
- exporte la table FactAttribution (employe x variable) et des resumes par variable et par departement
Usage : python protocole_C_shap.py <csv_IBM> <dossier_B> <dossier_sortie>
"""
import sys, os, json, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
import shap
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv, dirB, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
SEED = 42
prm = json.load(open(f"{dirB}/protocoleB_final.json"))["choix"]["params"]

raw = pd.read_csv(csv)
y = (raw["Attrition"] == "Yes").astype(int)
Xo = raw.drop(columns=["Attrition", "EmployeeCount", "StandardHours", "Over18", "EmployeeNumber"])
Xo["Gender"] = (Xo["Gender"] == "Male").astype(int); Xo["OverTime"] = (Xo["OverTime"] == "Yes").astype(int)
nominal = ["BusinessTravel", "Department", "EducationField", "JobRole", "MaritalStatus"]
X = pd.get_dummies(Xo, columns=nominal, dtype=int)
origine = {c: (next(n for n in nominal if c.startswith(n + "_")) if any(c.startswith(n + "_") for n in nominal) else c) for c in X.columns}
variables = sorted(set(origine.values()))
assert len(variables) == 30
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=SEED)

sc = StandardScaler().fit(Xtr)
lr = LogisticRegression(solver="liblinear", max_iter=1000, random_state=SEED, C=prm["m__C"], penalty=prm["m__penalty"]).fit(sc.transform(Xtr), ytr)
Ztr, Zte = sc.transform(Xtr), sc.transform(Xte)
expl = shap.LinearExplainer(lr, shap.maskers.Independent(Ztr, max_samples=len(Ztr)))                      # interventional, independance des variables supposee
phi = expl.shap_values(Zte)
base = float(np.ravel(expl.expected_value)[0])
logit = lr.decision_function(Zte)
err_add = float(np.abs(base + phi.sum(1) - logit).max())
err_p = float(np.abs(1 / (1 + np.exp(-logit)) - lr.predict_proba(Zte)[:, 1]).max())
err_base = abs(base - float(lr.decision_function(Ztr).mean()))
assert err_base < 1e-8, err_base   # fond = tout l'apprentissage (pas de sous-echantillonnage)
assert err_add < 1e-8 and err_p < 1e-12, (err_add, err_p)

# resommation par variable d'origine
P = pd.DataFrame(phi, columns=X.columns).T.groupby(origine).sum().T      # 441 x 30
assert np.allclose(base + P.sum(1).values, logit)
emp = raw.loc[Xte.index, "EmployeeNumber"].values; dep = raw.loc[Xte.index, "Department"].values

FAM = {"Rémunération": ["MonthlyIncome", "DailyRate", "HourlyRate", "MonthlyRate", "PercentSalaryHike", "StockOptionLevel"],
       "Satisfaction et climat": ["EnvironmentSatisfaction", "JobSatisfaction", "RelationshipSatisfaction", "WorkLifeBalance", "JobInvolvement"],
       "Carrière et ancienneté": ["JobLevel", "JobRole", "YearsAtCompany", "YearsInCurrentRole", "YearsSinceLastPromotion", "YearsWithCurrManager",
                                  "TotalWorkingYears", "NumCompaniesWorked", "TrainingTimesLastYear", "PerformanceRating"],
       "Conditions de travail": ["OverTime", "BusinessTravel", "DistanceFromHome", "Department"],
       "Profil": ["Age", "Gender", "MaritalStatus", "Education", "EducationField"]}
fam = {v: f for f, vs in FAM.items() for v in vs}
assert set(fam) == set(variables), set(variables) ^ set(fam)

long = P.assign(EmployeeNumber=emp).melt(id_vars="EmployeeNumber", var_name="Variable", value_name="PhiLogOdds")
long["AbsPhi"] = long.PhiLogOdds.abs(); long["Famille"] = long.Variable.map(fam); long["EchelleSortie"] = "log-odds (avant calibration)"
long.to_csv(f"{out}/FactAttribution.csv", index=False)
assert len(long) == 441 * 30 and (long.groupby("EmployeeNumber").size() == 30).all()

glob = pd.DataFrame({"mean_abs": P.abs().mean(), "mean_signed": P.mean()}).assign(Famille=lambda d: d.index.map(fam)).sort_values("mean_abs", ascending=False)
glob.to_csv(f"{out}/shap_global.csv")
rows = []
for d in np.unique(dep):
    i = dep == d
    for v in variables:
        rows.append(dict(Department=d, Variable=v, n=int(i.sum()), mean_signed=P.loc[i, v].mean(), mean_abs=P.loc[i, v].abs().mean()))
pd.DataFrame(rows).to_csv(f"{out}/shap_departement.csv", index=False)
json.dump(dict(base_log_odds=base, base_proba=float(1 / (1 + np.exp(-base))), erreur_additivite_max=err_add, ecart_base_vs_moyenne_apprentissage=err_base, erreur_sigmoide_max=err_p,
               n_employes=int(len(emp)), n_variables=len(variables), shap=shap.__version__), open(f"{out}/shap_controles.json", "w"), indent=2)

top = glob.head(10).iloc[::-1]
fig, ax = plt.subplots(figsize=(3.4, 2.9))
ax.barh(top.index, top.mean_abs, color="#4c78a8"); ax.set_xlabel("Importance moyenne absolue (log-odds)", fontsize=7)
ax.tick_params(labelsize=6.5); plt.tight_layout(); plt.savefig(f"{out}/fig_shap_global.pdf"); plt.savefig(f"{out}/fig_shap_global.png", dpi=150)
print(json.dumps(json.load(open(f"{out}/shap_controles.json")), indent=1)); print(glob.round(3).head(12).to_string())
dd = pd.DataFrame(rows); print(dd[dd.Variable.isin(glob.index[:5])].pivot(index="Variable", columns="Department", values="mean_signed").round(3))
