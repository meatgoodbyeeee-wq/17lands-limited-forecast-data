"""PLAN.md 2段目の比較(forge_mc/compare.py に腕を1つ足したもの)。research/ から: python3 -I forge_max/compare.py [JSON_OUT]"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, "forge_debias")
sys.path.insert(0, "forge_mc")
import score  # noqa: E402

CODE = "ECL"
ARMS = {"nov": "forge_debias/games/{}", "NoMC": "forge_mc/games/NoMC/{}", "MCBroad": "forge_mc/games/MCBroad/{}",
        "MCMaxBlock": "forge_max/games/{}"}
res, tab = {}, {}
for arm, path in ARMS.items():
    if not os.path.isdir(path.format(CODE)):
        continue
    score.GDIR = path
    d, meta, cs = score.build(CODE)
    ev = score.evaluate(d)
    tab[arm] = d.set_index("k")
    res[arm] = {"meta": meta, "mae_p": ev["mae_p"], "e": ev["e"], "e_ct": ev["e_ct"], "iwd": ev["iwd"],
                "creature_minus_spell": ev["creature_minus_spell"], "keep_rate": ev["keep_rate_by_type"]}


def gap(x, y):
    """クリーチャー − スペルの平均の差の、腕の間の変化(同じカード)。カードの再標本化で標準誤差。"""
    j = x.index.intersection(y.index)
    df = (y.loc[j].e_raw - x.loc[j].e_raw)
    tg = x.loc[j].tg
    c, s = df[tg == "creature"].values, df[tg == "instant_sorcery"].values
    rng = np.random.default_rng(1)
    b = [rng.choice(c, len(c)).mean() - rng.choice(s, len(s)).mean() for _ in range(5000)]
    return {"change_pp": float(c.mean() - s.mean()), "se": float(np.std(b)), "cards": int(len(j))}


for a, b in (("NoMC", "MCBroad"), ("nov", "NoMC"), ("nov", "MCBroad"),
             ("NoMC", "MCMaxBlock"), ("MCBroad", "MCMaxBlock")):
    if a in tab and b in tab:
        j = tab[a].index.intersection(tab[b].index)
        res[f"{a}->{b}"] = {"gap": gap(tab[a], tab[b]), "corr_e_raw": float(np.corrcoef(tab[a].loc[j].e_raw, tab[b].loc[j].e_raw)[0, 1])}
print(json.dumps(res, ensure_ascii=False, indent=1, default=float))
if len(sys.argv) > 1:
    json.dump(res, open(sys.argv[1], "w"), ensure_ascii=False, indent=1, default=float)
