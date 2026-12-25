"""Colour diagrams of the MLOps report and poster: HTML cards + SVG arrows, captured with headless Edge.

Usage: python diag.py [name ...]   (no argument: all). Output: diagrams/<name>.png (2x).
"""
import html
import os
import sys

from shot import shot

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "diagrams")
os.makedirs(OUT, exist_ok=True)

# hue -> (strong, tint, text on tint)
C = {
    "blue": ("#257de0", "#eaf3fd", "#12457f"),
    "orange": ("#f47230", "#fef1e9", "#9a3d0d"),
    "aqua": ("#00a383", "#e6f7f3", "#00604d"),
    "violet": ("#6a4ce2", "#f0edfc", "#3b2594"),
    "yellow": ("#d99500", "#fdf5e0", "#7a5400"),
    "grey": ("#5b6470", "#f2f4f7", "#2d343c"),
}
if os.environ.get("POSTER"):   # calmer, cool palette for the poster (no orange)
    C.update(blue=("#3b6fd4", "#ecf1fb", "#1f3a5f"), aqua=("#19a88f", "#e7f6f3", "#0d5f51"),
             violet=("#4f79a8", "#edf2f8", "#27466b"), orange=("#7a5bd6", "#f1eefb", "#3f2a8f"))
INK, MUTED, LINE = "#1f2933", "#5b6470", "#cfd6de"

CSS = """
*{box-sizing:border-box} body{margin:0;background:#fff;font-family:'Segoe UI',Arial,sans-serif;color:%s}
.lane{position:absolute;border-radius:16px}
.lt{position:absolute;font-size:17px;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.card{position:absolute;background:#fff;border:1.5px solid %s;border-radius:12px;box-shadow:0 2px 6px rgba(31,41,51,.10);
  display:flex;flex-direction:column;justify-content:center;padding:8px 10px 8px 18px;overflow:hidden}
.card .bar{position:absolute;left:0;top:0;bottom:0;width:6px}
.card .t{font-size:22px;font-weight:700;line-height:1.2;display:flex;align-items:center;gap:8px}
.card .s{font-size:17.5px;line-height:1.28;color:%s;margin-top:4px}
.card .lg{display:flex;gap:9px;margin-top:8px;align-items:center}
.card img{height:38px;width:38px;object-fit:contain}
.num{display:inline-flex;width:32px;height:32px;border-radius:50%%;color:#fff;font-size:18px;align-items:center;justify-content:center;flex:none}
.lab{position:absolute;font-size:16.5px;font-weight:600;color:%s;background:#fff;padding:1px 6px;border-radius:8px;white-space:nowrap;transform:translate(-50%%,-50%%)}
.note{position:absolute;font-size:17.5px;line-height:1.35;border-radius:10px;padding:8px 12px}
.pill{display:inline-block;border-radius:10px;padding:1px 8px;font-size:16px;font-family:Consolas,monospace;font-weight:600;margin-right:4px}
""" % (INK, LINE, MUTED, MUTED)


