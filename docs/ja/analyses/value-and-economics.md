# 価値・行動経済学

[← カタログ目次](index.md) · [English](../../en/analyses/value-and-economics.md)

強化子の価値指標：被験体がどこまで応答労力を払うか、価値が遅延・価格で
どれほど急峻に割り引かれるか、2 つの選択肢の無差異点はどこか。

---

### `breakpoint` — `BreakpointResult` (Progressive Ratio)

- **テーマ** — PR スケジュールでは比率要件が漸増し、被験体が十分に長い pause を入れた時点でセッション終了とみなす。最後に完了した比率 (**breakpoint**) が強化子有効性の指標。薬物自己投与・齧歯類行動経済学の標準。
- **出力** — `BreakpointResult(breakpoint_ratio=28, n_ratios_completed=12, terminal_pause_sec=312.4, threshold_sec=300.0, method="pause_threshold")`
- **引用** — Richardson, N. R., & Roberts, D. C. S. (1996). Progressive ratio schedules in drug self-administration studies in rats. *Journal of Neuroscience Methods*, 66(1), 1-11. <https://doi.org/10.1016/0165-0270(95)00153-0>

![完了比率 vs 完了番号、breakpoint マーカ付き](../../assets/figures/breakpoint.png)

### `demand_curve` — `DemandParameters` (指数需要、**heavy tier**)

- **テーマ** — 単位価格 `P` の関数としての消費量 `Q`。Hursh & Silberberg (2008) は essential value (`1/α`) を返す 3 パラメータ指数式を提案。薬物・食物の行動経済学の標準。
- **式** — `log10 Q = log10 Q0 + k · (exp(-α · Q0 · P) - 1)`
- **出力** — `DemandParameters(q0=62.1, alpha=0.0023, k=2.9, r_squared=0.96, n=10, p_max=18.7, o_max=1162.0)`
- **引用** — Hursh, S. R., & Silberberg, A. (2008). Economic demand and essential value. *Psychological Review*, 115(1), 186-198. <https://doi.org/10.1037/0033-295X.115.1.186>

![log-log 軸の指数需要曲線、P_max マーカ付き](../../assets/figures/demand_curve.png)

### Unit-price 弾力性 — `UnitPriceElasticity`

- **テーマ** — 指数需要の補完となる、消費量を unit price (`responses / dose`) に対して log-log 線形回帰した OLS 傾き ``α``。同じ unit price を持つ操作は同じ消費量を支持する (Hursh, 1980, 1991)。`|α| > 1` は *elastic*、`|α| < 1` は *inelastic*。
- **式** — `log Q = α · log P + c`
- **出力** — `UnitPriceElasticity(elasticity=-1.18, intercept=4.05, r_squared=0.99, n=8, is_elastic=True, is_inelastic=False)`
- **引用** — Hursh, S. R. (1980). Economic concepts for the analysis of behavior. *JEAB*, 34(2), 219-238. <https://doi.org/10.1901/jeab.1980.34-219>

![log-log unit-price 弾力性](../../assets/figures/unit_price.png)

### Cross-price 弾力性 — `CrossPriceElasticity`

- **テーマ** — `log Q_A` を `log P_B` に対して線形回帰した傾き — 強化子 A の消費が強化子 B の価格にどう依存するか。正なら代替財、負なら補完財、ほぼ 0 なら独立 (Hursh & Roma, 2013)。
- **出力** — `CrossPriceElasticity(elasticity=0.62, intercept=2.31, r_squared=0.96, n=6, relationship="substitutes")`
- **引用** — Hursh, S. R., & Roma, P. G. (2013). Behavioral economics and empirical public policy. *JEAB*, 99(1), 98-124. <https://doi.org/10.1002/jeab.7>

### 多財 cross-elasticity 行列 — `CrossElasticityMatrix`

- **テーマ** — 単一ペアの `CrossPriceElasticity` を ``K × K`` 行列 `ε_{ij} = d log Q_i / d log P_j` に一般化。非対角は代替 (正)/ 補完 (負) を、対角は own-price 弾力性を表す。`compute_cross_elasticity_matrix` は各セルで log-log OLS を行い、有効ペアが 2 未満のセルは NaN を返す。
- **出力** — `CrossElasticityMatrix(goods=("A", "B", "C"), matrix=((-0.5, 1.0, 0.0), (1.0, -0.5, 0.0), (0.3, 0.0, -0.7)), n_conditions=5)`
- **引用** — Hursh, S. R., & Roma, P. G. (2013). Behavioral economics and empirical public policy. *JEAB*, 99(1), 98-124. <https://doi.org/10.1002/jeab.7>

