"""クリーチャー − スペルの差の変化(参考)。research/ から: python3 -I forge_max/gap.py"""
import sys
import numpy as np
sys.path.insert(0, "forge_debias")
import score  # noqa: E402
P = {"ECL": ("forge_mc/games/NoMC/{}", "forge_max/games/{}"), **{c: ("forge_max/games/NoMC/{}", "forge_max/games/MCMaxBlock/{}") for c in ("EOE", "TLA")}}
rng, all_, var = np.random.default_rng(1), [], []
for code, paths in P.items():
    t = []
    for p in paths:
        score.GDIR = p
        t.append(score.build(code)[0].set_index("k"))
    j = t[0].index.intersection(t[1].index)
    df, tg = t[1].loc[j].e_raw - t[0].loc[j].e_raw, t[0].loc[j].tg
    c, s = df[tg == "creature"].values, df[tg == "instant_sorcery"].values
    b = [rng.choice(c, len(c)).mean() - rng.choice(s, len(s)).mean() for _ in range(5000)]
    all_.append(c.mean() - s.mean()); var.append(np.var(b))
    print(code, len(j), "change %.2f se %.2f" % (all_[-1], var[-1] ** .5), "corr %.2f" % np.corrcoef(t[0].loc[j].e_raw, t[1].loc[j].e_raw)[0, 1])
print("mean of 3 sets %.2f se %.2f" % (np.mean(all_), sum(var) ** .5 / 3))