class D:
    def __init__(self, name, w, h):
        self.name, self.w, self.h = name, w, h
        self.n, self.items, self.svg = {}, [], []

    def lane(self, x, y, w, h, title, hue, title_pos="tl"):
        s, t, tx = C[hue]
        self.items.append(f"<div class='lane' style='left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{t}'></div>")
        if title:
            if title_pos in ("tl", "tl2"):
                self.items.append(f"<div class='lt' style='left:{x + (16 if title_pos == 'tl' else 40)}px;top:{y + 9}px;color:{tx}'>{html.escape(title)}</div>")
            else:
                self.items.append(f"<div class='lt' style='right:{self.w - x - w + 16}px;top:{y + 9}px;color:{tx}'>{html.escape(title)}</div>")

    def card(self, id, x, y, w, h, title, sub="", hue="blue", logos=(), num=None, fill=None):
        s, t, tx = C[hue]
        self.n[id] = (x, y, w, h)
        lg = "".join(f"<img src='logos/{l}.png'>" for l in logos)
        nm = f"<span class='num' style='background:{s}'>{num}</span>" if num else ""
        bg = f"background:{fill};" if fill else ""
        self.items.append(
            f"<div class='card' style='left:{x}px;top:{y}px;width:{w}px;height:{h}px;{bg}'><div class='bar' style='background:{s}'></div>"
            f"<div class='t'>{nm}<span>{title}</span></div>" + (f"<div class='s'>{sub}</div>" if sub else "") + (f"<div class='lg'>{lg}</div>" if lg else "") + "</div>")

    def note(self, x, y, w, text, hue="grey", h=None):
        s, t, tx = C[hue]
        hh = f"height:{h}px;" if h else ""
        self.items.append(f"<div class='note' style='left:{x}px;top:{y}px;width:{w}px;{hh}background:{t};color:{tx};border:1px solid {s}55'>{text}</div>")

    def text(self, x, y, text, size=14, color=INK, weight=600, anchor="left"):
        tr = {"left": "", "center": "transform:translateX(-50%);", "right": "transform:translateX(-100%);"}[anchor]
        self.items.append(f"<div style='position:absolute;left:{x}px;top:{y}px;font-size:{size}px;font-weight:{weight};color:{color};white-space:nowrap;{tr}'>{text}</div>")

    def anchor(self, id, side):
        x, y, w, h = self.n[id]
        return {"l": (x, y + h / 2), "r": (x + w, y + h / 2), "t": (x + w / 2, y), "b": (x + w / 2, y + h)}[side]

    def edge(self, a, b, sides=None, dashed=False, hue="grey", label=None, via=(), lab_at=None, width=2.4):
        ax, ay, aw, ah = self.n[a]
        bx, by, bw, bh = self.n[b]
        if sides is None:
            if bx >= ax + aw: sides = "rl"
            elif bx + bw <= ax: sides = "lr"
            elif by >= ay + ah: sides = "bt"
            else: sides = "tb"
        p0, p1 = self.anchor(a, sides[0]), self.anchor(b, sides[1])
        pts = [p0, *via, p1]
        self.path(pts, dashed, hue, label, lab_at, width)

    def path(self, pts, dashed=False, hue="grey", label=None, lab_at=None, width=2.4):
        col = C[hue][0]
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        dash = " stroke-dasharray='7 6'" if dashed else ""
        self.svg.append(f"<path d='{d}' fill='none' stroke='{col}' stroke-width='{width}'{dash} stroke-linejoin='round' marker-end='url(#m-{hue})'/>")
        if label:
            if lab_at is None:
                i = (len(pts) - 1) // 2
                lab_at = ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
            self.items.append(f"<div class='lab' style='left:{lab_at[0]}px;top:{lab_at[1]}px;color:{C[hue][2]}'>{label}</div>")

    def render(self):
        markers = "".join(
            f"<marker id='m-{k}' viewBox='0 0 10 10' refX='8.5' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'><path d='M0,0 L10,5 L0,10 z' fill='{v[0]}'/></marker>"
            for k, v in C.items())
        # lanes first, then arrows, then cards and labels
        lanes = [i for i in self.items if "class='lane'" in i]
        rest = [i for i in self.items if "class='lane'" not in i]
        doc = (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>"
               f"<div style='position:relative;width:{self.w}px;height:{self.h}px'>" + "".join(lanes)
               + f"<svg width='{self.w}' height='{self.h}' style='position:absolute;left:0;top:0'><defs>{markers}</defs>{''.join(self.svg)}</svg>"
               + "".join(rest) + "</div></body></html>")
        f = os.path.join(HERE, f"_d_{self.name}.html")
        open(f, "w", encoding="utf-8").write(doc)
        shot(f, os.path.join(OUT, f"{self.name}.png"), self.w, self.h, 2)
        print("wrote", self.name)


# ---------------------------------------------------------------------------------------------- diagrams
def _crisp(name, w, h, W, H, X, Y1, Y2, lane, wd):
    d = D(name, w, h)
    d.lane(*lane, "Quality assurance in every phase: risks → checks", "grey")
    ph = [("p1", X[0], Y1, "Business and data understanding", "Goal, costs, data contract", "blue"),
          ("p2", X[1], Y1, "Data engineering", "Versioning, validation, drift gate", "aqua"),
          ("p3", X[2], Y1, "Model engineering", "Training, tracking, tuning", "violet"),
          ("p4", X[2], Y2, "Model evaluation", "Promotion gate, fairness, explanations", "violet"),
          ("p5", X[1], Y2, "Deployment", "API, CI/CD, GitOps, canary", "aqua"),
          ("p6", X[0], Y2, "Monitoring and maintenance", "Alerts, drift, retraining, A/B test", "blue")]
    for i, (id, x, y, t, sub, hue) in enumerate(ph):
        d.card(id, x, y, W, H, t, sub, hue, (), num=i + 1)
    for a, b in [("p1", "p2"), ("p2", "p3"), ("p3", "p4"), ("p4", "p5"), ("p5", "p6")]:
        d.edge(a, b, width=wd)
    d.edge("p6", "p1", width=wd, dashed=True, hue="orange", label="next iteration")
    d.render()