![多財クロス弾力性ヒートマップ](../../assets/figures/cross_elasticity_matrix.png)

### 遅延割引 — `HyperbolicDiscountingParameters` / `HyperboloidDiscountingParameters`

- **テーマ** — 強化子の主観的価値が遅延でどう低下するか。Mazur の双曲式が動物標準。Myerson & Green の hyperboloid は分母全体を指数 `s` で累乗し、ヒトのデータの多くをよりよく記述する。(Rachlin 2006 の `V = A / (1 + k·D^s)` は遅延そのものを `s` 乗する別の関数。) `k` が大きいほど割引が急 (衝動性高)。
- **式** — Hyperbolic `V = A / (1 + k·D)` · Hyperboloid `V = A / (1 + k·D)^s`
- **出力 (hyperbolic)** — `HyperbolicDiscountingParameters(k=0.031, r_squared=0.95, n=7)`
- **出力 (hyperboloid)** — `HyperboloidDiscountingParameters(k=0.022, s=0.81, r_squared=0.97, n=7)`
- **引用** — Mazur, J. E. (1987). In *Quantitative analyses of behavior, Vol. 5*. / Myerson, J., & Green, L. (1995). Discounting of delayed rewards: Models of individual choice. *JEAB*, 64(3), 263-276. <https://doi.org/10.1901/jeab.1995.64-263> / Rachlin, H. (2006). Notes on discounting. *JEAB*, 85(3), 425-435. <https://doi.org/10.1901/jeab.2006.85-05>

![双曲割引曲線](../../assets/figures/delay_discounting.png)

### 確率割引 — `HyperbolicProbabilityDiscountingParameters`

- **テーマ** — 強化子を得る確率が下がると、主観的価値がどう低下するか。Rachlin, Raineri, & Cross (1991) は、遅延割引の双曲線で遅延が入る位置に、得られないほうのオッズ (odds against) `Θ` を置く。`h = 1` なら価値は期待値 `p·V` に等しく、`h > 1` なら期待値より低く、`h < 1` なら高い。
- **式** — `v = V / (1 + h·Θ)`、`Θ = (1 / p) - 1`
- **入力** — 確率は 0 と 1 の間の割合で渡す。0・1・百分率は `ValueError` になる。`p = 0` では `Θ` が定まらず、`p = 1` の扱いは出典に記載がない。
- **出力** — `HyperbolicProbabilityDiscountingParameters(h=2.02, r_squared=0.9999, n=3)`
- **引用** — Rachlin, H., Raineri, A., & Cross, D. (1991). Subjective probability and delay. *JEAB*, 55(2), 233-244. <https://doi.org/10.1901/jeab.1991.55-233>

### 割引データの非系統性 — `NonsystematicDiscountingCheck`

- **テーマ** — 無差異点に割引が現れているかを、モデルの当てはまりではなく点そのものから判定する。Johnson & Bickel (2008) は、2 つの基準のどちらかに当たるデータを非系統的とする。次の遅延で価値が額の 20% を超えて上がる所があれば、`criterion_1` が `True` になる。最長の遅延での価値が、最短の遅延での価値より額の 10% 以上低くなっていなければ、`criterion_2` が `True` になる。データは取り除かない。除外するかどうかは使う側が決める。
- **閾値** — 20% と 10% は、最長の遅延が 25 年のデータで著者が選んだ値で、ほかの実験では別の値や、片方の基準だけが適切なこともあると著者は述べている。遅延が短い実験では、ほとんど割り引かないデータも妥当でありうる。`criterion_1_threshold` と `criterion_2_threshold` で変えられる。
- **確率割引** — `delays` に odds against `(1 / p) - 1` を渡す。
- **出力** — `NonsystematicDiscountingCheck(criterion_1=False, criterion_2=True)`
- **引用** — Johnson, M. W., & Bickel, W. K. (2008). An algorithm for identifying nonsystematic delay-discounting data. *Experimental and Clinical Psychopharmacology*, 16(3), 264-274. <https://doi.org/10.1037/1064-1297.16.3.264>

```python
from session_analyzer.analytics import (
    check_nonsystematic_discounting,
    fit_hyperbolic_probability_discounting,
)

fit_hyperbolic_probability_discounting([0.9, 0.5, 0.1], [82, 33, 5], amount=100)
# HyperbolicProbabilityDiscountingParameters(h=2.02, r_squared=0.9999, n=3)

check_nonsystematic_discounting([1, 7, 30, 90], [95, 95, 94, 93], amount=100)
# NonsystematicDiscountingCheck(criterion_1=False, criterion_2=True)
```

### Adjusting 無差異点 — `IndifferencePoint`

