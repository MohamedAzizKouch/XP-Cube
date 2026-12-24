"""Exécute les lots restants de jobs.txt pendant au plus DEADLINE secondes (aucun lot démarré après), 4 en parallèle."""
import subprocess, sys, time, os, re, threading
os.chdir(os.path.dirname(os.path.abspath(__file__)))
DEADLINE = float(sys.argv[1]) if len(sys.argv) > 1 else 380
t0 = time.time(); lock = threading.Lock()
jobs = [l.split() for l in open("jobs.txt") if l.strip()]
def target(a):
    d = dict(zip(a[1::2], a[2::2]))
    return f"out/run/sim_{d['--data']}_{d['--world']}_r{d['--start']}.csv" if a[0] == "sim" else f"out/run/real_{d['--data']}_r{d['--start']}.csv"
todo = [a for a in jobs if not os.path.exists(target(a))]
def worker():
    while True:
        with lock:
            if not todo or time.time() - t0 > DEADLINE: return
            a = todo.pop(0)
        n = re.sub(r"[^A-Za-z0-9]+", "_", " ".join(a))[:90]
        with open(f"logs/{n}.log", "w") as f:
            rc = subprocess.call([sys.executable, "etude.py"] + a, stdout=f, stderr=subprocess.STDOUT)
        with open("logs/progress.txt", "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')} rc={rc} {' '.join(a)}\n")
th = [threading.Thread(target=worker) for _ in range(4)]
[t.start() for t in th]; [t.join() for t in th]
left = [a for a in jobs if not os.path.exists(target(a))]
print(f"vague finie en {time.time() - t0:.0f}s ; restent {len(left)} lots")