def crispml():
    _crisp("crispml", 1400, 470, 400, 138, [50, 500, 950], 64, 286, (10, 10, 1380, 450), 3)


def _arch(name, w, W, H, G, X0, Y, lanes, wd, long=True):
    d = D(name, w, lanes[-1][1] + lanes[-1][3] + lanes[0][1])
    X = [X0 + i * (W + G) for i in range(4)]
    for (x, y, lw, lh), (t, hue, pos) in zip(lanes, [("1 · Data and training", "blue", "tr"), ("2 · Integration and delivery", "violet", "tl2"),
                                                      ("3 · Serving and observation", "aqua", "tr"), ("4 · Continuous training", "orange", "tl2")]):
        d.lane(x, y, lw, lh, t, hue, pos)
    c = lambda a, b: a if long else b
    d.card("data", X[0], Y[0], W, H, "Data", c("Versioned and stored on S3", "Versioned, on S3"), "blue", ("dvc", "seaweedfs"))
    d.card("val", X[1], Y[0], W, H, "Validation gates", c("Data contract + drift gate", "Contract + drift"), "blue", ("gx", "evidently"))
    d.card("train", X[2], Y[0], W, H, "Training pipeline", c("Prepare, tune, train, evaluate", "Tune, train, evaluate"), "blue", ("kubeflow", "airflow", "sklearn"))
    d.card("reg", X[3], Y[0], W, H, "Model registry", c("Champion if the gate passes", "Promotion gate"), "blue", ("mlflow",))
    d.card("onnx", X[3], Y[1], W, H, "ONNX export", c("Model file committed to Git", "Committed to Git"), "violet", ("onnx", "git"))
    d.card("ci", X[2], Y[1], W, H, "GitHub Actions", c("Lint, 219 tests, build", "219 tests, build"), "violet", ("actions", "pytest"))
    d.card("img", X[1], Y[1], W, H, "Container image", c("FastAPI + ONNX Runtime", "FastAPI + ONNX"), "violet", ("docker", "fastapi"))
    d.card("argo", X[0], Y[1], W, H, "Argo CD", c("GitOps: pulls the state from Git", "GitOps delivery"), "violet", ("argocd",))
    d.card("ks", X[0], Y[2], W, H, "KServe", c("Staging, then 10% canary", "Canary 10% → 100%"), "aqua", ("kserve", "kubernetes"))
    d.card("run", X[1], Y[2], W, H, "Cloud Run", "Public HTTPS API", "aqua", ("gcp",))
    d.card("ab", X[2], Y[2], W, H, "A/B router", c("50/50 split by employee", "50/50 split"), "aqua", ("fastapi",))
    d.card("mon", X[3], Y[2], W, H, "Monitoring", c("Metrics, logs, 6 alerts", "Metrics, 6 alerts"), "aqua", ("prometheus", "grafana"))
    d.card("drift", X[3], Y[3], W, H, "Drift job", c("PSI every 15 minutes", "PSI every 15 min"), "orange", ("evidently",))
    d.card("alert", X[2], Y[3], W, H, "Drift alert", c("Sent to a webhook", "Webhook"), "orange", ("prometheus",))
    d.card("ct", X[1], Y[3], W, H, "Retraining", c("Pipeline relaunched on the new batch", "Pipeline relaunched"), "orange", ("kubeflow",))
    for a, b in [("data", "val"), ("val", "train"), ("train", "reg"), ("reg", "onnx"), ("onnx", "ci"), ("ci", "img"), ("img", "argo"), ("argo", "ks")]:
        d.edge(a, b, width=wd)
    d.edge("img", "run", width=wd); d.edge("ab", "mon", width=wd)
    for a, b in [("mon", "drift"), ("drift", "alert"), ("alert", "ct")]:
        d.edge(a, b, dashed=True, hue="orange", width=wd)
    xm, yt, ym = (lanes[0][0] + X0) / 2, (lanes[0][1] + Y[0]) / 2 + 2, Y[3] + H / 2
    d.path([(X[1], ym), (xm, ym), (xm, yt), (X[0] + W * 0.3, yt), (X[0] + W * 0.3, Y[0])], dashed=True, hue="orange", width=wd,
           label="new data → retrain", lab_at=(X[0] + W / 2, ym))
    d.render()


def architecture():
    _arch("architecture", 1400, 300, 158, 40, 50, [56, 296, 536, 776], [(20, 14, 1360, 214), (20, 254, 1360, 214), (20, 494, 1360, 214), (20, 734, 1360, 214)], 3)