- **テーマ** — *adjusting-amount*(または *adjusting-delay*) 手続き (Mazur, 1987) では、titration 対象の次元が被験体の即時 / 遅延選好に応じて増減する。被験体が無差異になる値に収束する。`IndifferencePoint` は trailing 安定窓の平均と安定フラグを返す。
- **出力** — `IndifferencePoint(indifference_value=49.83, range_in_window=1.5, stable=True, stable_window=6, n_trials=24)`
- **引用** — Mazur, J. E. (1987). An adjusting procedure for studying delayed reinforcement. In *Quantitative analyses of behavior, Vol. 5* (pp. 55-73). Lawrence Erlbaum.

![無差異値に収束する adjusting 軌道](../../assets/figures/indifference_point.png)

### Monetary Choice Questionnaire — `MonetaryChoiceScore`

- **テーマ** — 参加者は項目ごとに、今すぐの少ない金額 (`V`) と、遅延 (`D`) の後の多い金額 (`A`) のどちらかを選ぶ。`score_monetary_choice` は、曲線を当てはめずに、選択から割引率 `k` を全項目と報酬の大きさ別に求める。
- **式** — 項目ごとに、Mazur の双曲線で 2 つの選択肢の価値が等しくなる割引率 `k_i = (A / V − 1) / D` がある (Kaplan et al., 2016, 式 5)。項目を `k_i` の昇順に並べ、項目 `j` の後に切れ目を置くと、`j` までの「すぐ」と、その後の「後で」が切れ目に合う選択になる。合う選択が最も多い切れ目の `sqrt(k_j · k_(j+1))` が `k`。同数の切れ目が複数あれば、その値の幾何平均を取る。`consistency` は合う選択の割合、`geomean_k` は大きさ別の `k` の幾何平均。
- **手順** — Kaplan et al. (2016) の手順で、27 項目なら切れ目の候補は 28 個。Kirby et al. (1999) が書いている候補は、9 段の `k` の間の中点と両端の 10 個。同じ選択でも 2 つの手順で `k` が変わることがあるので、どちらを使ったかを報告に書く。
- **入力** — `item_id` ごとに、すぐもらう方が `0`、後でもらう方が `1`。公開されている質問紙の金額と遅延は同梱していない。`MonetaryChoiceItem` として、提示の順ではなく **`k` の昇順で**渡す (提示の順のままだと `ValueError`)。27 項目版では `overall_edge_k=0.25` を渡すと、上端の値が R パッケージ beezdiscounting と同じになる。
- **欠けた回答と片側だけの回答** — 欠けた回答は `ValueError` になり、項目名が出る。補完はしない。全部同じ側の回答には、その側の端の値を返す (Kirby et al., 1999)。本当の `k` はその外側にあるかもしれない。一貫性が低くても値は返す。Kaplan et al. (2016) は、.75 未満のときは個別の回答を見ることを勧めている。
- **引用** — Kaplan, B. A., Amlung, M., Reed, D. D., Jarmolowicz, D. P., McKerchar, T. L., & Lemley, S. M. (2016). Automating scoring of delay discounting for the 21- and 27-item Monetary Choice Questionnaires. *The Behavior Analyst*, 39(2), 293-304. <https://doi.org/10.1007/s40614-016-0070-9> / Kirby, K. N., Petry, N. M., & Bickel, W. K. (1999). Heroin addicts have higher discount rates for delayed rewards than non-drug-using controls. *Journal of Experimental Psychology: General*, 128(1), 78-87. <https://doi.org/10.1037/0096-3445.128.1.78>

```python
from session_analyzer.analytics import MonetaryChoiceItem, score_monetary_choice

items = [
    MonetaryChoiceItem("a", 100, 200, 100, "small"),  # k = 0.01
    MonetaryChoiceItem("b", 400, 800, 100, "large"),  # k = 0.01
    MonetaryChoiceItem("c", 100, 200, 10, "small"),  # k = 0.1
    MonetaryChoiceItem("d", 400, 800, 10, "large"),  # k = 0.1
    MonetaryChoiceItem("e", 100, 200, 1, "small"),  # k = 1
    MonetaryChoiceItem("f", 400, 800, 1, "large"),  # k = 1
]
score = score_monetary_choice({"a": 0, "b": 1, "c": 0, "d": 1, "e": 1, "f": 1}, items)
print(round(score.overall.k, 4), round(score.overall.consistency, 3))  # 0.0316 0.833
print({m: round(s.k, 4) for m, s in score.by_magnitude.items()})  # {'small': 0.3162, 'large': 0.01}
print(round(score.geomean_k, 4))  # 0.0562
```
