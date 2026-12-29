"""噛み合いのあるデッキを作る。forge_debias/gen_decks.py と同じ枠(2色はランダム、非土地23枚、重複なし、クリーチャー11〜17、土地8+9)で、
カードの選び方だけを変える。使うのはカードの文面だけ(勝率、予測値、ピック順は使わない)。

usage (research/ から): python3 -I forge_theme/gen_theme.py <FORGE_DIR> <OUT_DIR> <SET> [seed]
"""
import collections
import itertools
import math
import os
import pathlib
import random
import re
import sys

sys.path.insert(0, "forge_debias")
from gen_decks import BASIC, norm, pool  # noqa: E402

LAMBDA, FOCUS, BALANCE, NJ, ND = 1.2, 2.0, 0.35, 8, 40  # 噛み合い、デッキの主題、出番の均等化の強さ
NUM = r"(?:for each|number of|whenever|if you control|as long as|you control (?:a|an|another|two|three)|other|target|reveal|search|behold|return|sacrifice|tap)"
# テーマ: (それを気にする文面, それを増やす文面)。部族は下で足す
THEMES = {
    "artifact": (rf"{NUM}[^.]*\bartifacts?\b", r"(?m)^Types:.*\bArtifact|create[^.]*(?:artifact|Treasure|Clue|Food|Lander|Map|Robot) (?:creature )?token"),
    "enchantment": (rf"{NUM}[^.]*\benchantments?\b(?! or)", r"(?m)^Types:.*\bEnchantment"),
    "equipment": (r"(?:equipped creatures|equipment you control|an equipment|whenever[^.]*equipment)", r"(?m)^Types:.*Equipment"),
    "+1/+1": (r"(?:whenever[^.]*\+1/\+1 counters?|with (?:a|one or more) (?:\+1/\+1 )?counters? on|proliferate)", r"put[^.]*\+1/\+1 counter|earthbend"),
    "-1/-1": (r"(?:whenever[^.]*-1/-1 counter|with (?:a|one or more) (?:-1/-1 )?counters? on|remove[^.]*counters? from)", r"blight|-1/-1 counter"),
    "spells": (r"(?:instant (?:or|and|and/or) sorcery|noncreature spell|second spell)", r"(?m)^Types:.*\b(?:Instant|Sorcery)"),
    "sacrifice": (r"(?:whenever[^.]*(?:sacrifice|dies)|sacrifice (?:a|an|another) )", r"create[^.]*token|when(?:ever)? (?:this|CARDNAME)[^.]*dies"),
    "graveyard": (r"(?:from your graveyard|in your graveyard)", r"\bmill|surveil|discard"),
    "go wide": (r"creatures you control (?:get|gain|have)|for each creature you control", r"create[^.]*creature tokens?"),
}


def load(forge, names):
    out = {}
    want = {norm(n) for n in names}
    for f in pathlib.Path(forge, "forge-gui/res/cardsfolder").glob("*/*.txt"):
        if norm(f.stem) in want:
            t = f.read_text(errors="replace")
            types = " ".join(re.findall(r"(?m)^Types:(.*)", t))
            oracle = " ".join(re.findall(r"(?m)^Oracle:(.*)", t)).replace("\\n", "\n")
            out[norm(f.stem)] = (types, oracle, "K:Changeling" in t)
    return out


def themes(cards):
    """カードごとの {テーマ: (気にする, 増やす)}"""
    sub = collections.Counter(w for ty, _, _ in cards.values() if "Creature" in ty for w in ty.split() if w not in
                              ("Creature", "Legendary", "Artifact", "Enchantment", "Kindred", "Land"))
    res = {k: {} for k in cards}
    for k, (ty, o, chang) in cards.items():
        for t, (w, p) in THEMES.items():
            res[k][t] = (bool(re.search(w, o, re.I)), bool(re.search(p, f"Types:{ty}\n{o}", re.I)))
        for s, n in sub.items():
            if n < 6:
                continue
            made = re.search(rf"create[^.]*\b{s}\b[^.]*token", o)
            rest = re.sub(r"create[^.]*token[^.]*", "", o)
            res[k]["tribe " + s] = (bool(re.search(rf"\b(?:{s}|{s}s|{s[:-1]}ves)\b", rest)), s in ty.split() or chang or bool(made))
    return res


