"""1つのジョブで直接対戦を4並列で回し、集計に使う行だけ残す。

usage: python3 -I h2h_part.py <FORGE_REPO> <JAR> <DECK_DIR> <OUT_DIR> <JOB> <SECONDS> <PROFILE_A> <PROFILE_B>
"""
import os
import re
import subprocess
import sys
import time

REPO, JAR, DECKS, OUT = map(os.path.abspath, sys.argv[1:5])
JOB, SECONDS, A, B = sys.argv[5:9]
KEEP = re.compile(r"^H2H-PAIR|Game Result|^COMBAT-DRILL-BLOCK|^FLATMC-STATS|skipped=")
os.makedirs(OUT, exist_ok=True)


def start(k):
    seed = 5000 + 10 * int(JOB) + k
    raw = f"/tmp/h2h.{k}"
    cmd = ["java", "-Xmx2g", "-XX:+UseSerialGC", "-jar", JAR, "sim", "-D", DECKS, "-h2h", SECONDS, "-s", str(seed),
           "-a", A, B, "-mc", "on", "-q"]
    return seed, raw, subprocess.Popen(cmd, cwd=os.path.join(REPO, "forge-gui"), stdout=open(raw, "w"),
                                       stderr=open(raw + ".err", "w"))


procs = []
for k in range(4):  # 同時に起動すると、初回のフォルダ作成がぶつかって落ちる
    procs.append(start(k))
    time.sleep(10)
limit = time.time() + int(SECONDS) + 600  # 進まなくなった試合は打ち切る。終わった組だけ集計する
bad = 0
for seed, raw, p in procs:
    try:
        code = p.wait(max(1, limit - time.time()))
    except subprocess.TimeoutExpired:
        p.kill()
        code = "stopped"
    lines = [x for x in open(raw, errors="replace") if KEEP.search(x)]
    err = open(raw + ".err", errors="replace").read()
    games = sum("Game Result" in x for x in lines)
    print(f"seed {seed}: exit {code}, games {games}, exceptions {err.count('Exception')}", flush=True)
    if games == 0:
        bad += 1
        print(err[-2000:])
    open(f"{OUT}/{A}.{B}.ECL.{JOB}.{seed}.out", "w").writelines(lines)
sys.exit(1 if bad else 0)
