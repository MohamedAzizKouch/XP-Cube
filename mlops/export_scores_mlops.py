"""Scores du modèle d'attrition (dépôt MLOps syrinemrf/mlops-cours-2026) pour le cube XP-Cube.

A. Split 70/30 du CR3 (fichier fourni, jamais recréé) : hyperparamètres choisis par CV 5 plis
   sur l'apprentissage SEUL, calibration sigmoïde apprise sur l'apprentissage seul (CV interne),
   évaluation unique sur le test -> scores_70_30.csv, run_70_30.json, metrics_70_30.json.
B. Scores hors-échantillon : CV stratifiée 5 plis répétée 10 fois (graine 42), sélection des
   hyperparamètres et calibration refaites dans chaque pli d'entraînement -> scores_oof.csv,
   oof_plis.csv, oof_resume.json.

Ne modifie ni le registre MLflow ni l'API. Prétraitement et variables : dataset.yaml du dépôt
(27 prédicteurs ; âge, genre et situation familiale exclus du modèle).

    cd ~/mlops-cours-2026 && .venv/bin/python /mnt/c/XP-Cube/mlops/export_scores_mlops.py
"""

import hashlib
import json
import platform
import subprocess
import sys
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    accuracy_score,
    auc,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold

REPO = Path.cwd()
sys.path.insert(0, str(REPO))
from src.dataset_config import load_config  # noqa: E402
from src.train import build_model, decision_threshold  # noqa: E402

XP = Path("/mnt/c/XP-Cube/data")
SOURCE = XP / "WA_Fn-UseC_-HR-Employee-Attrition.csv"
SPLIT = XP / "split_70_30_cr3.csv"
SEED = 42
GRID = {"model__C": [0.001, 0.01, 0.1, 1.0, 10.0, 100.0], "model__class_weight": [None, "balanced"]}
N_JOBS = 2


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inner_cv() -> StratifiedKFold:
    return StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)


def select(cfg, X, y) -> GridSearchCV:
    """Choix de C et class_weight par CV 5 plis (ROC AUC) sur les seules lignes reçues."""
    base = build_model(cfg, "logistic_regression", {"C": 1.0, "class_weight": None}, SEED)
    search = GridSearchCV(base, GRID, scoring="roc_auc", cv=inner_cv(), n_jobs=N_JOBS, refit=True)
    return search.fit(X, y)


def calibrated(best_pipeline, X, y) -> CalibratedClassifierCV:
    """Calibration sigmoïde apprise par CV interne sur les seules lignes reçues."""
    model = CalibratedClassifierCV(clone(best_pipeline), method="sigmoid", cv=inner_cv())
    return model.fit(X, y)


def metrics(y, proba, threshold: float) -> dict:
    pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    precision, recall, _ = precision_recall_curve(y, proba)
    return {
        "seuil": threshold,
        "accuracy": accuracy_score(y, pred),
        "precision": precision_score(y, pred, zero_division=0),
        "rappel": recall_score(y, pred),
        "f1": f1_score(y, pred),
        "roc_auc": roc_auc_score(y, proba),
        "pr_auc_precision_moyenne": average_precision_score(y, proba),
        "pr_auc_trapezes": auc(recall, precision),
        "brier": brier_score_loss(y, proba),
        "matrice": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def ece(y, proba, bins: int = 10) -> float:
    """Erreur de calibration attendue : 10 classes de largeur égale sur [0, 1], pondérées."""
    y, proba = np.asarray(y), np.asarray(proba)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(proba, edges[1:-1]), 0, bins - 1)
    total = 0.0
    for b in range(bins):
        mask = idx == b
        if mask.any():
            total += mask.mean() * abs(proba[mask].mean() - y[mask].mean())
    return float(total)


def load_data(cfg):
    """Jeu IBM d'origine (empreinte vérifiée) joint au fichier de split, sans le modifier."""
    import yaml

    expected = yaml.safe_load((REPO / "dataset.yaml").read_text(encoding="utf-8"))["source"]["sha256"]
    digest = sha256(SOURCE)
    assert digest == expected, f"empreinte du jeu {digest} différente de dataset.yaml {expected}"
    # Même export que la chaîne du dépôt (src/download.py) : codes ordinaux -> libellés
    # (« 2: College »), colonnes de dataset.yaml ; empreinte comparée à l'export versionné.
    from src.download import prepare_export

    df, _ = prepare_export(SOURCE.read_bytes(), cfg)
    export_digest = hashlib.sha256(df.to_csv(index=False).encode("utf-8")).hexdigest()
    provenance = json.loads((REPO / "data/raw/dataset.provenance.json").read_text())
    print(f"export identique au dépôt : {export_digest == provenance['export_sha256']}")
    split = pd.read_csv(SPLIT)
    assert len(df) == 1470 and df["EmployeeNumber"].is_unique
    assert len(split) == 1470 and split["EmployeeNumber"].is_unique
    assert set(split["Jeu"]) == {"Apprentissage", "Test"}
    df = df.merge(split, on="EmployeeNumber", how="inner", validate="one_to_one")
    assert len(df) == 1470
    return df, digest, expected


