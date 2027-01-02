# session-analyzer

:gb: [English README](README.md)

**セッションのログから、論文に書く数値と図まで。** 累積記録も、対応法則 (matching law) も、需要曲線も。行動分析学の分析を 1 つにまとめた Python のライブラリです。

<table>
<tr>
<td align="center"><img src="docs/assets/figures/cumulative_record.png" width="250" alt="累積記録"><br>累積記録</td>
<td align="center"><img src="docs/assets/figures/matching_law.png" width="250" alt="対応法則"><br>対応法則</td>
<td align="center"><img src="docs/assets/figures/demand_curve.png" width="250" alt="需要曲線"><br>需要曲線</td>
</tr>
<tr>
<td align="center"><img src="docs/assets/figures/delay_discounting.png" width="250" alt="遅延割引"><br>遅延割引</td>
<td align="center"><img src="docs/assets/figures/generalization_gradient.png" width="250" alt="般化勾配"><br>般化勾配</td>
<td align="center"><img src="docs/assets/figures/resurgence.png" width="250" alt="リサージェンス"><br>リサージェンス</td>
</tr>
</table>

<p align="center"><i>点に曲線を当てはめ、値を出すのがこのライブラリの仕事です。データは例のために作りました。<a href="docs/generate_figures.py">図を描いたスクリプト</a></i></p>

- **ログを渡せば図になります。** 累積記録はコマンド 1 つ。設定は要りません。
- **指標は関数 1 つ。** 強化後休止も、一般化対応法則の感度と偏好も、リストを渡すだけです。
- **何を分析すればいいかも教えます。** スケジュールの式から、そのデザインに合う分析を挙げます。
- **式の出どころが分かります。** 分析ごとに、もとになった論文と、結果をどう確かめたかを[表](docs/ja/reference-values.md)にしてあります。

```bash
pip install operantkit-session-analyzer
operantkit-analyze plot session.txt -o record.png    # 累積記録
```

Python 3.11 以上で使えます。import 名は `session_analyzer` です。

## 時刻のリストが、指標になる

ログがなくても始められます。手元の表計算から時刻を写せば、それで十分です。

```python
from session_analyzer.analytics import compute_prps, estimate_matching_parameters

# 強化後休止: 強化子から次の反応までの秒数
responses = [4, 5, 6, 7, 8, 15, 16, 17, 18, 19, 29, 30, 31, 32, 33]
print(compute_prps([8, 19, 33], responses))
# [7, 10]

# 一般化対応法則: 4 つの条件の反応の比と強化子の比
fit = estimate_matching_parameters([0.36, 0.63, 1.92, 3.35], [0.25, 0.5, 2.0, 4.0])
print(round(fit.sensitivity, 2), round(fit.bias, 2))
# 0.8 0.09
```

## 式から、見るべき図が決まる

| スケジュール | 提案される分析の例 |
|---|---|
| `Conc(VI 30-s, VI 60-s, COD=2-s)` | 対応法則、強化後休止、反応間時間の分布 |
| `PR 5` | ブレイクポイント、需要曲線 |
| `DRL 10-s` | 反応間時間の分布 |

どの提案にも理由が付きます。[分析の提案 →](docs/ja/suggestions.md)

## 問いから探す

| 知りたいこと | 分析の例 |
|---|---|
| いつ、どんなまとまりで反応したか | 強化後休止、反応間時間、バウト、比率のラン |
| どちらを、どれだけ選んだか | 一般化対応法則、時間配分、並立連鎖 |
| どれだけの価値があるか | ブレイクポイント、需要曲線、遅延割引と確率割引 |
| 時間や刺激をどう見分けたか | ピーク手続き、般化勾配、信号検出 |
| やめた行動は戻ってくるか | リサージェンス、復元、行動モメンタム |
| CS に何を学んだか | サイントラッキングとゴールトラッキング、Rescorla–Wagner モデル |
| 介入は効いたか | [単一事例デザイン](docs/ja/analyses/single-case.md)の水準・傾向・重なり |
| 観察者の記録は信用できるか | インターバル記録、観察者間一致 |

[ほかの分析も含む一覧と出典 →](docs/ja/modules.md) [式と図 →](docs/ja/analyses/index.md)

## ログはどこから

| ログのもと | パッケージ |
|---|---|
| これから走らせるセッション | [operantkit-cli →](https://github.com/OperantKit/operantkit-cli) |
| 手元の MED-PC のデータ | [session-recorder →](https://github.com/OperantKit/session-recorder) (一緒に入ります) |

走っている最中に見るなら [session-visualizer →](https://github.com/OperantKit/session-visualizer) です。

コマンドの `plot`・`diff-plot`・`latency`・`breakpoint` は、スケジュールが効いている時間だけを使います。馴化の間の反応は除き、その数を知らせます。[別の部分を選ぶ →](docs/ja/usage.md#コマンドライン)

## 報告する前に

- 検算の深さは分析ごとに違います。照合の表で `not-retrieved` か `properties` と付いた分析は、文献に載った数値とは比べていません。結果を原著と照らし合わせてください。[分析ごとの確かめ方 →](docs/ja/reference-values.md)
- NaN と負の時刻は、ほとんどの関数で検査しません。先に取り除いてください。

## さらに詳しく

- [ログの読み方とコマンドの使い方](docs/ja/usage.md)
- [AI のコーディングエージェント向けの案内](AGENTS.md)

開発するときは、clone した中で `pip install -e ".[dev]"` と `pytest` を実行します。

MIT ライセンスです。[LICENSE](LICENSE) を参照してください。
