# Temporal

[← Catalog index](index.md) · [日本語版](../../ja/analyses/temporal.md)

Time-of-response analyses: how responding tracks the temporal
structure of the schedule and how it evolves across the session.

---

### `analyze_peak_rate_function` — `PeakRateFunctionMetrics`

- **Theme** — On peak trials (no reinforcer), response rate rises, peaks near the expected time, and falls. Roberts (1981) defines the peak time of a rate function pooled over trials as its median over an interval centered on the peak time, and the peak rate as the rate at that time, interpolated between the centers of the two nearest bins.
- **Equation** — first median `x` over the recording range `[0, T]`; then over `[0, 2x]` if `x < T/2`, else over `[2x - T, T]`; repeat until two medians differ by at most 0.05 s. The usual range in the article is `T = 80` s; other values of `T` are a generalization. Meant for rates pooled over trials: with few responses the median can fall in an empty bin.
- **Output** — `PeakRateFunctionMetrics(peak_time=19.53125, peak_rate=0.401, interval_start=0.0, interval_end=39.125, n_medians=4, bin_width=5.0)` for counts `[14, 14, 14, 20, 30, 10, 10, 10]` followed by eight empty 5-s bins, 60 s spent in each bin
- **Reference** — Roberts, S. (1981). Isolation of an internal clock. *J. Exp. Psychol.: ABP*, 7(3), 242-268. <https://doi.org/10.1037/0097-7403.7.3.242>

### `analyze_peak_trial_lhl` — `PeakTrialLHLMetrics`

- **Theme** — Splits one trial into a low, a high and a low segment and returns the start and stop of the high one. This gives trial-level transition times rather than pooled bins.
- **Equation** — maximizes `t1 (r - r1) + t2 (r2 - r) + t3 (r - r3)`, where `r` is the overall rate and `t1..t3`, `r1..r3` are the durations and rates of the segments. Start and stop are chosen among the response times, a rule of this implementation and not of the article.
- **Output** — `PeakTrialLHLMetrics(start_time=4.0, stop_time=6.0, high_rate=2.0, first_low_rate=0.5, second_low_rate=0.25, middle_time=5.0, spread=2.0, n_responses=7, area=5.2)` for responses at 1, 4, 4.5, 5, 5.5, 6 and 9 s of a 10-s trial
- **Reference** — Balcı, F., & Freestone, D. (2020). The peak interval procedure in rodents: A tool for studying the neurobiological basis of interval timing and its alterations in models of human disease. *Bio-protocol*, 10(17), e3735. <https://doi.org/10.21769/BioProtoc.3735> They attribute the method to Church, R. M., Meck, W. H., & Gibbon, J. (1994). Application of scalar timing theory to individual trials. *J. Exp. Psychol.: ABP*, 20(2), 135-155. <https://doi.org/10.1037/0097-7403.20.2.135> The text of the 1994 article has not been checked.

### `peak_procedure_binned` — `PeakTrialBinnedMetrics`

- **Theme** — The bin with the highest rate in one trial, and the outermost bins at half of that rate as start and stop. This is not the peak time of Roberts (1981), which `analyze_peak_rate_function` computes.
- **Output** — `PeakTrialBinnedMetrics(peak_time=4.5, peak_rate=2.0, start_time=1.0, stop_time=10.0, spread=9.0, middle_time=5.5, n_responses=7, bin_width=1.0)` for the same trial

![Peak-trial rate curve with peak and spread markers](../../assets/figures/peak_procedure.png)

### `peak_procedure_mle` — `PeakTrialMLEMetrics` (three-state MLE, **heavy tier**)

- **Theme** — Models the trial as three Poisson states — low, high, low — with one low and one high rate, and fits the two switch times `(s1, s2)` by maximum likelihood. Balcı & Freestone (2020) describe likelihood methods as a separate approach from the summed areas above; the two can give different times for the same trial. The likelihood is this package's own formulation.
- **Output** — `PeakTrialMLEMetrics(start_time=4.0, stop_time=6.0, high_rate=2.5, low_rate=0.25, middle_time=5.0, spread=2.0, n_responses=7, log_likelihood=-5.19)` for the same trial
- **Reference** — Balcı, F., & Freestone, D. (2020). The peak interval procedure in rodents: A tool for studying the neurobiological basis of interval timing and its alterations in models of human disease. *Bio-protocol*, 10(17), e3735. <https://doi.org/10.21769/BioProtoc.3735>

