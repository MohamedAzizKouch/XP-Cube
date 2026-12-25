"""Télécharge Adult (OpenML 1590) et Default of Credit Card Clients (OpenML 42477) dans data/, avec contrôle SHA-256.
python fetch_openml.py"""
import hashlib, os
from sklearn.datasets import fetch_openml
HERE = os.path.dirname(os.path.abspath(__file__))
SETS = {"adult": (1590, "8f970e20c9991979ec0a9ccb65ce97543d678709a2c6f8ef23f7fb32f40adddc"),
        "credit": (42477, "952104664a60b6bb1a5bfc27de44de12c13d55cd9e43ce81d8ea0616bf884be8")}
for name, (did, sha) in SETS.items():
    f = os.path.join(HERE, "data", f"{name}.csv")
    if not os.path.exists(f):
        fetch_openml(data_id=did, as_frame=True, parser="auto").frame.to_csv(f, index=False, lineterminator="\n")
    h = hashlib.sha256(open(f, "rb").read()).hexdigest()
    print(name, "ok" if h == sha else f"EMPREINTE INATTENDUE {h}")
