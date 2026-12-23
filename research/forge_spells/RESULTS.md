# AI が使わないスペルの修正(2026-12-23、探索的)

**結論**: 手札に残りやすかったスペル16種を AI が使うようになった。普通のデッキの直接対戦で、元の AI に 51.7% ±0.4(906組、1,812試合)。先に決めた基準(50% を標準誤差の2倍より大きく上回る)を満たした。サキヨミ™ の予測が良くなるかは、まだ測っていない。

## 手札に残った割合(同じ対戦、見えたカードのうち試合終了時に手札にあった割合)

| | 元の AI | 修正後 |
|---|---|---|
| 直した16種 | 88.0%(412/468) | 36.9%(171/464) |
| インスタント・ソーサリー全体 | 28.3% | 22.8% |
| クリーチャー | 13.1% | 13.4% |

カードごとの値は `python3 -I stuck.py <cardsfolder> <ログ>` で出る。割合の区間は計算していない。修正後も5割前後残るのは、Glen Elendra's Answer、Redirect Lightning、How to Start a Riot、Destined Confrontation、Pull Through the Weft、Sokka's Haiku。

## 勝率

| | 組 | 勝率 |
|---|---|---|
| ECL | 306 | 51.8% ±0.7 |
| EOE | 306 | 50.7% ±0.6 |
| TLA | 294 | 52.7% ±0.7 |
| 全体 | 906 | 51.7% ±0.4 |

EOE だけでは差があるとは言えない。

## 使わなかった理由と直し方

1. **効果を1つずつ別々に判断し、1つでも断ると唱えない**(いちばん多い)。カード全体で得か損かを決める判断を足した(`WholeSpellAi`、カードのスクリプトの `AIWhole$` で指定、13種)。Glen Elendra's Answer、Mirrorform、Winnowing、Soul Immolation、Run Away Together、Redirect Lightning、Fatal Fissure、How to Start a Riot、Day of Black Sun、Destined Confrontation、Crashing Wave、Close Encounter、Depressurize。
2. **「AI には使えない」の印**(1. のうち Winnowing、Destined Confrontation、Run Away Together、Close Encounter)。判断を足したうえで印を外した。
3. **おまけの効果の対象が無いと、本体まで断る**(Pull Through the Weft、Sokka's Haiku)。「最大N つ」の対象が無いときと、アンタップする土地が無いときも唱える。これは他のカードにも効く。
4. **書き方のせいで強化の呪文と認識されない**(Enter the Avatar State)。スクリプトを書き直した。比較相手にも効くので、勝率と割合の差には入っていない。
5. 対象を取らない打ち消しの評価で起きるエラーを直した。

## 注意

- 1回目の対戦(571組、51.1% ±0.4)は、比較相手が元の AI より弱い設定だったので採用しない。設定を直し、新しい乱数の種で1回だけやり直した(PLAN.md の「事後の変更」)。
- 先読みなしの AI 同士の結果。いちばん強い設定(MCMaxBlock)での効果は測っていない。
- 直した16種は、ECL・EOE・TLA の過去の対戦で残っていたカードから選んだ。別のセットで同じだけ強くなるとは言えない(3. だけは他のセットにも効きうる)。
- AI まわりの自動テスト203件は全部通った。コードは forge の forge-selfplay-mc に手元でコミットしただけで、push していない(パッチは /mnt/project-files/forge-selfplay/spell-fixes-2026-12-23.patch)。
- 凍結済みの TRK の値は変えていない。
