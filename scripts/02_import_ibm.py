"""Usage (PowerShell Windows) : python 02_import_ibm.py "C:\\donnees\\WA_Fn-UseC_-HR-Employee-Attrition.csv"
Prérequis : pip install pandas pyodbc ; pilote ODBC 17 ou 18 SQL Server.
Option : $env:SQLSERVER = '.\\SQLEXPRESS' (ou votre nom d'instance SSMS).
Aucun mot de passe stocké : connexion Windows (Trusted_Connection).
"""
from __future__ import annotations
import os
import sys
from pathlib import Path

import pandas as pd
import pyodbc

COLS = [
    "EmployeeNumber", "Department", "JobRole", "JobLevel", "YearsAtCompany",
    "OverTime", "BusinessTravel", "MonthlyIncome", "Attrition", "Age"
]
TEXT = ["Department", "JobRole", "OverTime", "BusinessTravel", "Attrition"]
NUMERIC = ["EmployeeNumber", "JobLevel", "YearsAtCompany", "MonthlyIncome", "Age"]

def main() -> None:
    if len(sys.argv) != 2:
        sys.exit('Usage : python 02_import_ibm.py "CHEMIN_COMPLET_DU_CSV"')
    path = Path(sys.argv[1])
    if not path.is_file():
        sys.exit(f"Fichier CSV introuvable : {path}")
    original = pd.read_csv(path, encoding="utf-8-sig")
    missing = set(COLS).difference(original.columns)
    if missing:
        sys.exit(f"Colonnes manquantes dans le CSV : {sorted(missing)}")
    data = original[COLS].copy()
    if data.isna().any().any():
        sys.exit(f"Valeurs manquantes dans les colonnes utiles : {data.isna().sum().to_dict()}")
    for c in TEXT:
        data[c] = data[c].astype(str).str.strip()
        if (data[c] == "").any():
            sys.exit(f"Chaîne vide dans {c}")
    for c in NUMERIC:
        data[c] = pd.to_numeric(data[c], errors="raise")
    if not set(data.Attrition.unique()) <= {"Yes", "No"}:
        sys.exit(f"Valeurs Attrition imprévues : {data.Attrition.unique()}")
    if not set(data.OverTime.unique()) <= {"Yes", "No"}:
        sys.exit(f"Valeurs OverTime imprévues : {data.OverTime.unique()}")
    if data.EmployeeNumber.duplicated().any():
        sys.exit("Doublons EmployeeNumber détectés")
    n, y = len(data), int((data.Attrition == "Yes").sum())
    print(f"CSV : {n} employés, {y} Attrition=Yes (référence IBM attendue : 1470 et 237)")
    if (n, y) != (1470, 237):
        sys.exit("Incohérence avec la version IBM attendue (1470/237). Import annulé.")
    installed = pyodbc.drivers()
    driver = next((x for x in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server") if x in installed), None)
    if not driver:
        sys.exit(f"Pilote ODBC SQL Server 17/18 introuvable. Pilotes disponibles : {installed}")
    server = os.environ.get("SQLSERVER", r".\SQLEXPRESS")
    conn_string = f"DRIVER={{{driver}}};SERVER={server};DATABASE=XP_Cube_DW;Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;"
    print(f"Connexion au serveur {server} avec {driver} ...")
    with pyodbc.connect(conn_string, timeout=15, autocommit=False) as cnx:
        cur = cnx.cursor()
        cur.execute("DELETE FROM dbo.StgEmployee")
        stmt = "INSERT INTO dbo.StgEmployee (" + ",".join(COLS) + ") VALUES (" + ",".join(["?"] * len(COLS)) + ")"
        # 1 470 petites lignes : pas de fast_executemany pour faciliter le dépannage ODBC.
        rows = []
        for r in data.itertuples(index=False, name=None):
            rows.append((int(r[0]), str(r[1]), str(r[2]), int(r[3]), int(r[4]), str(r[5]), str(r[6]), float(r[7]), str(r[8]), int(r[9])))
        cur.executemany(stmt, rows)
        cur.execute("SELECT COUNT(*), SUM(CASE WHEN Attrition='Yes' THEN 1 ELSE 0 END) FROM dbo.StgEmployee")
        imported = cur.fetchone()
        if tuple(imported) != (1470, 237):
            cnx.rollback()
            sys.exit(f"Import incohérent : {tuple(imported)} ; transaction annulée")
        cnx.commit()
        print(f"SUCCÈS : dbo.StgEmployee = {imported[0]} employés, {imported[1]} Yes")

if __name__ == "__main__":
    main()
