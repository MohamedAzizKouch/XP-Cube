"""Prépare le jeu Saudi Employee Attrition (Mendeley Data, DOI 10.17632/6z2hty8php.1, CC BY 4.0).
Lit le fichier « Original Dataset of Employee Attrition.xlsx » (chemin en argument), normalise les libellés
(espaces, espaces insécables, casse) et écrit data/saudi.csv.   python -I prepare_saudi.py <xlsx>"""
import os, re, sys
import pandas as pd

def clean(s):
    s = re.sub(r"\s+", " ", str(s).replace("\xa0", " ")).strip()
    return s[:1].upper() + s[1:] if s else s

d = pd.read_excel(sys.argv[1])
d.columns = [re.sub(r"[^A-Za-z0-9&]+", "_", clean(c)).strip("_") for c in d.columns]
for c in d.columns:
    if not pd.api.types.is_numeric_dtype(d[c]):
        d[c] = d[c].map(clean)
d["MonthlySalary"] = d.MonthlySalary.str.replace("SAR", "S.R").str.replace(" S.R", "").str.replace("S.R ", "")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "saudi.csv")
d.to_csv(out, index=False)
print(d.shape, "->", out)