### Within-session dynamics — `WithinSessionDynamics`

- **Theme** — Response rate within a session typically follows an inverted-U (McSweeney, Roll, & Cannon, 1994): a brief warm-up rise, a peak, and a satiation-driven decline. The bin trajectory and the rise/fall slopes characterize this trajectory and let the user separate motivational depletion from rate-control proper.
- **Output** — `WithinSessionDynamics(rates=[0.5, 1.4, 2.1, 2.4, 2.0, 1.5, 1.0, 0.7], peak_bin=3, peak_rate=2.4, rise_slope=0.62, fall_slope=-0.34, bilinear_r_squared=0.96, n_bins=8, n_responses=240)`
- **Reference** — McSweeney, F. K., Roll, J. M., & Cannon, C. B. (1994). The generality of within-session patterns of responding. *Animal Learning & Behavior*, 22(3), 252-266. <https://doi.org/10.3758/BF03209833>

![Inverted-U bin trajectory with peak marker](../../assets/figures/within_session.png)

### Scalar timing — `ScalarTimingResult` / `ScalarPropertyTest`

- **Theme** — Scalar Expectancy Theory (Gibbon, 1977) predicts that response distributions on temporal-discrimination tasks satisfy the *scalar property*: standard deviation grows linearly with the mean, so the coefficient of variation (CV) is constant across criterion durations.
- **Equation** — `CV = σ / μ`; scalar property holds iff `std(CVs) / mean(CVs) <= tolerance`
- **Output** — `ScalarTimingResult(mean=30.0, std=7.5, coefficient_of_variation=0.25, n=500)` and `ScalarPropertyTest(criteria=(15.0, 30.0, 60.0), cvs=(0.25, 0.25, 0.25), mean_cv=0.25, cv_of_cvs=0.005, is_scalar=True, tolerance=0.20)`
- **Reference** — Gibbon, J. (1977). Scalar expectancy theory and Weber's law in animal timing. *Psychological Review*, 84(3), 279-325. <https://doi.org/10.1037/0033-295X.84.3.279>

![Distributions overlap when scaled by criterion](../../assets/figures/scalar_timing.png)

### Drift-diffusion (EZ-DDM) — `EZDiffusionParameters`

- **Theme** — Closed-form recovery of the three core diffusion-model parameters from accuracy and RT moments (Wagenmakers et al., 2007). Useful when full likelihood-based DDM is overkill — EZ delivers `(v, a, Ter)` from a single triple `(Pc, MRT, VRT)`.
- **Output** — `EZDiffusionParameters(v=0.20, a=0.12, ter=0.30, s=0.1)`
- **Reference** — Wagenmakers, E.-J., van der Maas, H. L. J., & Grasman, R. P. P. P. (2007). An EZ-diffusion model for response time and accuracy. *Psychonomic Bulletin & Review*, 14(1), 3-22. <https://doi.org/10.3758/BF03194023>

![Pc and mean RT versus drift, with one EZ-recovered point annotated](../../assets/figures/ez_diffusion.png)

### TD(0) learning — `TDLearningTrace`

- **Theme** — Tabular temporal-difference value learning (Sutton, 1988). For a fixed state-reward trajectory, `simulate_td_zero` runs one pass of `δ_t = r + γ V(s_{t+1}) − V(s_t)`; `V(s_t) ← V(s_t) + α δ_t`. Useful as the substrate for prediction-error accounts of dopamine (Schultz, Dayan, & Montague, 1997).
- **Output** — `TDLearningTrace(values=(1.0, 1.0, 0.0), errors=(0.0, 1.0), alpha=1.0, gamma=1.0, n_steps=2)`
- **Reference** — Sutton, R. S. (1988). Learning to predict by the methods of temporal differences. *Machine Learning*, 3(1), 9-44. <https://doi.org/10.1007/BF00115009>

![V(s_0) and V(s_1) backing up across episodes](../../assets/figures/td_learning.png)