def dvc():
    d = D("dvc_stages", 1400, 520)
    W, H, G = 300, 190, 40
    X = [40 + i * (W + G) for i in range(4)]
    d.note(40, 16, 1320, "<b>Inputs tracked by DVC:</b> &nbsp;<span class='pill' style='background:#fff'>dataset.yaml</span> data contract &nbsp; "
           "<span class='pill' style='background:#fff'>params.yaml</span> hyperparameters &nbsp; <span class='pill' style='background:#fff'>uv.lock</span> library versions", "grey")
    st = [("dl", "download", "SHA-256 check, 35 → 32 columns", "blue", ("dvc",)), ("pr", "prepare", "Stratified 80/20 split, seed 42, feature table", "aqua", ("pandas", "feast")),
          ("tr", "train", "Preprocessing + logistic regression, one MLflow run", "violet", ("sklearn", "mlflow")), ("ev", "evaluate", "Metrics and reports written to reports/", "orange", ())]
    for i, (id, t, s, hue, lg) in enumerate(st):
        d.card(id, X[i], 118, W, H, t, s, hue, lg, num=i + 1)
    for a, b in [("dl", "pr"), ("pr", "tr"), ("tr", "ev")]:
        d.edge(a, b, width=3)
    d.card("s3", 40, 392, 1320, 104, "S3 remote (SeaweedFS)", "dataset.csv · train.csv · test.csv · features.parquet · model: every output is cached and can be restored by its hash", "grey", ())
    for id in ("dl", "pr", "tr"):
        x, y = d.anchor(id, "b")
        d.path([(x, y), (x, 390)], dashed=True, width=2.4)
    d.render()


def cicd():
    d = D("cicd", 1400, 560)
    W, H, G = 300, 168, 40
    X = [40 + i * (W + G) for i in range(4)]
    d.lane(20, 14, 1360, 236, "Continuous integration (GitHub Actions)", "violet")
    d.lane(20, 274, 1360, 272, "Continuous delivery (GitOps)", "aqua")
    d.card("pr", X[0], 60, W, H, "Pull request", "Reviewed by the other team member", "violet", ("github",))
    d.card("test", X[1], 60, W, H, "Test", "ruff + 219 pytest tests", "violet", ("ruff", "pytest"))
    d.card("build", X[2], 60, W, H, "Build", "Image 2.1.&lt;run&gt;, smoke test of the container", "violet", ("docker",))
    d.card("ghcr", X[3], 60, W, H, "Registry (GHCR)", "Versioned container images", "violet", ("github",))
    d.card("git", X[3], 320, W, H, "Git: staging overlay", "Image tag updated by the CI bot", "aqua", ("git",))
    d.card("argo", X[2], 320, W, H, "Argo CD", "Pull, prune, self-heal", "aqua", ("argocd",))
    d.card("stg", X[1], 320, W, H, "Staging", "KServe service", "aqua", ("kserve",))
    d.card("prod", X[0], 320, W, H, "Production", "Canary 10% → 100%", "aqua", ("kserve", "kubernetes"))
    for a, b in [("pr", "test"), ("test", "build"), ("build", "ghcr"), ("ghcr", "git"), ("git", "argo"), ("argo", "stg")]:
        d.edge(a, b, width=3)
    d.edge("stg", "prod", dashed=True, hue="orange", width=3)
    d.text(X[0] + W + G / 2, 502, "promotion = a reviewed commit", 17, C["orange"][2], 600, "center")
    d.render()


def abtest():
    d = D("abtest", 1400, 520)
    d.card("cl", 40, 130, 270, 150, "Client", "Employee id + profile", "grey", ())
    d.card("rt", 400, 110, 360, 190, "A/B router", "hash(id, salt) → variant: an employee always sees the same model", "blue", ("fastapi",))
    d.card("a", 880, 30, 300, 150, "Variant A", "Champion v9 (auto-promoted)", "blue", ("onnx",))
    d.card("b", 880, 220, 300, 150, "Variant B", "Previous model v7", "orange", ("onnx",))
    d.card("log", 400, 400, 780, 104, "Experiment log (SQLite)", "First exposure, variant, decision · /outcomes (ground truth) · /result (decision rule) · /metrics (Grafana)", "aqua", ())
    d.edge("cl", "rt", width=3)
    d.edge("rt", "a", width=3, hue="blue", label="50%")
    d.edge("rt", "b", width=3, hue="orange", label="50%")
    x, y = d.anchor("rt", "b")
    d.path([(x, y), (x, 398)], dashed=True, hue="aqua", width=2.6)
    d.note(1205, 120, 180, "Decision rule fixed in advance: metric, margin, sample size", "yellow")
    d.render()


