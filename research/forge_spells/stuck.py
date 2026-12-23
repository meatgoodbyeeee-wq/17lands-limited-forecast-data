"""手札に残った割合(見えたカードのうち、試合終了時に手札にあった割合)を AI ごとに比べる。
使い方: python3 -I stuck.py <forge の cardsfolder> <対戦ログ...>。デッキ名の末尾 #1 が比較相手(NoMCOld)。"""
import collections, pathlib, re, sys

FIXED = ["Glen Elendra's Answer", "Mirrorform", "Winnowing", "Soul Immolation", "Run Away Together",
         "Enter the Avatar State", "Redirect Lightning", "Fatal Fissure", "How to Start a Riot", "Day of Black Sun",
         "Destined Confrontation", "Crashing Wave", "Pull Through the Weft", "Close Encounter", "Depressurize", "Sokka's Haiku"]
kind = {}
for f in pathlib.Path(sys.argv[1]).glob('*/*.txt'):
    t = f.read_text(errors='replace')
    n, y = re.search(r'^Name:(.*)', t, re.M), re.search(r'^Types:(.*)', t, re.M)
    if n and y:
        kind[n[1].strip()] = 'spell' if re.search('Instant|Sorcery', y[1]) else 'creature' if 'Creature' in y[1] else 'other'
S = collections.defaultdict(lambda: [0, 0])
for f in sys.argv[2:]:
    for l in open(f, errors='replace'):
        if l.startswith('H2H-SEEN'):
            _, who, cards = l.rstrip('\n').split('\t')[:3]
            arm = 'old' if who.rsplit('#', 1)[1] == '1' else 'new'
            for x in cards.split('|'):
                if '@' in x:
                    c, z = x.rsplit('@', 1)
                    for k in (kind.get(c, 'unknown'), c) + (('FIXED16',) if c in FIXED else ()):
                        S[k, arm][0] += 1
                        S[k, arm][1] += z == 'H'
for k in ['spell', 'creature', 'other', 'unknown', 'FIXED16'] + FIXED:
    print(k, *(f"{a}: {S[k, a][1]}/{S[k, a][0]} = {100 * S[k, a][1] / max(1, S[k, a][0]):.1f}%" for a in ('old', 'new')), sep='\t')