def synergy(c, T, wants, prov):
    s = 0.0
    for t, (w, p) in T[c].items():
        if w:
            s += min(prov[t], 6) / 6
        if p:
            s += min(wants[t], 3) / 3
    return s


def support(deck, T):
    """気にするカード1枚あたり、そのテーマを増やすほかのカードがデッキに何枚あるか(点検用)"""
    v = [sum(T[d][t][1] for d in deck if d != c) for c in deck for t, (w, _) in T[c].items() if w and t.startswith("tribe")]
    return v


if __name__ == "__main__":
    FORGE, OUT, CODE = sys.argv[1:4]
    rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 20261229)
    p = pool(CODE)
    C = load(FORGE, p.name)
    p = p[p.name.map(norm).isin(C)]
    T = themes(C)
    PAIRS = ["".join(c) for c in itertools.combinations("WUBRG", 2)]
    rows = {n: (norm(n), "Creature" in tl) for n, tl in zip(p.name, p.tl)}
    ok = {pr: [n for n, c in zip(p.name, p.colors) if set(c) <= set(pr)] for pr in PAIRS}
    # 各カードの出番を、無作為のデッキでの期待値に合わせる(噛み合わないカードも測れるように)
    share = {n: sum(23 / len(ok[pr]) for pr in PAIRS if n in ok[pr]) / len(PAIRS) for n in p.name}
    used, made, sup = collections.Counter(), 0, []
    for j in range(NJ):
        d = f"{OUT}/job{j}"
        os.makedirs(d, exist_ok=True)
        for i in range(ND):
            pr = rng.choice(PAIRS)
            # デッキの主題: その2色で「気にする」カードと「増やす」カードの両方が多いテーマほど選ばれやすい
            th = list(next(iter(T.values())))
            focus = rng.choices(th, [(sum(T[rows[n][0]][t][0] for n in ok[pr]) * sum(T[rows[n][0]][t][1] for n in ok[pr])) ** 0.5 for t in th])[0]
            while True:
                deck, wants, prov = [], collections.Counter(), collections.Counter()
                while len(deck) < 23:
                    ncr = sum(rows[n][1] for n in deck)
                    left = 23 - len(deck)
                    cand = [n for n in ok[pr] if n not in deck and (rows[n][1] and ncr < 17 or not rows[n][1] and ncr + left > 11)]
                    w = [math.exp(LAMBDA * min(2.0, synergy(rows[n][0], T, wants, prov)) + FOCUS * any(T[rows[n][0]][focus]) + BALANCE * max(-4.0, min(4.0, share[n] * (made + 8) - used[n]))) for n in cand]
                    n = rng.choices(cand, w)[0]
                    deck.append(n)
                    for t, (a, b) in T[rows[n][0]].items():
                        wants[t] += a
                        prov[t] += b
                if 11 <= sum(rows[n][1] for n in deck) <= 17:
                    break
            made += 1
            used.update(deck)
            sup += support([rows[n][0] for n in deck], T)
            name = f"{CODE.lower()}_t{j}_d{i}_{pr}"
            lines = ["[metadata]", f"Name={name}", "[Main]"] + [f"1 {n}|{CODE}" for n in deck] + [f"8 {BASIC[pr[0]]}", f"9 {BASIC[pr[1]]}"]
            open(f"{d}/{name}.dck", "w").write("\n".join(lines) + "\n")
    p.to_csv(f"{OUT}/pool.csv", index=False)
    u = sorted(used[n] for n in p.name)
    rnd = []
    for _ in range(320):
        pr = rng.choice(PAIRS)
        rnd += support([rows[n][0] for n in rng.sample(ok[pr], 23)], T)
    print(CODE, "decks", made, "pool", len(p), "使用枚数 min/10%/中央/90%/max", u[0], u[len(u) // 10], u[len(u) // 2], u[9 * len(u) // 10], u[-1],
          "| 部族を気にするカード1枚あたりの同族 %.1f(無作為 %.1f)" % (sum(sup) / max(1, len(sup)), sum(rnd) / max(1, len(rnd))),
          "| 部族", [t[6:] for t in next(iter(T.values())) if t.startswith("tribe")])
