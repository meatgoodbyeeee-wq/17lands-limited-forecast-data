"""confirm/PLAN.md の判定。research/ から: python3 -I forge_theme/confirm.py [JSON_OUT]"""
import json
import sys

import numpy as np

sys.path.insert(0, "forge_debias")
import score  # noqa: E402

COND = {"random": ("forge_theme/confirm/games/random/NoMCGuard/{}", "forge_theme/confirm/decks_random/{}"),
        "theme": ("forge_theme/confirm/games/theme/NoMCGuard/{}", "forge_theme/confirm/decks_theme/{}")}
SETS = ["TDM", "DFT", "FDN"]
rng = np.random.default_rng(1)
res, L = {"sets": {}}, {}
for s in SETS:
    t = {}
    for c, (g, d) in COND.items():
        score.GDIR, score.DECKS = g, d
        df, meta, _ = score.build(s)
        assert meta["games"] == 6240, (s, c, meta["games"])
        t[c] = df.set_index("k")
        ev = score.evaluate(df)
        res["sets"][f"{s} {c}"] = {"cards": len(df), "corr": float(df.e_raw.corr(df.a)), "gap": ev["creature_minus_spell"]["e_raw"],
                                   "gap_actual": ev["creature_minus_spell"]["a"], "reliability": meta["reliability"], "ai_timeouts": meta["ai_timeouts"]}
    j = t["random"].index.intersection(t["theme"].index)
    r = (t["random"].loc[j].a - t["random"].loc[j].p).values
    e = {c: np.abs(r - 0.10 * t[c].loc[j].e_ct.values) for c in COND}
    L[s] = np.stack([e["theme"] - e["random"], e["theme"] - np.abs(r), e["random"] - np.abs(r)], 1)


def summary(sets):
    x = np.concatenate([L[s] for s in sets])
    b = np.array([np.concatenate([L[s][rng.integers(0, len(L[s]), len(L[s]))] for s in sets]).mean(0) for _ in range(4000)])
    lo, hi = np.percentile(b, [2.5, 97.5], axis=0)
    return {"cards": len(x), **{n: {"mae_diff": float(x[:, i].mean()), "ci95": [float(lo[i]), float(hi[i])]}
                                for i, n in enumerate(("theme - random", "theme - p only", "random - p only"))}}


res["PRIMARY"] = summary(SETS)
res["confirmed"] = res["PRIMARY"]["theme - random"]["ci95"][1] < 0
res.update({f"set {s}": summary([s]) for s in SETS})
print(json.dumps(res, ensure_ascii=False, indent=1))
if len(sys.argv) > 1:
    json.dump(res, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
