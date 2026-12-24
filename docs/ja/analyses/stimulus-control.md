# 刺激性制御

[← カタログ目次](index.md) · [English](../../en/analyses/stimulus-control.md)

弁別刺激制御：般化勾配、S+ / S- 弁別、混合訓練後の peak shift、
信号検出理論による感度・バイアス分解、忘却関数。

---

### Gaussian 般化勾配 — `GaussianGradientParameters`

- **テーマ** — 弁別刺激の般化勾配はしばしば訓練刺激を中心とした対称な釣鐘型尾を持つ。Gaussian fit で幅 (`sigma`) とピーク応答を要約。
- **式** — `R(d) = R0 · exp(-d² / (2σ²))`
- **出力** — `GaussianGradientParameters(peak_response=48.3, sigma=120.0, r_squared=0.98, n=9)`
- **引用** — Guttman, N., & Kalish, H. I. (1956). *J. Exp. Psychol.*, 51(1), 79-88. <https://doi.org/10.1037/h0046219>

![対称な Gaussian 般化勾配](../../assets/figures/generalization_gradient.png)

### Exponential 般化勾配 — `ExponentialGradientParameters`

- **テーマ** — Shepard (1987) は「普遍的」般化法則は指数 `R(d) = R0 · exp(-d / λ)` だと主張。Gaussian fit に系統的な重い裾残差が残る場合に使う。
- **出力** — `ExponentialGradientParameters(peak_response=48.3, length_scale=175.0, r_squared=0.97, n=9)`
- **引用** — Shepard, R. N. (1987). Toward a universal law of generalization for psychological science. *Science*, 237(4820), 1317-1323. <https://doi.org/10.1126/science.3629243>

![指数型 般化勾配](../../assets/figures/exponential_gradient.png)

### Discrimination ratio — `DiscriminationRatio`

- **テーマ** — S+ / S- 弁別の最も簡素な要約は S+ 期に応答した割合 `DR = R(S+) / [R(S+) + R(S-)]`。等価な *suppression ratio*(Annau & Kamin, 1961) は `R(S-) / [R(S+) + R(S-)]`。`DR ≥ 0.75` を「弁別成立」の慣例しきい値とする。
- **出力** — `DiscriminationRatio(discrimination_ratio=0.85, suppression_ratio=0.15, s_plus_count=170, s_minus_count=30, is_discriminated=True)`
- **引用** — Annau, Z., & Kamin, L. J. (1961). The conditioned emotional response as a function of intensity of the US. *J. Comp. Physiol. Psychol.*, 54(4), 428-432. <https://doi.org/10.1037/h0042199>

![S+ vs S- 応答数と DR](../../assets/figures/discrimination_ratio.png)

### Peak shift — `PeakShiftResult`

- **テーマ** — 混合 S+ / S- 訓練後、般化勾配の経験的ピークは S- から **離れる方向に** 移動し、しばしば S+ をも越える (Hanson, 1959)。free-peak Gaussian をフィットし、(S+ − S-) 方向に投影した符号付きシフトを報告する。
- **式** — `R(x) = R0 · exp(-(x - μ)² / (2σ²))`、`μ` を自由パラメータ化。
- **出力** — `PeakShiftResult(empirical_peak_value=560.0, fitted_peak_value=559.7, fitted_sigma=12.4, fitted_peak_response=49.8, s_plus=550.0, s_minus=540.0, shift_magnitude=9.7, shift_direction="away_from_s_minus", r_squared=0.99, n=8)`
- **引用** — Hanson, H. M. (1959). Effects of discrimination training on stimulus generalization. *J. Exp. Psychol.*, 58(5), 321-334. <https://doi.org/10.1037/h0042606>

![Free-peak Gaussian fit が S- から離れた方向にシフト](../../assets/figures/peak_shift.png)

### 信号検出 — `SignalDetectionMetrics` / `ROCCurve`

