import subprocess, sys, time, os, re
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__)))
jobs = [l.split() for l in open("jobs.txt") if l.strip()]
def target(a):
    d = dict(zip(a[1::2], a[2::2])) if a[0] == "sim" else dict(zip(a[1::2], a[2::2]))
    if a[0] == "sim":
        return f"out/run/sim_{d['--data']}_{d['--world']}_r{d['--start']}.csv"
    return f"out/run/real_{d['--data']}_r{d['--start']}.csv"
def run(a):
    if os.path.exists(target(a)):
        return
    n = re.sub(r"[^A-Za-z0-9]+", "_", " ".join(a))[:90]
    with open(f"logs/{n}.log", "w") as f:
        rc = subprocess.call([sys.executable, "etude.py"] + a, stdout=f, stderr=subprocess.STDOUT)
    with open("logs/progress.txt", "a") as f:
        f.write(f"{time.strftime('%H:%M:%S')} rc={rc} {' '.join(a)}\n")
if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(run, jobs))
    open("logs/progress.txt", "a").write("TOUT_FINI\n")
