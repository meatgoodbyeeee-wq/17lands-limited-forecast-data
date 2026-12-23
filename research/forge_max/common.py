"""同じカードだけで腕を比べる(探索的)。research/ から: python3 -I forge_max/common.py"""
import sys
import numpy as np
sys.path.insert(0, "forge_debias")
import score  # noqa: E402

P = {"NoMC": "forge_mc/games/NoMC/{}", "MCBroad": "forge_mc/games/MCBroad/{}", "MCMaxBlock": "forge_max/games/{}"}
T = {}
for a, p in P.items():
    score.GDIR = p
    d = score.build("ECL")[0]
    score.evaluate(d)
    T[a] = d.set_index("k")
idx = T["NoMC"].index.intersection(T["MCBroad"].index).intersection(T["MCMaxBlock"].index)
rk = lambda v: np.argsort(np.argsort(v)).astype(float)
def stats(t, i, col):
    e, a, p = (t[c].values[i] for c in (col, "a", "p"))
    return np.corrcoef(rk(e), rk(a - p))[0, 1], np.abs(a - p - 0.1 * e).mean() - np.abs(a - p).mean()
print("cards", len(idx), list(T["NoMC"].columns))
rng = np.random.default_rng(1)
B = [rng.integers(0, len(idx), len(idx)) for _ in range(4000)]
for col in ("e", "e_ct"):
    S = {k: stats(t.loc[idx], np.arange(len(idx)), col) for k, t in T.items()}
    print(col, {k: tuple(round(x, 3) for x in v) for k, v in S.items()})
    for a in ("NoMC", "MCBroad"):
        D = np.array([np.subtract(stats(T["MCMaxBlock"].loc[idx], b, col), stats(T[a].loc[idx], b, col)) for b in B])
        print("  MCMaxBlock -", a, "corr, MAE diff", np.round(np.subtract(S["MCMaxBlock"], S[a]), 3), "95%", np.round(np.percentile(D, [2.5, 97.5], axis=0).T, 3).tolist())
