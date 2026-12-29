"""リプレイの列の一覧と、列ごとの埋まり方だけを残す。usage: python3 -I schema.py <csv.gz> <out.json>"""
import collections
import csv
import gzip
import json
import re
import sys

csv.field_size_limit(1 << 24)
N = 20000
with gzip.open(sys.argv[1], "rt", encoding="utf-8-sig", newline="") as f:
    r = csv.reader(f)
    head = next(r)
    filled, shape = collections.Counter(), collections.defaultdict(collections.Counter)
    n = 0
    for row in r:
        n += 1
        if n <= N:
            for h, v in zip(head, row):
                if v:
                    k = re.sub(r"_turn_\d+_", "_turn_N_", h)
                    filled[k] += 1
                    # 値そのものではなく形だけ(数字は 9、文字は a)
                    shape[k][re.sub(r"[A-Za-z]+", "a", re.sub(r"\d+", "9", v))[:40]] += 1
cols = list(dict.fromkeys(re.sub(r"_turn_\d+_", "_turn_N_", h) for h in head))
turns = sorted({int(x) for h in head for x in re.findall(r"_turn_(\d+)_", h)})
json.dump({"rows": n, "columns": len(head), "turns": [turns[0], turns[-1]] if turns else [], "sampled": min(n, N),
           "fields": {c: {"filled": filled[c], "shapes": [s for s, _ in shape[c].most_common(4)]} for c in cols}},
          open(sys.argv[2], "w"), indent=1)
