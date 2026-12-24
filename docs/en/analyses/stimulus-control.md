# Stimulus control

[← Catalog index](index.md) · [日本語版](../../ja/analyses/stimulus-control.md)

Discriminative-stimulus control: generalization gradients, S+ vs S-
discrimination, peak-shift after intermixed training,
signal-detection sensitivity / bias, and forgetting functions.

---

### Gaussian gradient — `GaussianGradientParameters`

- **Theme** — Discriminative-stimulus generalization gradients often have symmetric, bell-shaped tails around the training stimulus. A Gaussian fit summarizes width (`sigma`) and peak response.
- **Equation** — `R(d) = R0 · exp(-d² / (2σ²))`
- **Output** — `GaussianGradientParameters(peak_response=48.3, sigma=120.0, r_squared=0.98, n=9)`
- **Reference** — Guttman, N., & Kalish, H. I. (1956). *J. Exp. Psychol.*, 51(1), 79-88. <https://doi.org/10.1037/h0046219>

![Symmetric Gaussian generalization gradient](../../assets/figures/generalization_gradient.png)

### Exponential gradient — `ExponentialGradientParameters`

- **Theme** — Shepard (1987) argued the "universal" generalization law is exponential: `R(d) = R0 · exp(-d / λ)`. Use when fits to Gaussian leave systematic heavy-tail residuals.
- **Output** — `ExponentialGradientParameters(peak_response=48.3, length_scale=175.0, r_squared=0.97, n=9)`
- **Reference** — Shepard, R. N. (1987). Toward a universal law of generalization for psychological science. *Science*, 237(4820), 1317-1323. <https://doi.org/10.1126/science.3629243>

![Exponential generalization gradient](../../assets/figures/exponential_gradient.png)

### Discrimination ratio — `DiscriminationRatio`

- **Theme** — In an S+/S- discrimination, the simplest summary is the proportion of responding emitted during S+: `DR = R(S+) / [R(S+) + R(S-)]`. Equivalently, the *suppression ratio* (Annau & Kamin, 1961) is `R(S-) / [R(S+) + R(S-)]`. `DR ≥ 0.75` is the conventional heuristic for "discriminated."
- **Output** — `DiscriminationRatio(discrimination_ratio=0.85, suppression_ratio=0.15, s_plus_count=170, s_minus_count=30, is_discriminated=True)`
- **Reference** — Annau, Z., & Kamin, L. J. (1961). The conditioned emotional response as a function of intensity of the US. *J. Comp. Physiol. Psychol.*, 54(4), 428-432. <https://doi.org/10.1037/h0042199>

![S+ vs S- response counts with discrimination ratio](../../assets/figures/discrimination_ratio.png)

### Peak shift — `PeakShiftResult`

- **Theme** — After intermixed S+ / S- training, the empirical peak of the generalization gradient typically shifts *away from* S-, often beyond S+ itself (Hanson, 1959). The function fits a free-peak Gaussian and reports the signed shift relative to S+ along the (S+ − S-) direction.
- **Equation** — `R(x) = R0 · exp(-(x - μ)² / (2σ²))` with free `μ`
- **Output** — `PeakShiftResult(empirical_peak_value=560.0, fitted_peak_value=559.7, fitted_sigma=12.4, fitted_peak_response=49.8, s_plus=550.0, s_minus=540.0, shift_magnitude=9.7, shift_direction="away_from_s_minus", r_squared=0.99, n=8)`
- **Reference** — Hanson, H. M. (1959). Effects of discrimination training on stimulus generalization. *J. Exp. Psychol.*, 58(5), 321-334. <https://doi.org/10.1037/h0042606>

![Free-peak Gaussian fit shifted away from S- relative to S+](../../assets/figures/peak_shift.png)

### Signal detection — `SignalDetectionMetrics` / `ROCCurve`

