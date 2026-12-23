"""PLAN.md 3段目の判定。research/ から: python3 -I forge_max/replicate.py [JSON_OUT]"""
import json
import sys

import numpy as np

sys.path.insert(0, "forge_debias")
import score  # noqa: E402

PATHS = {
    "EOE": {"NoMC": "forge_max/games/NoMC/{}", "MCMaxBlock": "forge_max/games/MCMaxBlock/{}"},
    "TLA": {"NoMC": "forge_max/games/NoMC/{}", "MCMaxBlock": "forge_max/games/MCMaxBlock/{}"},
    "ECL": {"NoMC": "forge_mc/games/NoMC/{}", "MCMaxBlock": "forge_max/games/{}"},
}
SETS = sys.argv[2].split(",") if len(sys.argv) > 2 else list(PATHS)
L, res = {}, {}
for code in SETS:
    t = {}
    for arm, path in PATHS[code].items():
        score.GDIR = path
        d, meta, _ = score.build(code)
        ev = score.evaluate(d)
        t[arm] = d.set_index("k")
        res[f"{code} {arm}"] = {"games": meta["games"], "cards": meta["scored_cards"], "reliability": meta["reliability"],
                                "ai_timeouts": meta["ai_timeouts"], "creature_minus_spell": ev["creature_minus_spell"],
                                "keep_rate": ev["keep_rate_by_type"]}
    j = t["NoMC"].index.intersection(t["MCMaxBlock"].index)
    r = (t["NoMC"].loc[j].a - t["NoMC"].loc[j].p).values
    err = {a: np.abs(r - 0.10 * t[a].loc[j].e_ct.values) for a in t}
    # 列: MCMaxBlock - NoMC、MCMaxBlock - p だけ、NoMC - p だけ
    L[code] = np.stack([err["MCMaxBlock"] - err["NoMC"], err["MCMaxBlock"] - np.abs(r), err["NoMC"] - np.abs(r)], 1)

rng = np.random.default_rng(1)


def pooled(codes):
    x = np.concatenate([L[c] for c in codes])
    b = np.array([np.concatenate([L[c][rng.integers(0, len(L[c]), len(L[c]))] for c in codes]).mean(0) for _ in range(4000)])
    lo, hi = np.percentile(b, [2.5, 97.5], axis=0)
    names = ("Max-NoMC", "Max-p", "NoMC-p")
    return {"cards": len(x), **{n: {"mae_diff": x[:, i].mean(), "ci95": [lo[i], hi[i]]} for i, n in enumerate(names)}}


if {"EOE", "TLA"} <= set(SETS):
    res["PRIMARY EOE+TLA"] = pooled(["EOE", "TLA"])
    res["replicated"] = bool(res["PRIMARY EOE+TLA"]["Max-NoMC"]["ci95"][1] < 0)
for c in SETS:
    res[f"pooled {c}"] = pooled([c])
if len(SETS) == 3:
    res["pooled all"] = pooled(SETS)
print(json.dumps(res, ensure_ascii=False, indent=1, default=float))
if len(sys.argv) > 1 and sys.argv[1] != "-":
    json.dump(res, open(sys.argv[1], "w"), ensure_ascii=False, indent=1, default=float)
