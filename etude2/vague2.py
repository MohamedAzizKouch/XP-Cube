"""Complément du 25/12 (PROTOCOLE.md, section 10) : exécute les lots de jobs2.txt pas encore faits, N en parallèle.
python vague2.py [N]   (sorties dans out/run2 ; reprise possible : un lot déjà écrit n'est pas refait)"""
import os, re, subprocess, sys, threading, time
os.chdir(os.path.dirname(os.path.abspath(__file__)))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3
os.makedirs("out/run2", exist_ok=True); os.makedirs("logs", exist_ok=True)
jobs = [l.split() for l in open("jobs2.txt") if l.strip()]
def target(a):
    d = dict(zip(a[1::2], a[2::2]))
    return f"out/run2/sim_{d['--data']}_{d['--world']}_r{d['--start']}.csv" if a[0] == "sim" else f"out/run2/real_{d['--data']}_r{d['--start']}.csv"
todo = [a for a in jobs if not os.path.exists(target(a))]; lock = threading.Lock(); t0 = time.time()
def worker():
    while True:
        with lock:
            if not todo: return
            a = todo.pop(0)
        n = re.sub(r"[^A-Za-z0-9]+", "_", " ".join(a))[:90]
        with open(f"logs/run2_{n}.log", "w") as f:
            rc = subprocess.call([sys.executable, "etude.py"] + a, stdout=f, stderr=subprocess.STDOUT)
        with lock, open("logs/run2.log", "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')} rc={rc} {' '.join(a)}\n")
th = [threading.Thread(target=worker) for _ in range(N)]
[t.start() for t in th]; [t.join() for t in th]
print(f"fini en {time.time() - t0:.0f}s ; restent {sum(not os.path.exists(target(a)) for a in jobs)} lots")