def xpcube():
    d = D("xpcube", 1400, 540)
    W, H, G = 300, 170, 40
    X = [40 + i * (W + G) for i in range(4)]
    d.lane(20, 14, 1360, 240, "MLOps side (Python)", "blue")
    d.lane(20, 274, 1360, 252, "Business-intelligence side (SQL Server Analysis Services)", "aqua")
    d.card("src", X[0], 62, W, H, "IBM HR file", "SHA-256 checked, XP-Cube 70/30 split", "blue", ("pandas",))
    d.card("pipe", X[1], 62, W, H, "MLOps pipeline", "Same code and contract, calibrated logistic regression", "blue", ("sklearn", "mlflow"))
    d.card("sc", X[2], 62, W, H, "Scores", "441 test + 1,029 train, 14,700 out-of-fold", "blue", ())
    d.card("dw", X[3], 62, W, H, "Data warehouse", "ModelRun, FactPrediction", "aqua", ())
    d.card("cube", X[3], 322, W, H, "OLAP cube", "Σ expected departures (raw and calibrated)", "aqua", ())
    d.card("h", X[1], 322, 2 * W + G, H, "Analysis along HR hierarchies", "Job role, seniority, job level, overtime, travel; queried in MDX", "aqua", ())
    d.note(X[0], 322, W, "The served champion v9, the API and the registry are <b>read only</b>: production is untouched.", "yellow", 170)
    for a, b in [("src", "pipe"), ("pipe", "sc"), ("sc", "dw"), ("dw", "cube"), ("cube", "h")]:
        d.edge(a, b, width=3)
    d.render()


def kanban():
    d = D("kanban", 1400, 380)
    W, G = 300, 40
    cols = [("Backlog", "Lab statements and declared extensions", "grey", "pull when free"), ("In progress", "One branch per item, few items at a time", "blue", "open a pull request"),
            ("In review", "Pull request, CI green, review by the partner", "violet", "merge"), ("Done", "Merged in main, lab check script green", "aqua", None)]
    for i, (t, s, hue, lab) in enumerate(cols):
        x = 40 + i * (W + G)
        d.card(f"c{i}", x, 30, W, 170, t, s, hue, ())
    for i, (t, s, hue, lab) in enumerate(cols[:-1]):
        d.edge(f"c{i}", f"c{i+1}", width=3)
        x, y = d.anchor(f"c{i}", "r")
        d.text(x + G / 2, 212, lab, 16.5, MUTED, 600, "center")
    d.note(40, 262, 1320, "<b>Rule:</b> finish before starting. An item moves right only when its exit criterion is met, so the board always shows where the work is blocked.", "grey")
    d.render()


def p_crispml():
    _crisp("p_crispml", 1000, 400, 292, 128, [30, 354, 678], 52, 252, (6, 6, 988, 388), 3.4)


def p_architecture():
    _arch("p_architecture", 1000, 222, 150, 20, 34, [50, 258, 466, 674], [(8, 8, 984, 200), (8, 216, 984, 200), (8, 424, 984, 200), (8, 632, 984, 200)], 3.4, long=False)


def p_xpcube():
    d = D("p_xpcube", 1000, 250)
    W, H, G = 226, 150, 28
    X = [6 + i * (W + G) for i in range(4)]
    d.card("pipe", X[0], 20, W, H, "MLOps pipeline", "Same code, calibrated model", "blue", ("sklearn", "mlflow"))
    d.card("sc", X[1], 20, W, H, "Scores", "1,470 employees + 14,700 out-of-fold", "blue", ())
    d.card("dw", X[2], 20, W, H, "Data warehouse", "SQL Server fact table", "aqua", ())
    d.card("cube", X[3], 20, W, H, "OLAP cube", "Σ expected departures by role, level, overtime", "aqua", ())
    for a, b in [("pipe", "sc"), ("sc", "dw"), ("dw", "cube")]:
        d.edge(a, b, width=3.4)
    d.text(500, 196, "The served champion v9 is used read-only: production is untouched.", 17.5, MUTED, 600, "center")
    d.render()


ALL = dict(crispml=crispml, architecture=architecture, dvc=dvc, cicd=cicd, abtest=abtest, xpcube=xpcube, kanban=kanban, p_crispml=p_crispml, p_architecture=p_architecture, p_xpcube=p_xpcube)
if __name__ == "__main__":
    for k in sys.argv[1:] or ALL:
        ALL[k]()
