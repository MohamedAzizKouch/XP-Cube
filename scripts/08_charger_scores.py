#!/usr/bin/env python3
"""Genere le script SQL de chargement de ModelRun + FactPrediction.

Entrees
  scores.csv : EmployeeNumber, ProbBrute, ProbCalibree, ScoreOrigine (OOF|FINAL)
  run.json   : algorithme, calibration, parametres (dict), graine, versions (dict),
               fichier_donnees (chemin du CSV IBM), statut ('provisoire'|'final')
  split.csv  : EmployeeNumber, Jeu (Apprentissage|Test)  -- pour verifier l'absence de fuite
Sortie
  03_load_scores.sql (a executer apres 01_xpcube_prediction_ddl.sql)

Controles bloquants : unicite, probabilites dans [0,1], ScoreOrigine coherent
avec le split (FINAL <=> Test), et rien n'est invente (champs manquants = erreur).
Usage : python 02_charger_scores.py scores.csv run.json split.csv [--attendu-n 1470]
"""
import argparse, csv, hashlib, json, sys
from datetime import datetime, timezone

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def sq(s):  # echappe les apostrophes SQL
    return str(s).replace("'", "''")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scores"); ap.add_argument("run"); ap.add_argument("split")
    ap.add_argument("--attendu-n", type=int, default=1470)
    ap.add_argument("--out", default="03_load_scores.sql")
    a = ap.parse_args()

    run = json.load(open(a.run, encoding="utf-8"))
    for k in ("algorithme", "calibration", "parametres", "graine", "versions", "fichier_donnees"):
        if k not in run:
            sys.exit(f"ERREUR: champ '{k}' manquant dans run.json (rien n'est invente).")
    statut = run.get("statut", "provisoire")

    split = {}
    for r in csv.DictReader(open(a.split, encoding="utf-8-sig")):
        split[int(r["EmployeeNumber"])] = r["Jeu"]

    rows, seen, err = [], set(), []
    for r in csv.DictReader(open(a.scores, encoding="utf-8-sig")):
        n = int(r["EmployeeNumber"]); pb = float(r["ProbBrute"]); pc = float(r["ProbCalibree"]); o = r["ScoreOrigine"]
        if n in seen: err.append(f"doublon EmployeeNumber {n}")
        seen.add(n)
        if not (0 <= pb <= 1 and 0 <= pc <= 1): err.append(f"probabilite hors [0,1] pour {n}")
        if o not in ("OOF", "FINAL", "INSAMPLE"): err.append(f"ScoreOrigine invalide pour {n}: {o}")
        if n not in split: err.append(f"{n} absent du split")
        else:
            attendu = "FINAL" if split[n] == "Test" else "OOF/INSAMPLE"
            if (o == "FINAL") != (split[n] == "Test"): err.append(f"fuite/incoherence: {n} est {split[n]} mais ScoreOrigine={o}")
        rows.append((n, pb, pc, o))
    if len(rows) != a.attendu_n: err.append(f"{len(rows)} lignes au lieu de {a.attendu_n}")
    if err:
        print("\n".join(err[:30])); sys.exit(f"{len(err)} erreur(s) : chargement refuse.")

    emp = sha256(run["fichier_donnees"])
    L = ["USE XP_Cube_DW;", "GO", "SET XACT_ABORT ON;", "BEGIN TRANSACTION;",
         "DELETE FROM dbo.FactPrediction;", "DELETE FROM dbo.ModelRun;",
         "INSERT INTO dbo.ModelRun (ModelRunId,Algorithme,Calibration,ParametresJson,Graine,Versions,EmpreinteDonnees,DateExecution,Statut)",
         f"VALUES (1,N'{sq(run['algorithme'])}',N'{sq(run['calibration'])}',N'{sq(json.dumps(run['parametres'],ensure_ascii=False))}',"
         f"{int(run['graine'])},N'{sq(json.dumps(run['versions'],ensure_ascii=False))}','{emp}','{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}',N'{sq(statut)}');"]
    for i in range(0, len(rows), 500):
        L.append("INSERT INTO dbo.FactPrediction (EmployeeKey,ModelRunId,ScoreOrigine,ProbBrute,ProbCalibree)")
        L.append("SELECT w.EmployeeKey,1,v.o,v.pb,v.pc FROM (VALUES")
        L.append(",\n".join(f"  ({n},'{o}',{pb:.9f},{pc:.9f})" for n, pb, pc, o in rows[i:i+500]))
        L.append(") AS v(n,o,pb,pc) JOIN dbo.FactWorkforce w ON w.EmployeeNumber=v.n;")
    L += ["IF (SELECT COUNT(*) FROM dbo.FactPrediction) <> " + str(len(rows)),
          "BEGIN ROLLBACK; THROW 50001,'Lignes chargees <> lignes attendues (EmployeeNumber introuvable dans FactWorkforce ?)',1; END",
          "COMMIT;"]
    open(a.out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"OK: {len(rows)} lignes -> {a.out} (statut={statut}, empreinte={emp[:12]}...)")

if __name__ == "__main__":
    main()