def git_commit() -> str:
    out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=REPO)
    return out.stdout.strip()


def versions() -> dict:
    pkgs = ("scikit-learn", "pandas", "numpy", "scipy", "mlflow", "onnxruntime")
    return {"python": platform.python_version(), **{p: version(p) for p in pkgs}}


def part_a(cfg, df, digest) -> dict:
    train, test = df[df["Jeu"] == "Apprentissage"], df[df["Jeu"] == "Test"]
    X_tr, y_tr = cfg.split_xy(train)
    X_te, y_te = cfg.split_xy(test)
    assert (len(train), len(test)) == (1029, 441)
    assert (int((y_te == 0).sum()), int((y_te == 1).sum())) == (370, 71)

    search = select(cfg, X_tr, y_tr)
    best = search.best_estimator_  # réentraîné sur tout l'apprentissage
    params = {k.removeprefix("model__"): v for k, v in search.best_params_.items()}
    cal = calibrated(best, X_tr, y_tr)
    # Seuil fixé sans regarder le test : règle du dépôt (coûts de dataset.yaml, poids de classe)
    threshold_brut = decision_threshold(cfg, params["class_weight"] or "none", y_tr)
    threshold_cal = cfg.cost_threshold(1.0)  # probabilités calibrées : échelle naturelle

    n_features = len(best.named_steps["preprocess"].get_feature_names_out())
    rows = []
    for frame, X, origin in ((train, X_tr, "INSAMPLE"), (test, X_te, "FINAL")):
        rows.append(
            pd.DataFrame(
                {
                    "EmployeeNumber": frame["EmployeeNumber"].to_numpy(),
                    "ScoreOrigine": origin,
                    "ProbBrute": best.predict_proba(X)[:, 1],
                    "ProbCalibree": cal.predict_proba(X)[:, 1],
                }
            )
        )
    scores = pd.concat(rows).sort_values("EmployeeNumber").reset_index(drop=True)
    assert len(scores) == 1470 and scores["EmployeeNumber"].is_unique
    assert scores[["ProbBrute", "ProbCalibree"]].stack().between(0, 1).all()
    scores.to_csv(XP / "scores_70_30.csv", index=False, float_format="%.10f")

    test_scores = scores[scores["ScoreOrigine"] == "FINAL"].set_index("EmployeeNumber")
    order = test["EmployeeNumber"].to_numpy()
    p_brut, p_cal = test_scores.loc[order, "ProbBrute"], test_scores.loc[order, "ProbCalibree"]
    cv_table = pd.DataFrame(search.cv_results_)[
        ["param_model__C", "param_model__class_weight", "mean_test_score", "std_test_score"]
    ]
    result = {
        "apprentissage": {
            "lignes": len(train),
            "selection": "GridSearchCV, StratifiedKFold 5 plis (shuffle, graine 42), ROC AUC",
            "grille": {"C": GRID["model__C"], "class_weight": ["none", "balanced"]},
            "meilleur": params,
            "cv_roc_auc_meilleur": float(search.best_score_),
            "cv_roc_auc_ecart_type_meilleur": float(
                cv_table.loc[search.best_index_, "std_test_score"]
            ),
            "grille_resultats": [
                {
                    "C": float(r.param_model__C),
                    "class_weight": r.param_model__class_weight or "none",
                    "cv_roc_auc": float(r.mean_test_score),
                    "ecart_type": float(r.std_test_score),
                }
                for r in cv_table.itertuples()
            ],
            "calibration": "CalibratedClassifierCV(method='sigmoid', StratifiedKFold 5 plis), "
            "apprise sur l'apprentissage seul",
            "seuil_regle": "seuil de coût du dépôt (src.train.decision_threshold), fixé avant le test",
        },
        "test": {
            "lignes": len(test),
            "usage": "évaluation unique, aucune sélection",
            "brut": metrics(y_te.to_numpy(), p_brut.to_numpy(), threshold_brut),
            "calibre": metrics(y_te.to_numpy(), p_cal.to_numpy(), threshold_cal),
        },
        "variables_apres_encodage": n_features,
        "variables_brutes": len(cfg.features),
    }
    (XP / "metrics_70_30.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))

    run = {
        "algorithme": "LogisticRegression (scikit-learn), prétraitement du dépôt : "
        "médiane + StandardScaler (numériques), mode + OneHotEncoder complet (catégorielles)",
        "hyperparametres": {**params, "class_weight": params["class_weight"] or "none",
                            "max_iter": 1000, "random_state": SEED},  # fmt: skip
        "calibration": "sigmoïde, CV interne 5 plis sur l'apprentissage",
        "seuil_decision_brut": threshold_brut,
        "seuil_decision_calibre": threshold_cal,
        "graine": SEED,
        "split": f"{SPLIT.name} (fourni par XP-Cube, non recréé) : 1029 Apprentissage, 441 Test",
        "variables": {"brutes": cfg.features, "apres_encodage": n_features},
        "versions": versions(),
        "sha256_jeu_source": digest,
        "sha256_split": sha256(SPLIT),
        "encodage": "export du dépôt (src/download.prepare_export) : identifiant et constantes "
        "retirés, 9 ordinaux en libellés (« 2: College »), puis one-hot complet de 14 "
        "catégorielles et standardisation de 13 numériques",
        "date_execution": datetime.now(UTC).isoformat(timespec="seconds"),
        "registre_mlflow": "non enregistré (registre laissé intact ; champion inchangé)",
        "depot": "github.com/syrinemrf/mlops-cours-2026",
        "commit_git": git_commit(),
        "script": "C:\\XP-Cube\\mlops\\export_scores_mlops.py",
    }
    (XP / "run_70_30.json").write_text(json.dumps(run, indent=2, ensure_ascii=False))
    return result


def part_b(cfg, df) -> dict:
    X, y = cfg.split_xy(df)
    ids = df["EmployeeNumber"].to_numpy()
    outer = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=SEED)
    rows, folds = [], []
    for k, (tr, te) in enumerate(outer.split(X, y)):
        rep, fold = k // 5 + 1, k % 5 + 1
        search = select(cfg, X.iloc[tr], y.iloc[tr])
        cal = calibrated(search.best_estimator_, X.iloc[tr], y.iloc[tr])
        p_brut = search.best_estimator_.predict_proba(X.iloc[te])[:, 1]
        p_cal = cal.predict_proba(X.iloc[te])[:, 1]
        rows.append(pd.DataFrame({"EmployeeNumber": ids[te], "Repetition": rep,
                                  "ProbBrute": p_brut, "ProbCalibree": p_cal}))  # fmt: skip
        folds.append({"Repetition": rep, "Pli": fold, "C": search.best_params_["model__C"],
                      "class_weight": search.best_params_["model__class_weight"] or "none",
                      "cv_interne_roc_auc": search.best_score_,
                      "roc_auc_pli_brut": roc_auc_score(y.iloc[te], p_brut)})  # fmt: skip
        print(f"répétition {rep} pli {fold} : C={folds[-1]['C']} {folds[-1]['class_weight']}",
              flush=True)  # fmt: skip
    oof = pd.concat(rows).sort_values(["Repetition", "EmployeeNumber"]).reset_index(drop=True)
    assert len(oof) == 14700 and not oof.duplicated(["EmployeeNumber", "Repetition"]).any()
    oof.to_csv(XP / "scores_oof.csv", index=False, float_format="%.10f")
    pd.DataFrame(folds).to_csv(XP / "oof_plis.csv", index=False)

    truth = pd.Series(y.to_numpy(), index=ids)
    per_rep = []
    for rep, part in oof.groupby("Repetition"):
        t = truth.loc[part["EmployeeNumber"]].to_numpy()
        per_rep.append({"Repetition": int(rep),
                        **{f"{m}_{c}": f(t, part[c].to_numpy()) for c in ("ProbBrute", "ProbCalibree")
                           for m, f in (("roc_auc", roc_auc_score), ("brier", brier_score_loss),
                                        ("ece10", ece))}})  # fmt: skip
    table = pd.DataFrame(per_rep)
    chosen = pd.DataFrame(folds).groupby(["C", "class_weight"]).size()
    summary = {
        "protocole": "RepeatedStratifiedKFold(5 plis, 10 répétitions, graine 42) ; dans chaque "
        "pli d'entraînement : GridSearchCV 5 plis (ROC AUC) puis calibration sigmoïde par CV "
        "interne 5 plis ; le pli de test n'entre ni dans la sélection ni dans la calibration",
        "grille": {"C": GRID["model__C"], "class_weight": ["none", "balanced"]},
        "hyperparametres_choisis": {f"C={c}, class_weight={w}": int(n) for (c, w), n in chosen.items()},
        "moyenne_sur_10_repetitions": table.drop(columns="Repetition").mean().to_dict(),
        "ecart_type_sur_10_repetitions": table.drop(columns="Repetition").std().to_dict(),
        "par_repetition": per_rep,
        "ece10": "10 classes de largeur égale, écart |moyenne prédite − taux observé| pondéré",
    }
    (XP / "oof_resume.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def main() -> None:
    cfg = load_config(REPO / "dataset.yaml")
    df, digest, _ = load_data(cfg)
    a = part_a(cfg, df, digest)
    print(json.dumps({"A": a["apprentissage"]["meilleur"], "test_brut": a["test"]["brut"]},
                     indent=1, default=str))  # fmt: skip
    if "--sans-oof" not in sys.argv:
        b = part_b(cfg, df)
        print(json.dumps(b["moyenne_sur_10_repetitions"], indent=1))


if __name__ == "__main__":
    main()
