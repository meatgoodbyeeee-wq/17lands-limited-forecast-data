"""PLAN.md 2段目の判定。research/ から: python3 -I forge_spells/gap.py [JSON_OUT]"""
import json
import sys

import numpy as np

sys.path.insert(0, "forge_debias")
import score  # noqa: E402

BEFORE = {"ECL": "forge_mc/games/NoMC/{}", "EOE": "forge_max/games/NoMC/{}", "TLA": "forge_max/games/NoMC/{}"}
AFTER = "forge_spells/games/NoMC/{}"
FIXED = {score.norm(n) for n in (
    "Glen Elendra's Answer", "Mirrorform", "Winnowing", "Soul Immolation", "Run Away Together", "Enter the Avatar State",
    "Redirect Lightning", "Fatal Fissure", "How to Start a Riot", "Day of Black Sun", "Destined Confrontation",
    "Crashing Wave", "Pull Through the Weft", "Close Encounter", "Depressurize", "Sokka's Haiku")}
rng = np.random.default_rng(1)


def boot(x, n=5000):
    return x[rng.integers(0, len(x), (n, len(x)))].mean(1)


def summary(value, b):
    return {"change": float(value), "se": float(b.std()), "ci95": [float(v) for v in np.percentile(b, [2.5, 97.5])]}


res, gaps, boots, fixed, others, mae = {}, [], [], [], [], []
for code, before in BEFORE.items():
    t, info = [], []
    for path in (before, AFTER):
        score.GDIR = path
        d, meta, _ = score.build(code)
        ev = score.evaluate(d)
        t.append(d.set_index("k"))
        info.append({"games": meta["games"], "cards": meta["scored_cards"], "ai_timeouts": meta["ai_timeouts"],
                     "creature_minus_spell": ev["creature_minus_spell"], "keep_rate": ev["keep_rate_by_type"]})
        assert meta["games"] == 6240, (code, path, meta["games"])
    j = t[0].index.intersection(t[1].index)
    old, new = t[0].loc[j], t[1].loc[j]
    diff, spell = (new.e_raw - old.e_raw), old.tg == "instant_sorcery"
    c, s = diff[old.tg == "creature"].values, diff[spell].values
    b = boot(c) - boot(s)
    gaps.append(c.mean() - s.mean())
    boots.append(b)
    is_fixed = np.array([k in FIXED for k in j])
    fixed.append(diff[is_fixed].values)
    others.append(diff[spell & ~is_fixed].values)
    r = (old.a - old.p).values
    mae.append(np.abs(r - 0.10 * new.e_ct.values) - np.abs(r - 0.10 * old.e_ct.values))
    res[code] = {"before": info[0], "after": info[1], "same_cards": len(j), "gap": summary(gaps[-1], b),
                 "fixed_cards": {k: [round(float(old.e_raw[k]), 1), round(float(new.e_raw[k]), 1),
                                     round(float(old.keep_rate[k]), 2), round(float(new.keep_rate[k]), 2)] for k in j[is_fixed]}}
res["PRIMARY gap, mean of 3 sets"] = summary(np.mean(gaps), np.mean(boots, 0))
res["shrunk"] = bool(res["PRIMARY gap, mean of 3 sets"]["ci95"][1] < 0)
for name, x in (("fixed cards e_raw", fixed), ("other spells e_raw", others), ("MAE of p + 0.10 e_ct", mae)):
    x = np.concatenate(x)
    res["reference: " + name] = {"n": len(x), **summary(x.mean(), boot(x))}
print(json.dumps(res, ensure_ascii=False, indent=1))
if len(sys.argv) > 1:
    json.dump(res, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
