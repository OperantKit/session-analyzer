# 測定

[← カタログ目次](index.md) · [English](../../en/analyses/measurement.md)

行動の記録のしかたで、出てくる数値がどう変わるか。同じ行動の流れを
インターバルごとの記録法で採点し、連続記録と比べる。同じセッションを見た 2 人の観察者がどれだけ一致するかも扱う。

---

### 不連続記録法 — `IntervalRecord`

- **テーマ** — すべての生起の時間を測れない観察者は、観察時間を等しいインターバルに分け、1 つずつ採点する。`record_intervals` は各行動の開始時刻と終了時刻を受け取り、3 つの記録法の採点と、連続記録に対するそれぞれの誤差を返す。
- **規則** — `a` から `b` までのインターバルと、`s` から `e` までの行動について：

| 記録法 | 生起とする場合 | 条件 | 誤差の向き |
|---|---|---|---|
| 部分インターバル記録 (`partial`) | インターバルのどこかで行動が生起している | `s < b` かつ `e > a` | 真の割合を下回らない |
| 全インターバル記録 (`whole`) | インターバルを通して行動が生起している | `s <= a` かつ `e >= b` | 真の割合を上回らない |
| 瞬間タイムサンプリング (`momentary`) | インターバルが終わる瞬間に行動が生起している | `s < b <= e` | どちらにもなる |

- **式** — `true_proportion = Σ (e − s) / observation_time`; `error = 生起としたインターバルの数 / 全インターバルの数 − true_proportion` (正 = 過大); `relative_error = error / true_proportion` (真の割合が 0 なら `None`); `count_error = 生起としたインターバルの数 − event_count`
- **入力** — 時刻は観察の開始からの秒。接している行動は、全インターバル記録ではひと続きとみなし、`event_count` では別々に数える。瞬間の反応 (`s == e`) は `partial` だけで生起になる。観察の終わりを越える行動はそこで切る。行動どうしの重なりと、インターバルの整数倍でない観察時間は `ValueError` になる。
- **出力** — `record_intervals([(2, 5), (14, 31), (44, 47)], observation_time=60, interval_length=10)` は `IntervalRecord(partial=(True, True, True, True, True, False), whole=(False, False, True, False, False, False), momentary=(False, True, True, False, False, False), interval_length=10.0, observation_time=60.0, event_count=3, true_proportion=0.383)` を返す。誤差は 0.45 (`partial`)、−0.217 (`whole`)、−0.05 (`momentary`)
- **引用** — Wirth, O., Slaven, J., & Taylor, M. A. (2014). Interval sampling methods and measurement error: A computer simulation. *J. Appl. Behav. Anal.*, 47(1), 83-100. <https://doi.org/10.1002/jaba.93> / Brereton, J. E., Tuke, J., & Fernandez, E. J. (2022). A simulated comparison of behavioural observation sampling methods. *Scientific Reports*, 12(1), Article 3096. <https://doi.org/10.1038/s41598-022-07169-5>

### 観察者間一致 — `float`

- **テーマ** — 2 人の観察者が同じセッションを別々に記録したとき、2 つの記録がどれだけ一致するかを表す。どの関数も、各観察者からインターバルごとに 1 つの値を受け取り、1 つの数を返す。
- **式** — インターバルを、*both*（2 人とも生起）、*neither*（2 人とも非生起）、*disagree*（食い違い）に分ける：

| 関数 | インターバルごとの入力 | 式 | `ValueError` になる場合 |
|---|---|---|---|
| `total_count_agreement` | 数 | `小さい総数 / 大きい総数` | 総数が 2 人とも 0 |
| `exact_count_agreement` | 数 | `数が同じインターバル / 全インターバル` | — |
| `interval_agreement` | 生起の有無 | `(both + neither) / 全インターバル` | — |
| `occurrence_agreement` | 生起の有無 | `both / (both + disagree)` | 2 人とも生起を 1 つも記録していない |
| `nonoccurrence_agreement` | 生起の有無 | `neither / (neither + disagree)` | 2 人とも非生起を 1 つも記録していない |
| `cohens_kappa` | 生起の有無 | `(p_o − p_c) / (1 − p_c)` | 2 人とも全インターバルを生起とした、または 2 人とも全インターバルを非生起とした |

- **κ** — `p_o` は `interval_agreement`。各観察者が生起としたインターバルの割合を `p_a`・`p_b` とすると、`p_c = p_a p_b + (1 − p_a)(1 − p_b)` は 2 つの記録が無関係なときに見込まれる一致。
- **読み方** — 総数が等しくても、2 人が同じ反応を記録したとは限らない。2 人とも生起としたインターバルが少ないと、同じインターバルを 1 つも選んでいなくても、大半が 2 人とも空なので `interval_agreement` は高くなる。`occurrence_agreement` はそのインターバルを除く。`nonoccurrence_agreement` は、大半のインターバルで生起する行動について同じことをする。
- **入力** — 数は 0 以上の整数。生起の有無は `True` / `False` か 1 / 0 で、`IntervalRecord.partial` などをそのまま渡せる。2 つの記録は並び順で照合する。長さの違う記録、空の記録、欠測などそれ以外の値、インターバルごとの値が順に並んでいない入れ物 (辞書、集合、2 次元の配列) は、どの関数でも `ValueError` になる。定義できない指標を 0 や 1 として返すことはない。
- **出力** — 割合は 0〜1、κ は −1〜1。`a = [1, 1, 0, 0, 0, 0, 1, 0]` と `b = [1, 0, 0, 0, 0, 0, 1, 0]` では、`interval_agreement(a, b)` は 0.875、`occurrence_agreement(a, b)` は 0.667、`nonoccurrence_agreement(a, b)` は 0.833、`cohens_kappa(a, b)` は 0.714 を返す。数の列 `[3, 0, 2]` と `[3, 1, 0]` では、`total_count_agreement` は 0.8、`exact_count_agreement` は 0.333 を返す。
- **引用** — Hartmann, D. P. (1977). Considerations in the choice of interobserver reliability estimates. *J. Appl. Behav. Anal.*, 10(1), 103-116. <https://doi.org/10.1901/jaba.1977.10-103> / Reed, D. D., & Azulay, R. L. (2011). A Microsoft Excel 2010 based tool for calculating interobserver agreement. *Behav. Anal. Pract.*, 4(2), 45-52. <https://doi.org/10.1007/BF03391783> / Hawkins, R. P., & Dotson, V. A. (1973). *Reliability scores that delude* (ERIC ED094277). <https://files.eric.ed.gov/fulltext/ED094277.pdf> / Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educ. Psychol. Meas.*, 20(1), 37-46.