- **テーマ** — yes/no 検出課題で感度と応答バイアスが交絡している場合、信号検出理論 (Green & Swets, 1966) が `d'` (感度) と `c` / `β` (バイアス) に分解する。非パラ `A'` / `B''` はバイアス耐性のある代替。`compute_roc` は複数の operating point から経験的 ROC と台形 AUC を構成する。Hautus (1995) の log-linear 補正を常に適用してceiling / floor を扱う。
- **式** — `d' = z(H) − z(F)`; `c = -0.5(z(H) + z(F))`; `β = exp(c · d')`。`A'` と Grier の `B'' = sign(H − F)[H(1 − H) − F(1 − F)] / [H(1 − H) + F(1 − F)]` は Stanislaw & Todorov (1999) の式 2・式 9 に従う。同論文の図 1 の例 (d' 2.00、c −0.50、ln β −1.00、A' .89、B'' −0.55) をテストで再現している
- **出力 (sdt)** — `SignalDetectionMetrics(hit_rate=0.84, false_alarm_rate=0.16, d_prime=2.0, criterion=0.0, beta=1.0, a_prime=0.92, b_double_prime=0.0, n_signal_trials=100, n_noise_trials=100)`
- **出力 (roc)** — `ROCCurve(fa_rates=[0.0, 0.01, 0.10, 0.30, 0.55, 0.90, 1.0], hit_rates=[0.0, 0.05, 0.30, 0.60, 0.85, 0.99, 1.0], auc=0.85)`
- **引用** — Green, D. M., & Swets, J. A. (1966). *Signal detection theory and psychophysics*. Wiley. / Hautus, M. J. (1995). Corrections for extreme proportions and their biasing effects on estimated values of d'. *Behav. Res. Methods Instrum. Comput.*, 27(1), 46-51. <https://doi.org/10.3758/BF03203619> / Grier, J. B. (1971). Nonparametric indexes for sensitivity and bias: Computing formulas. *Psychological Bulletin*, 75(6), 424-429. <https://doi.org/10.1037/h0031246> / Stanislaw, H., & Todorov, N. (1999). Calculation of signal detection theory measures. *Behav. Res. Methods Instrum. Comput.*, 31(1), 137-149. <https://doi.org/10.3758/BF03207704>

![基準を掃引した経験的 ROC 曲線 (chance line と AUC 注釈付き)](../../assets/figures/signal_detection_roc.png)

### 心理測定関数 — `PsychometricFit`

- **テーマ** — 刺激量の関数としての選択確率。fitter は logit (`P = γ + (1 − γ − λ) / (1 + exp(-(x − μ) / σ))`) または probit (cumulative-Gaussian) リンクをサポートし、必要に応じて lapse rate `λ` を同時推定。2AFC では `gamma = 0.5` を指定して chance を下漸近に固定。
- **式** — `P(yes | x) = γ + (1 − γ − λ) · F((x − μ) / σ)`、`F = logistic` または `Φ`
- **出力** — `PsychometricFit(link="logit", mu=0.0, sigma=1.5, gamma=0.0, lapse=0.0, log_likelihood=-235.6, n=11)`
- **引用** — Wichmann, F. A., & Hill, N. J. (2001). The psychometric function: I. Fitting, sampling, and goodness of fit. *Perception & Psychophysics*, 63(8), 1293-1313. <https://doi.org/10.3758/BF03194544>

![ロジスティック心理測定 fit と閾値マーカ](../../assets/figures/psychometric.png)

### `analyze_forgetting` — `ForgettingFunction`

- **テーマ** — 遅延見本合わせでは、見本の消灯から比較刺激の提示までの保持間隔が長いほど正答が減る。忘却関数はこれを、保持間隔 0 での弁別性 (`log_d0`) と忘却の速さ (`b`) に分ける。入力は 1 試行に 1 つで、予定した保持間隔、選択が正答だったか、(任意で) どちらの見本を出したか。
- **式** — 見本ごとの正答数と誤答数から `log d = 0.5 · log10[(c1 / e1) · (c2 / e2)]` (White, 1985, 式 1)。`log d = log d0 · exp(−b · t)` を最小二乗で当てはめる (式 3)
- **見本を渡さないとき** — 全試行の `log10(c / e)` を使う。log d と等しいのは反応の偏りが無いときだけ (White, 2001)。
- **度数が 0 のとき** — ある保持間隔で、見本の一方に誤答 (または正答) が 1 つも無いと log d は存在せず、`ValueError` になる。その保持間隔を除くか、`correction=0.5` で全度数に 0.5 を足す (Harper & White, 1997 と White, 2001 の方法)。補正すると母数の値が変わる。
- **決まらない入力** — 保持間隔が 1 種類だけ、全試行が正答または全試行が誤答、log d が 1 つの保持間隔のほかで 0 のときは `ValueError`。保持間隔 2 種類は受け付けるが、`r_squared` は必ず 1 になる。
- **出力** — `ForgettingFunction(points=(RetentionIntervalPoint(retention_interval=0.5, n_trials=320, n_correct=306, proportion_correct=0.956, log_d=1.344), ...), fit=ForgettingFit(log_d0=1.510, b=0.233, r_squared=0.952, rss=0.051, n=5))` (White, 1985 の条件 A の個体 T1)
- **log d から** — `fit_forgetting_function(retention_intervals, log_d)` は、群平均など計算済みの値に当てはめる。
- **引用** — White, K. G. (1985). Characteristics of forgetting functions in delayed matching to sample. *J. Exp. Anal. Behav.*, 44(1), 15-34. <https://doi.org/10.1901/jeab.1985.44-15> / White, K. G. (2001). Forgetting functions. *Anim. Learn. Behav.*, 29(3), 193-207. <https://doi.org/10.3758/BF03192887> / Harper, D. N., & White, K. G. (1997). Retroactive interference and rate of forgetting in delayed matching-to-sample performance. *Anim. Learn. Behav.*, 25(2), 158-164. <https://doi.org/10.3758/BF03199053>