- **Theme** — When a yes/no detection task confounds sensitivity with response bias, signal detection theory (Green & Swets, 1966) decomposes performance into `d'` (sensitivity) and `c` / `β` (bias). Non-parametric `A'` and `B''` give bias-resistant alternatives. `compute_roc` constructs the empirical ROC curve and trapezoidal AUC from a series of operating points. The Hautus (1995) log-linear correction is always applied to handle ceiling/floor cells.
- **Equation** — `d' = z(H) − z(F)`; `c = -0.5(z(H) + z(F))`; `β = exp(c · d')`; `A'` and Grier's `B'' = sign(H − F)[H(1 − H) − F(1 − F)] / [H(1 − H) + F(1 − F)]` follow Stanislaw & Todorov (1999, Eqs. 2 and 9), whose Figure 1 example (d' 2.00, c −0.50, ln β −1.00, A' .89, B'' −0.55) the tests reproduce
- **Output (sdt)** — `SignalDetectionMetrics(hit_rate=0.84, false_alarm_rate=0.16, d_prime=2.0, criterion=0.0, beta=1.0, a_prime=0.92, b_double_prime=0.0, n_signal_trials=100, n_noise_trials=100)`
- **Output (roc)** — `ROCCurve(fa_rates=[0.0, 0.01, 0.10, 0.30, 0.55, 0.90, 1.0], hit_rates=[0.0, 0.05, 0.30, 0.60, 0.85, 0.99, 1.0], auc=0.85)`
- **References** — Green, D. M., & Swets, J. A. (1966). *Signal detection theory and psychophysics*. Wiley. — Hautus, M. J. (1995). Corrections for extreme proportions and their biasing effects on estimated values of d'. *Behav. Res. Methods Instrum. Comput.*, 27(1), 46-51. <https://doi.org/10.3758/BF03203619> — Grier, J. B. (1971). Nonparametric indexes for sensitivity and bias: Computing formulas. *Psychological Bulletin*, 75(6), 424-429. <https://doi.org/10.1037/h0031246> — Stanislaw, H., & Todorov, N. (1999). Calculation of signal detection theory measures. *Behav. Res. Methods Instrum. Comput.*, 31(1), 137-149. <https://doi.org/10.3758/BF03207704>

![Empirical ROC curve sweeping criterion with chance line and AUC annotation](../../assets/figures/signal_detection_roc.png)

### Psychometric function — `PsychometricFit`

- **Theme** — Choice probability as a function of stimulus magnitude. The fitter supports either logit (`P = γ + (1 − γ − λ) / (1 + exp(-(x − μ) / σ))`) or probit (cumulative-Gaussian) link, with optional joint estimation of the lapse rate `λ`. For 2AFC designs set `gamma = 0.5` to fix the lower asymptote at chance.
- **Equation** — `P(yes | x) = γ + (1 − γ − λ) · F((x − μ) / σ)` with `F = logistic` or `Φ`
- **Output** — `PsychometricFit(link="logit", mu=0.0, sigma=1.5, gamma=0.0, lapse=0.0, log_likelihood=-235.6, n=11)`
- **Reference** — Wichmann, F. A., & Hill, N. J. (2001). The psychometric function: I. Fitting, sampling, and goodness of fit. *Perception & Psychophysics*, 63(8), 1293-1313. <https://doi.org/10.3758/BF03194544>

![Logistic psychometric fit with threshold marker](../../assets/figures/psychometric.png)

### `analyze_forgetting` — `ForgettingFunction`

- **Theme** — In delayed matching to sample, accuracy falls as the retention interval between sample offset and comparison onset grows. The forgetting function separates two things: discriminability at a retention interval of zero (`log_d0`) and the rate of forgetting (`b`). Input is one entry per trial: the scheduled retention interval, whether the choice was correct, and (optional) which sample was shown.
- **Equation** — `log d = 0.5 · log10[(c1 / e1) · (c2 / e2)]` from the correct and error choices after each sample (White, 1985, Eq. 1); `log d = log d0 · exp(−b · t)` fitted by least squares (Eq. 3)
- **Without samples** — `log10(c / e)` over all trials is used. It equals log d only if there is no response bias (White, 2001).
- **Zero counts** — log d does not exist when a sample has no errors (or no correct choices) at a retention interval, and the function raises `ValueError`. Leave that retention interval out, or pass `correction=0.5` to add 0.5 to every count, as Harper & White (1997) and White (2001) did. The correction changes the parameters.
- **Not determined** — A single retention interval, every trial correct or every trial wrong, and log d of zero beyond one retention interval raise `ValueError`. Two retention intervals are accepted; `r_squared` is then 1 by construction.
- **Output** — `ForgettingFunction(points=(RetentionIntervalPoint(retention_interval=0.5, n_trials=320, n_correct=306, proportion_correct=0.956, log_d=1.344), ...), fit=ForgettingFit(log_d0=1.510, b=0.233, r_squared=0.952, rss=0.051, n=5))` for bird T1 in condition A of White (1985)
- **From log d** — `fit_forgetting_function(retention_intervals, log_d)` fits values that are already computed, such as group means.
- **References** — White, K. G. (1985). Characteristics of forgetting functions in delayed matching to sample. *J. Exp. Anal. Behav.*, 44(1), 15-34. <https://doi.org/10.1901/jeab.1985.44-15> — White, K. G. (2001). Forgetting functions. *Anim. Learn. Behav.*, 29(3), 193-207. <https://doi.org/10.3758/BF03192887> — Harper, D. N., & White, K. G. (1997). Retroactive interference and rate of forgetting in delayed matching-to-sample performance. *Anim. Learn. Behav.*, 25(2), 158-164. <https://doi.org/10.3758/BF03199053>
