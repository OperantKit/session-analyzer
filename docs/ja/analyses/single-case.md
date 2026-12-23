# 単一事例デザイン

[← カタログ目次](index.md) · [English](../../en/analyses/single-case.md)

1 人の参加者を条件ごとに観察するデザインのための検定。水準・傾向・重なりと
非重複の効果量 (`visual_analysis`、`nonoverlap`) は
[README](../../../README.ja.md#単一事例デザイン) にある。

---

### フェイズデザインの無作為化検定 — `RandomizationTest`

- **テーマ** — 無作為化した AB・ABA・ABAB デザインでは、条件を切り替えるセッションを、許される割り当ての集合から無作為に選ぶ。`phase_randomization_test` は、値の順序を変えずに、集合のすべての割り当てについて統計量を計算し、観測された値以上になる割り当ての割合を返す。
- **式** — `p = #{統計量 >= 観測値 となる割り当て} / #{割り当て}`。観測された割り当ても数に入るので、`p` は 0 にならない。
- **割り当ての集合** — 切り替えを実際に選んだ集合を渡す。既定値は無い。観測されたデザインが集合に入っていなければ `ValueError` になる。

| 引数 | 集合 | `N` セッションでの大きさ |
|---|---|---|
| `min_phase_length=n` | どのフェイズも `n` セッション以上 | AB: `N − 2n + 1`、ABAB: `C(N − 4n + 3, 3)` |
| `start_points=(...)` | B が、挙げたセッションのどれかで始まる。1 から数える (AB だけ) | 挙げた数 |

- **統計量** — `"phase_means"` (既定) は、B のフェイズごとの平均の平均から、A のフェイズごとの平均の平均を引いた値。論文は ABAB に和の差を使う。和の差はこの値の 2 倍で、p は同じになる。`"pooled_means"` は B の全セッションの平均から A の全セッションの平均を引く。フェイズの長さが違うと p が変わりうる。`improvement="decrease"` では符号が逆になる。`two_sided=True` は絶対値を使う。
- **全数か標本か** — 割り当てが `max_exhaustive` (50,000) 以下なら全部を計算する。それより多ければ、観測された割り当て 1 つと、無作為に引いた `n_samples − 1` 個で計算する。`seed` は固定されている。どちらで計算したかは、結果の `exhaustive` と `n_evaluated` でわかる。
- **ありうる最小の p** — `result.smallest_p` は `1 / n_evaluated`。割り当てが 20 通り未満のデザインは、どんなデータでも .05 に届かない。実験の前に確かめる。
- **例** — 作り物のデータ。ABAB で、減ることが改善になる行動：

```python
from session_analyzer.analytics import SingleCaseSeries, phase_randomization_test

case = SingleCaseSeries(
    values=(9, 8, 10, 9, 8, 9, 5, 4, 5, 4, 3, 4, 8, 9, 7, 8, 9, 8, 4, 3, 4, 3, 4, 3),
    phases=("A",) * 6 + ("B",) * 6 + ("A",) * 6 + ("B",) * 6,
    improvement="decrease",
)
result = phase_randomization_test(case, randomized=True, min_phase_length=4)
print(round(result.observed, 2), result.n_assignments, round(result.p_value, 4))
# 4.67 165 0.0061
```

- **出力** — `RandomizationTest(observed=4.67, reference_proportion=0.0061, p_value=0.0061, n_assignments=165, n_evaluated=165, exhaustive=True, seed=None, scheme='min_phase_length', statistic='phase_means', two_sided=False, randomized=True)`
- **引用**
  - Bulté, I., & Onghena, P. (2008). An R package for single-case randomization tests. *Behavior Research Methods*, 40(2), 467-478. <https://doi.org/10.3758/BRM.40.2.467>
  - Bulté, I., & Onghena, P. (2009). Randomization tests for multiple-baseline designs: An extension of the SCRT-R package. *Behavior Research Methods*, 41(2), 477-485. <https://doi.org/10.3758/BRM.41.2.477>
  - Heyvaert, M., & Onghena, P. (2014). Randomization tests for single-case experiments: State of the art, state of the science, and state of the application. *Journal of Contextual Behavioral Science*, 3(1), 51-64. <https://doi.org/10.1016/j.jcbs.2013.10.002>
  - Michiels, B., & Onghena, P. (2019). Randomized single-case AB phase designs: Prospects and pitfalls. *Behavior Research Methods*, 51(6), 2454-2476. <https://doi.org/10.3758/s13428-018-1084-x>
  - Tanious, R., & Onghena, P. (2019). Randomized single-case experimental designs in healthcare research: What, why, and how? *Healthcare*, 7(4), 143. <https://doi.org/10.3390/healthcare7040143>

#### 開始点を無作為化していないデータ

p 値が意味を持つのは、条件を切り替えたセッションを、渡した集合から実際に
無作為に選んだときだけである。ベースラインが安定して見えたから介入を始めた
場合や、別の都合で決まった日に始めた場合は、`randomized=False` を渡す。
このとき `p_value` は `None` になり、`reference_proportion` は、観測された変化が
ほかのありうる開始点の中でどの位置にあるかを表す記述の値になる。これを p 値として
報告しない (Bulté & Onghena, 2009)。無作為に選んだかどうかはデータからは
わからないので、`randomized` に既定値は無い。

ベースラインの安定を待つことと無作為化は両立する。安定した後のセッションから
開始点を無作為に選ぶと前もって決めておき、そのセッションを `start_points` に
渡す (Heyvaert & Onghena, 2014)。
