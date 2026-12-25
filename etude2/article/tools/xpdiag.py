"""Colour diagrams of the XP-Cube article (HTML cards + SVG arrows, captured with headless Edge)."""
import os
import sys
os.environ["POSTER"] = "1"
import diag
from diag import D

diag.CSS += ".card .s b{color:#1f2933;font-weight:600} .card .s{font-size:18.5px}"
OUTDIR = sys.argv[1]


def archi():
    d = D("xp_archi", 1440, 318)
    W, H, G, Y = 176, 150, 26, 58
    X = [26 + i * (W + G) for i in range(7)]
    d.lane(10, 10, X[3] + W + 12 - 10, 226, "Outside the cube: train, recalibrate, score", "blue")
    d.lane(X[4] - 12, 10, 1430 - (X[4] - 12), 226, "Inside the cube: audit every cell", "aqua")
    cards = [("src", "HR sources", "CSV files, HR system", "blue"), ("dw", "Data warehouse", "SQL Server, star schema", "blue"),
             ("ml", "Python pipeline", "Nested CV, recalibration, provenance", "blue"),
             ("fs", "Score fact table", "One row per (employee, policy)", "blue"),
             ("cube", "SSAS cube", "Sum measures<br><b>N, O, E, V</b>", "aqua"), ("mdx", "MDX members", "z, funnel band, φ, B1", "aqua"),
             ("bi", "BI client", "Observed vs expected, flagged cells", "aqua")]
    for x, (id, t, s, hue) in zip(X, cards):
        d.card(id, x, Y, W, H, t, s, hue)
    for a, b in zip(["src", "dw", "ml", "fs", "cube", "mdx"], ["dw", "ml", "fs", "cube", "mdx", "bi"]):
        d.edge(a, b, width=3)
    xa, xb, yb = X[1] + W / 2, X[4] + W / 2, 276
    d.path([(xa, Y + H), (xa, yb), (xb, yb), (xb, Y + H)], hue="violet", width=3, dashed=True, label="conformed dimensions")
    d.render()


def lattice():
    d = D("xp_lattice", 740, 560)
    for y, t, hue in [(8, "Top cell", "grey"), (196, "One level", "blue"), (376, "Crossing", "aqua")]:
        d.lane(8, y, 724, 172, t, hue)
    W, H = 164, 112
    f = lambda n, o, e, v, z=None: f"<b>N</b> {n} · <b>O</b> {o}<br><b>E</b> {e} · <b>V</b> {v}" + (f"<br><b>z</b> {z}" if z else "")
    d.card("all", 262, 34, 216, 134, "All", f("1,470", 237, "238.0", "144.2", "−0.08"), "grey")
    for id, x, t, s, hue in [("hr", 22, "HR", f(63, 12, "11.7", "7.4"), "blue"), ("rd", 200, "R&D", f(961, 133, "133.8", "84.7"), "blue"),
                             ("sa", 378, "Sales", f(446, 92, "92.5", "52.0"), "blue"), ("ot", 556, "Overtime: yes", f(416, 127, "124.3", "63.4"), "orange")]:
        d.card(id, x, 240, W, H, t, s, hue)
    d.card("s0", 290, 406, W, 134, "Sales × No", f(318, 44, "46.4", "30.8", "−0.43"), "aqua")
    d.card("s1", 468, 406, W, 134, "Sales × Yes", f(128, 48, "46.1", "21.2", "+0.41"), "aqua")
    for a in ["hr", "rd", "sa", "ot"]:
        d.edge(a, "all", sides="tb", width=2.6)
    d.edge("s0", "sa", sides="tb", width=2.6)
    d.edge("s1", "sa", sides="tb", width=2.6)
    d.edge("s1", "ot", sides="tb", width=2.6, dashed=True, hue="orange")
    d.text(24, 440, "Every arrow is a roll-up:", 18, "#0d5f51", 700)
    d.text(24, 466, "the parent's measures", 18, "#0d5f51", 500)
    d.text(24, 490, "are the sums of its children's", 18, "#0d5f51", 500)
    d.render()


def star():
    d = D("xp_star", 740, 500)
    d.card("fs", 250, 168, 240, 150, "FactScore", "<u>EmployeeKey</u>, <u>PolicyKey</u>, FoldKey, Origin<br><b>1, y, p̂, p̂(1 − p̂)</b>", "aqua", fill="#e7f6f3")
    d.card("fw", 14, 178, 190, 130, "FactWorkforce", "<u>EmployeeKey</u><br>Headcount, Attrition, Income", "blue")
    d.card("pol", 250, 14, 240, 104, "DimPolicy", "Platt, CMC, MCB, B1, …", "orange")
    d.card("fold", 536, 100, 190, 104, "DimFold", "Fold, repetition", "orange")
    d.card("run", 536, 262, 190, 124, "ModelRun", "Algorithm, seed, SHA-256 of the data", "orange")
    d.card("dims", 14, 380, 476, 106, "Conformed dimensions", "Job role → Department, Job level, Tenure band, Over-time, Travel, Data set", "blue")
    d.edge("fs", "pol", sides="tb", width=2.6)
    d.edge("fs", "fw", sides="lr", width=2.6)
    d.path([(490, 216), (512, 216), (512, 152), (536, 152)], width=2.6)
    d.path([(490, 270), (512, 270), (512, 324), (536, 324)], width=2.6)
    d.path([(109, 308), (109, 380)], width=2.6)
    d.path([(370, 318), (370, 380)], width=2.6, dashed=True, hue="blue")
    d.render()


for f in (archi, lattice, star):
    f()
import shutil
for n in ("xp_archi", "xp_lattice", "xp_star"):
    shutil.copy(os.path.join(diag.OUT, n + ".png"), os.path.join(OUTDIR, n[3:] + ".png"))
