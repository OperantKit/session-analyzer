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

### 交替デザインの無作為化検定 — `RandomizationTest`

- **テーマ** — 交替デザイン (交替処遇) では、セッションごとの条件を無作為に決める。`alternating_randomization_test` は、値の順序を変えずに、選ばれえたすべての条件の並びについて統計量を計算する。
- **並びの集合** — `scheme` で指定する。既定値は無い。A と B のセッション数は、観測された数に固定する。

| `scheme` | 集合 | 大きさ | A 3 回・B 3 回 |
|---|---|---|---|
| `"complete"` | セッションのすべての並べ方 | `C(N_A + N_B, N_A)` | 20 |
| `"blocks"` | セッション 1-2、3-4、… が、両方の条件を 1 回ずつ含む対になる。対の中の順序を無作為に決める | `2^(N / 2)` | 8 |
| `"restricted"` | `"complete"` のうち、同じ条件の連続が `max_consecutive` 回以下の並び | 関数が数える | `max_consecutive=2` で 14 |

- **統計量** — B の全セッションの平均から A の全セッションの平均を引いた値。符号と `two_sided` は上と同じ。
- **ラベル** — `a` と `b` は必須。どちらの条件が先に来るかは無作為に決まった結果なので、最初のセッションからはどちらが A かわからない。
- **例** — 作り物のデータ：

```python
from session_analyzer.analytics import SingleCaseSeries, alternating_randomization_test

case = SingleCaseSeries(
    values=(4, 7, 8, 5, 3, 8, 9, 6, 7, 5),
    phases=("A", "B", "B", "A", "A", "B", "B", "A", "B", "A"),
)
result = alternating_randomization_test(
    case, randomized=True, scheme="restricted", max_consecutive=2, a="A", b="B"
)
print(round(result.observed, 2), result.n_assignments, round(result.p_value, 4))
# 3.2 84 0.0119
```

- **出力** — `RandomizationTest(observed=3.2, reference_proportion=0.0119, p_value=0.0119, n_assignments=84, n_evaluated=84, exhaustive=True, seed=None, scheme='restricted', statistic='pooled_means', two_sided=False, randomized=True)`
- **引用**
  - Heyvaert, M., & Onghena, P. (2014). Randomization tests for single-case experiments: State of the art, state of the science, and state of the application. *Journal of Contextual Behavioral Science*, 3(1), 51-64. <https://doi.org/10.1016/j.jcbs.2013.10.002>

### 多層ベースラインデザインの無作為化検定 — `RandomizationTest`

- **テーマ** — 複数の AB の系列 (参加者・行動・場面) に、時期をずらして介入を始める。`multiple_baseline_randomization_test` は、観測された開始点を、選ばれえたほかのすべての開始点と比べる。
- **割り当ての集合** — 何を無作為に決めたかを `scheme` で指定する。既定値は無い。`m` は系列の数、`k_1, ..., k_m` は `start_points` の各リストの長さ。

| `scheme` | 無作為に決めた物 | `start_points` | 大きさ |
|---|---|---|---|
| `"wampold_worsham"` | 固定した開始点のどれを、どの系列に当てるか | 受け付けない | `m!` |
| `"marascuilo_busk"` | 系列ごとの開始点。それぞれのリストから独立に選ぶ | 系列ごとに 1 つのリスト | `k_1 × ... × k_m` |
| `"koehler_levin"` | 各段の開始点をその段のリストから選び、どの系列をどの段に当てるかも決める | 各系列が割り当てられた段のリスト | `m! × k_1 × ... × k_m` |

- **統計量** — 系列ごとの (B の平均 − A の平均) を、系列について平均した値。向きは系列ごとの `improvement` に従う。`two_sided=True` は、その平均の絶対値を使うので、逆向きの変化は打ち消し合う (SCRT の統計量 `|A-B|` は、絶対値のほうを平均する)。
- **同じ長さ** — `"wampold_worsham"` と `"koehler_levin"` は開始点を別の系列に移すので、すべての系列のセッション数が同じでなければならない。
- **同じセッションを含むリスト** — `"koehler_levin"` では、何通りかの選び方で同じ割り当てになるとき、その回数だけ数える。Bulté and Onghena (2009) の例と同じ数え方である。開始の時期を必ずずらしたいなら、共通のセッションが無いリストを使う。
- **例** — 作り物のデータ。参加者 3 人：

```python
from session_analyzer.analytics import SingleCaseSeries, multiple_baseline_randomization_test

data = {
    5: (2, 3, 2, 3, 6, 7, 6, 8, 7, 8, 7, 8),
    7: (3, 2, 3, 3, 2, 3, 7, 6, 8, 7, 8, 8),
    9: (1, 2, 2, 1, 2, 3, 2, 2, 5, 6, 7, 6),
}
cases = [
    SingleCaseSeries(values, ("A",) * (start - 1) + ("B",) * (len(values) - start + 1))
    for start, values in data.items()
]
result = multiple_baseline_randomization_test(
    cases, randomized=True, scheme="koehler_levin", start_points=((4, 5), (6, 7), (8, 9))
)
print(round(result.observed, 2), result.n_assignments, round(result.p_value, 4))
# 4.47 48 0.0208
```

- **出力** — `RandomizationTest(observed=4.47, reference_proportion=0.0208, p_value=0.0208, n_assignments=48, n_evaluated=48, exhaustive=True, seed=None, scheme='koehler_levin', statistic='mean_of_series_differences', two_sided=False, randomized=True)`
- **照合** — 割り当ての数と統計量は、公表された例と一致する。公表された p 値を正確に再現できた例は無い。Bulté and Onghena (2009) の p 値は無作為に選んだ 1,000 通りから出した値で、Yamada (1999) の p 値は、そこに載っているデータからは出てこない。同じデータで R のプログラム SCRT と scan が出す p 値とは一致する。
- **引用**
  - Bulté, I., & Onghena, P. (2009). Randomization tests for multiple-baseline designs: An extension of the SCRT-R package. *Behavior Research Methods*, 41(2), 477-485. <https://doi.org/10.3758/BRM.41.2.477>
  - Yamada, T. (1999). Introduction of randomization tests as methods for analyzing single-case data. *Japanese Journal of Behavior Analysis*, 13(1), 44-58. <https://doi.org/10.24456/jjba.13.1_44> (in Japanese)

### 無作為化していないデータ

p 値が意味を持つのは、割り当て (条件を切り替えたセッション、条件の並び、
または開始点) を、渡した集合から実際に
無作為に選んだときだけである。ベースラインが安定して見えたから介入を始めた
場合や、別の都合で決まった日に始めた場合は、`randomized=False` を渡す。
このとき `p_value` は `None` になり、`reference_proportion` は、観測された変化が
ほかのありうる割り当ての中でどの位置にあるかを表す記述の値になる。これを p 値として
報告しない (Bulté & Onghena, 2009)。無作為に選んだかどうかはデータからは
わからないので、`randomized` に既定値は無い。

`phase_randomization_test` では、ベースラインの安定を待つことと無作為化は両立する。安定した後のセッションから
開始点を無作為に選ぶと前もって決めておき、そのセッションを `start_points` に
渡す (Heyvaert & Onghena, 2014)。
