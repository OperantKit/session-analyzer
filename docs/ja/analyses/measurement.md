# 測定

[← カタログ目次](index.md) · [English](../../en/analyses/measurement.md)

行動の記録のしかたで、出てくる数値がどう変わるか。同じ行動の流れを
インターバルごとの記録法で採点し、連続記録と比べる。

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
