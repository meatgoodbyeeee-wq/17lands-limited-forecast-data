"""PLAN.md の判定。research/ から: python3 -I forge_theme/compare.py [JSON_OUT]"""
import json
import sys

import numpy as np

sys.path.insert(0, "forge_debias")
sys.path.insert(0, "forge_theme")
import score  # noqa: E402

COND = {"random/off": ("forge_spells/games/NoMC/{}", "forge_debias/decks/{}"),
        "random/guard": ("forge_theme/games/random/NoMCGuard/{}", "forge_debias/decks/{}"),
        "theme/off": ("forge_theme/games/theme/NoMC/{}", "forge_theme/decks/{}"),
        "theme/guard": ("forge_theme/games/theme/NoMCGuard/{}", "forge_theme/decks/{}")}
SETS = ["ECL", "EOE", "TLA"]
WATCH = {score.norm(n) for n in ("Aang's Iceberg", "Gristle Glutton", "Champion of the Weird", "Yue, the Moon Spirit", "Dawnhand Dissident")}
load = score.games


def games(code):
    """デッキの置き場所にあるデッキどうしの試合だけを使う(PLAN.md の「対戦のあと、採点の前の変更」)。"""
    names = set(score.deck_contents(code))
    return [g for g in load(code) if set(g["draws"]) <= names]


score.games = games
rng = np.random.default_rng(1)
res, X = {"sets": {}, "watch": {}}, {}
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
    j = t["random/off"].index
    for c in COND:
        j = j.intersection(t[c].index)
    b = t["random/off"].loc[j]
    X[s] = {"a": b.a.values, "r": (b.a - b.p).values, **{c: t[c].loc[j].e_raw.values for c in COND}, **{c + " ct": t[c].loc[j].e_ct.values for c in COND}}
    for k in j[[x in WATCH for x in j]]:
        res["watch"][k] = {"actual": round(float(b.a[k]), 1), **{c: round(float(t[c].e_raw[k] - t[c].e_raw.mean()), 1) for c in COND}}


def stat(ix):
    corr = {c: np.mean([np.corrcoef(X[s][c][ix[s]], X[s]["a"][ix[s]])[0, 1] for s in SETS]) for c in COND}
    mae = {c: np.mean(np.concatenate([np.abs(X[s]["r"][ix[s]] - 0.10 * X[s][c + " ct"][ix[s]]) for s in SETS])) for c in COND}
    out = []
    for m in (corr, mae):
        out += [(m["theme/off"] + m["theme/guard"] - m["random/off"] - m["random/guard"]) / 2,
                (m["random/guard"] + m["theme/guard"] - m["random/off"] - m["theme/off"]) / 2]
    return np.array(out + list(corr.values()) + list(mae.values()))


full = stat({s: np.arange(len(X[s]["a"])) for s in SETS})
B = np.array([stat({s: rng.integers(0, len(X[s]["a"]), len(X[s]["a"])) for s in SETS}) for _ in range(4000)])
lo, hi = np.percentile(B, [1.25, 98.75], axis=0)
names = ["corr: theme effect", "corr: guard effect", "mae: theme effect", "mae: guard effect"] + ["corr " + c for c in COND] + ["mae " + c for c in COND]
res["result"] = {n: {"value": float(full[i]), "ci97.5": [float(lo[i]), float(hi[i])]} for i, n in enumerate(names)}
res["theme_closer"], res["guard_closer"] = bool(lo[0] > 0), bool(lo[1] > 0)
res["cards"] = {s: len(X[s]["a"]) for s in SETS}
print(json.dumps(res, ensure_ascii=False, indent=1))
if len(sys.argv) > 1:
    json.dump(res, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
