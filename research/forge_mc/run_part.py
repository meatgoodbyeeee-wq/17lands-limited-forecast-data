"""1 つのジョブ(40 デッキ、780 試合)を 4 分割で並列に回し、forge-debias と同じ形式の JSON にまとめる。

usage: python3 -I run_part.py <FORGE_REPO> <JAR> <DECK_DIR> <OUT_JSON> <PROFILE> <on|off> <SEED> [各分割の試合数の上限]
"""
import json
import os
import subprocess
import sys
import time

REPO, JAR, DECKS, OUT = map(os.path.abspath, sys.argv[1:5])
PROFILE, MC, SEED = sys.argv[5:8]
LIMIT = int(sys.argv[8]) if len(sys.argv) > 8 and sys.argv[8] else 0
PARTS = 4


def convert(log_path, out_path):
    games, cur = [], None
    for line in open(log_path, encoding="utf-8"):
        f = line.rstrip("\n").split("|")
        if f[0] == "START":
            cur = {"winner": None, "draws": {}, "ends": 0}
            games.append(cur)
        elif f[0] == "DRAW":
            cards = cur["draws"].setdefault(f[2], [])
            if f[1] not in cards:
                cards.append(f[1])
        elif f[0] == "END":
            cur["ends"] += 1
            cur["winner"] = None if f[1] in ("null", "None") else f[1]
    seen, touts = [], []
    for line in open(out_path, encoding="utf-8", errors="replace"):
        if line.startswith("Seen: "):
            p = line.rstrip("\n").split("\t")
            seen.append((p[1], int(p[3]), [x for x in p[4].split("|") if x]))
        elif line.startswith("Timeouts: "):
            touts.append(int(line.rstrip("\n").split("\t")[1]))
    if len(seen) != 2 * len(games) or len(touts) != len(games):
        raise RuntimeError(f"seen {len(seen)} / timeouts {len(touts)} lines for {len(games)} games")
    for i, g in enumerate(games):
        if g.pop("ends") > 1:
            raise RuntimeError(f"game {i}: more than one end, rollout copies are being logged")
        g["hand_end"] = {}
        for deck, turn, cards in seen[2 * i: 2 * i + 2]:
            g["hand_end"][deck] = sorted({c.rsplit("@", 1)[0] for c in cards if c.endswith("@Hand")})
            g["turns"] = turn
        g["timeouts"] = touts[i]
        if g["draws"] and set(g["hand_end"]) != set(g["draws"]):
            raise RuntimeError(f"game {i}: deck names differ between log and out")
    return games


os.makedirs(os.path.dirname(OUT), exist_ok=True)
t0, attempts = time.time(), []


def start(k):
    log, out = f"{OUT}.{k}.log", f"{OUT}.{k}.out"
    if os.path.exists(log):
        os.remove(log)
    cmd = ["java", "-Xmx2g", "-XX:+UseSerialGC", "-jar", JAR, "sim", "-D", DECKS, "-pairs", str(k), str(PARTS),
           "-s", SEED, "-a", PROFILE, "-mc", MC, "-q"] + (["-n", str(LIMIT)] if LIMIT else [])
    env = dict(os.environ, L1_LOG=log, FORGE_SIM_SEEN="1")
    return subprocess.Popen(cmd, cwd=os.path.join(REPO, "forge-gui"), env=env, stdout=open(out, "w"),
                            stderr=open(out + ".err", "w"))


def finish(k, code):
    """落ちた分割は最初からやり直す(乱数の種は試合ごとに決まっている)。"""
    for attempt in range(1, 4):
        try:
            if code:
                raise RuntimeError(f"exit code {code}")
            return convert(f"{OUT}.{k}.log", f"{OUT}.{k}.out")
        except (OSError, RuntimeError, ValueError, IndexError) as ex:
            tail = "".join(open(f"{OUT}.{k}.out{x}", errors="replace").read()[-2000:] for x in ("", ".err"))
            attempts.append(f"part {k} attempt {attempt}: {ex}")
            print(attempts[-1], "\n", tail, flush=True)
            if attempt < 3:
                code = start(k).wait()
    sys.exit(f"part {k} failed 3 times")


procs = []
for k in range(PARTS):  # 同時に起動すると、初回のフォルダ作成がぶつかって落ちる
    procs.append(start(k))
    time.sleep(10)
codes = [p.wait() for p in procs]
games = []
for k in range(PARTS):
    games += finish(k, codes[k])
n = len([f for f in os.listdir(DECKS) if f.endswith(".dck")])
expected = PARTS * LIMIT if LIMIT else n * (n - 1) // 2
if len(games) != expected:
    sys.exit(f"games {len(games)} / {expected}")
json.dump(games, open(OUT, "w"))
text = "".join(open(f"{OUT}.{k}.out{x}", errors="replace").read() for k in range(PARTS) for x in ("", ".err"))
info = {"games": len(games), "seconds": round(time.time() - t0), "retries": attempts, "no_winner": sum(g["winner"] is None for g in games),
        "timeouts": sum(g["timeouts"] for g in games), "exceptions": text.count("Exception"),
        "skipped_abilities": text.count("AI could not evaluate"),
        "mc": [x for x in text.split("\n") if x.startswith("FLATMC-STATS")]}
json.dump(info, open(OUT.replace(".json", ".info"), "w"), indent=1)
print(json.dumps(info, indent=1))
