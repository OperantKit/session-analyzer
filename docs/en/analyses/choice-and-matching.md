# Choice & matching

[← Catalog index](index.md) · [日本語版](../../ja/analyses/choice-and-matching.md)

How responding (or time) is allocated across two or more
simultaneously-available alternatives.

---

### `matching_law` — `MatchingParameters` (Generalized Matching Law)

- **Theme** — On concurrent schedules, subjects allocate responding in proportion to reinforcement. The Generalized Matching Law relaxes strict matching with a sensitivity `a` and bias `log b`. Undermatching (`a < 1`) is the most common empirical finding.
- **Equation** — `log(B1/B2) = a · log(R1/R2) + log b` (Baum, 1974). Natural logs; the papers usually report `log10 b` (= `bias / ln 10`)
- **Output** — `MatchingParameters(sensitivity=0.84, bias=0.02, r_squared=0.97, n=6)`
- **Reference** — Baum, W. M. (1974). On two types of deviation from the matching law. *JEAB*, 22(1), 231-242. <https://doi.org/10.1901/jeab.1974.22-231>

![Generalized matching law log-log fit](../../assets/figures/matching_law.png)

### Single-alternative matching — `SingleAlternativeMatchingParameters`

- **Theme** — Herrnstein (1970) showed that even on a single VI, response rate `B` is a hyperbolic function of reinforcement rate `R`, with `k` the asymptotic rate and `R_e` the extraneous reinforcement rate. Pharmacological studies often report `k` as the efficacy measure.
- **Equation** — `B = k · R / (R + R_e)`
- **Output** — `SingleAlternativeMatchingParameters(k=82.3, r_e=24.1, r_squared=0.93, n=8)`
- **Reference** — Herrnstein, R. J. (1970). On the law of effect. *JEAB*, 13(2), 243-266. <https://doi.org/10.1901/jeab.1970.13-243>

![Herrnstein hyperbola fit](../../assets/figures/single_alternative_matching.png)

### Time-allocation matching — `TimeMatchingParameters`

- **Theme** — The matching law applies to the *time* spent on each alternative as well as to response counts. Time allocation is sometimes a more sensitive measure of preference than response allocation, especially when response topographies differ across alternatives or responses are not discrete.
- **Equation** — `log(T1 / T2) = a · log(R1 / R2) + log b` (Baum & Rachlin, 1969). Natural logs, as in `matching_law` (`log10 b` = `bias / ln 10`)
- **Output** — `TimeMatchingParameters(sensitivity=0.79, bias=0.05, r_squared=0.95, n=6)`
- **Reference** — Baum, W. M., & Rachlin, H. C. (1969). Choice as time allocation. *JEAB*, 12(6), 861-874. <https://doi.org/10.1901/jeab.1969.12-861>

![Time-allocation matching log-log fit](../../assets/figures/time_matching.png)

### `choice_allocation` — `ChoiceAllocation` / `ExclusiveChoiceResult`

- **Theme** — Raw per-operandum response proportions. Useful as the baseline view before fitting a matching-law equation; also surfaces "exclusive choice" when allocation collapses onto one alternative (a common failure mode of undertraining or saturated preference).
- **Output** — `ChoiceAllocation(proportions=(0.62, 0.38), counts=(248, 152), total=400)` and `ExclusiveChoiceResult(is_exclusive=False, dominant_operandum=None, dominant_proportion=None, threshold=0.95)`
- **Reference** — Catania, A. C. (1966). Concurrent operants. In W. K. Honig (Ed.), *Operant behavior: Areas of research and application* (pp. 213-270). Appleton-Century-Crofts.

![Two-operandum allocation bar chart](../../assets/figures/choice_allocation.png)

### Concurrent-chains prediction — `ConcurrentChainsPrediction`

- **Theme** — On concurrent-chains schedules, terminal-link value is discounted hyperbolically and summed with initial-link effects. Mazur (2001) gives a single `k` that converts terminal-link delays and reinforcer magnitudes into preference predictions.
- **Equation** — `V = A / (1 + k · D)`; predicted `P(left) = V_L / (V_L + V_R)`
- **Output** — `ConcurrentChainsPrediction(v_left=0.12, v_right=0.07, predicted_proportion_left=0.63, observed_proportion_left=0.58, deviation=-0.05, k=0.05)`
- **Reference** — Mazur, J. E. (2001). Hyperbolic value addition and general models of animal choice. *Psychological Review*, 108(1), 96-112. <https://doi.org/10.1037/0033-295X.108.1.96>

![Observed vs Mazur-predicted initial-link allocation](../../assets/figures/concurrent_chains.png)

### Delay reduction — `DelayReductionPrediction`

- **Theme** — The same choice, predicted from the schedules alone. A terminal link is preferred in proportion to how much its onset shortens the expected time to reinforcement. Lengthening the initial links brings the prediction toward indifference, which a comparison of the terminal links alone does not predict.
- **Equation** — predicted `P(left) = (T - t_L) / ((T - t_L) + (T - t_R))`, 1 when only the left term is positive and 0 when only the right one is. `t_L` and `t_R` are the expected times to the reinforcer from the onset of each terminal link; `T` is the one from the onset of the initial links, computed from the programmed intervals.
- **Input** — The mean intervals of the four links and the responses of the initial links only.
- **Output** — `DelayReductionPrediction(time_to_reinforcement=120.0, reduction_left=90.0, reduction_right=30.0, predicted_proportion_left=0.75, observed_proportion_left=0.7, deviation=-0.05)` for initial links VI 120 s and terminal links VI 30 s and VI 90 s, with 70 and 30 responses
- **Limitations** — Equal terminal links predict 0.5 whatever the initial links are. Equation 3 of Squires and Fantino (1971), which corrects this with the rate of reinforcement on each key, is not implemented.
- **References**
  - Fantino, E. (1969). Choice and rate of reinforcement. *JEAB*, 12(5), 723-730. <https://doi.org/10.1901/jeab.1969.12-723>
  - Squires, N., & Fantino, E. (1971). A model for choice in simple concurrent and concurrent-chains schedules. *JEAB*, 15(1), 27-38. <https://doi.org/10.1901/jeab.1971.15-27>

![Predicted choice of the VI 30-s terminal link as equal initial links get longer](../../assets/figures/delay_reduction.png)

### Stay-switch & COD — `StaySwitchMetrics` / `CODComplianceResult`

- **Theme** — Concurrent-schedule changeover behavior. `analyze_stay_switch` decomposes a side-tagged response sequence into stay bouts and reports changeover counts, mean stay length, and changeover rate per minute. `check_cod_compliance` reports the fraction of reinforcers preceded by a respect of the programmed COD window.
- **Output** — `StaySwitchMetrics(n_changeovers=24, n_stays=25, mean_stay_responses=4.0, mean_stay_duration_sec=1.5, changeover_rate_per_min=12.4, ...)` and `CODComplianceResult(cod_sec=2.0, n_reinforcers=18, n_compliant=14, compliance_rate=0.78)`
- **Reference** — Stubbs, D. A., & Pliskoff, S. S. (1969). Concurrent responding with fixed relative rate of reinforcement. *JEAB*, 12(6), 887-895. <https://doi.org/10.1901/jeab.1969.12-887>

![Stay-bout cumulative record across alternations](../../assets/figures/stay_switch.png)

### Reversal learning — `ReversalMetrics` / `WinStayLoseShift`

- **Theme** — In a reversal procedure the alternative with the higher probability of reinforcement changes within the session, for example after eight consecutive choices of it. Input is one entry per trial: the choice (`None` for an omission), whether it was reinforced, and which alternative was the richer one. A choice of the richer alternative is correct whether or not it was reinforced.
- **Errors and reversals** — `analyze_reversals(choices, richer_sides)`. Perseverative errors are the errors before the first correct choice after a reversal; reacquisition errors are the remaining errors of the phase (Beale, 1970, describing Eimas, 1967; Dalton et al., 2016). In a phase that a reversal ended, `n_errors` is the number of errors to criterion. The rate is `100 · reversals / (trials − omissions)` (Dalton et al., 2016).
- **Win-stay and lose-shift** — `analyze_win_stay_lose_shift(choices, reinforced)`. Win-stay = reinforced choices followed by the same choice / reinforced choices; lose-shift = non-reinforced choices followed by a different choice / non-reinforced choices (Bari et al., 2010). `previous_choice="correct"` or `"incorrect"` restricts the first trial of the pair, as Dalton et al. (2016) did; it needs `richer_sides`.
- **Not settled by the sources** — The articles do not say what to do when the next trial has no choice, or when a reversal falls between the two trials. By default both stay in the denominator, as the definitions are written. `no_next_choice="drop"` leaves out choices without a next choice, `"skip"` uses the next choice after the omissions, and `across_reversals=False` leaves out pairs that span a reversal. Report the setting with the result.
- **Last trial** — A reversal is a change of `richer_sides` from one trial to the next, so one that is due after the last trial is not counted.
- **Output** — `ReversalMetrics(n_trials=14, n_omissions=2, n_reversals=2, reversals_per_100_trials=16.67, phases=(..., ReversalPhase(richer_side="R", first_trial=4, completed=True, n_correct=3, n_errors=3, n_omissions=1, perseverative_errors=2, reacquisition_errors=1), ...))` and `WinStayLoseShift(win_stay=0.714, lose_shift=0.4, n_win=7, n_win_stay=5, n_lose=5, n_lose_shift=2)`
- **References** — Bari, A., Theobald, D. E., Caprioli, D., Mar, A. C., Aidoo-Micah, A., Dalley, J. W., & Robbins, T. W. (2010). Serotonin modulates sensitivity to reward and negative feedback in a probabilistic reversal learning task in rats. *Neuropsychopharmacology*, 35(6), 1290-1301. <https://doi.org/10.1038/npp.2009.233> — Beale, I. L. (1970). The effects of amount of training per reversal on successive reversals of a color discrimination. *Journal of the Experimental Analysis of Behavior*, 14(3), 345-352. <https://doi.org/10.1901/jeab.1970.14-345> — Dalton, G. L., Wang, N. Y., Phillips, A. G., & Floresco, S. B. (2016). Multifaceted contributions by different regions of the orbitofrontal and medial prefrontal cortex to probabilistic reversal learning. *Journal of Neuroscience*, 36(6), 1996-2006. <https://doi.org/10.1523/JNEUROSCI.3366-15.2016> — Verharen, J. P. H., den Ouden, H. E. M., Adan, R. A. H., & Vanderschuren, L. J. M. J. (2020). Modulation of value-based decision making behavior by subregions of the rat prefrontal cortex. *Psychopharmacology*, 237(5), 1267-1280. <https://doi.org/10.1007/s00213-020-05454-7>

### Preference pulse — `PreferencePulse`

- **Theme** — After a reinforcer on a concurrent schedule, preference for the alternative that just produced it is raised for a while: Davison and Baum (2006) describe a period of 20 to 30 responses, and Krägeloh et al. (2005), citing earlier work, a return toward indifference over about 20 to 25 s. Both studies used pigeons. `compute_preference_pulse` tabulates this local preference; `preference_pulse_from_records` does so from the records of an OKL v1 log.
- **Equation** — `log10(P_k / N_k)`, where `P_k` and `N_k` are the responses on the just-reinforced and on the other alternative, summed over reinforcers
- **Computation** — The responses after each reinforcer are counted up to and including the one that produces the next reinforcer. With `index="response"` (default), `k` is the position of the response after the reinforcer (1, 2, ...) and a position with fewer than 40 responses gets no value (Krägeloh et al., 2005). With `index="time"`, `k` is a 2-s bin (0, 1, ...), a bin with fewer than 20 responses gets no value, and exclusive preference is recorded as ±3.5 (Boutros et al., 2011); this module uses ±3.5 with the response index too. The sources write "log" without a base; base 10 is this module's reading. `reinforcer_side` restricts the count to reinforcers on one side, which shows a side bias that pooling hides.
- **Choosing the index** — The two indices can lead to different conclusions when the latency to the first response differs between the events compared; Boutros et al. (2010) recommend time, particularly in that case. Published pulses use both: Davison and Baum (2002) counted by time in 5-s bins, which `index="time", bin_sec=5` (`--index time --bin-sec 5`) gives.
- **Caution: a pulse without any reinforcer effect** — An organism that tends to stay on one alternative for several responses gives a pulse even when reinforcers change nothing, because the reinforced response was itself on P. McLean et al. (2014) obtained pulses from simulated visits with no local effect of reinforcement. The figure shows the same with a generated organism that switches sides with probability .1 per response, whatever was reinforced: `log10(P/N)` at the first response is close to log10(.9/.1) = 0.95. A pulse alone is therefore not evidence of a local reinforcer effect.
- **Control** — Compute the same pulse from non-reinforced responses and subtract it (the *residual* pulse): pass those responses as `event_sides` / `event_times` and the reinforcer times as `stop_times`. The figure starts the control from every non-reinforced response; the abstracts cited here do not say which responses to start from. Gomes-Ng et al. (2017) report that residual pulses may still misrepresent reinforcer effects and suggest analyzing visits as well (`analyze_stay_switch` gives the mean stay).
- **Output** — `PreferencePulse(index_kind='response', bin_sec=None, min_count=40, n_events=1055, points=(PulsePoint(index=1, n_p=949, n_n=106, log_ratio=0.95), ...))`
- **Command line** — `operantkit-analyze preference-pulse session.okl --max-index 40 --plot pulse.png` prints the table as JSON (`log_ratio` is `null` below the minimum count) and writes the graph. `--index time --bin-sec 2` counts by time, `--min-count` changes the minimum, and `--side 0` uses only the reinforcers on operandum 0. The control is available from Python only.
- **References**
  - Boutros, N., Elliffe, D., & Davison, M. (2010). Time versus response indices affect conclusions about preference pulses. *Behavioural Processes*, 84(1), 450-454. <https://doi.org/10.1016/j.beproc.2009.11.007> (abstract only consulted)
  - Boutros, N., Elliffe, D., & Davison, M. (2011). Examining the discriminative and strengthening effects of reinforcers in concurrent schedules. *JEAB*, 96(2), 227-241. <https://doi.org/10.1901/jeab.2011.96-227>
  - Davison, M., & Baum, W. M. (2002). Choice in a variable environment: Effects of blackout duration and extinction between components. *JEAB*, 77(1), 65-89. <https://doi.org/10.1901/jeab.2002.77-65>
  - Davison, M., & Baum, W. M. (2006). Do conditional reinforcers count? *JEAB*, 86(3), 269-283. <https://doi.org/10.1901/jeab.2006.56-05>
  - Gomes-Ng, S., Elliffe, D., & Cowie, S. (2017). How do reinforcers affect choice? Preference pulses after responses and reinforcers. *JEAB*, 108(1), 17-38. <https://doi.org/10.1002/jeab.260> (abstract only consulted)
  - Krägeloh, C. U., Davison, M., & Elliffe, D. M. (2005). Local preference in concurrent schedules: The effects of reinforcer sequences. *JEAB*, 84(1), 37-64. <https://doi.org/10.1901/jeab.2005.114-04>
  - McLean, A. P., Grace, R. C., Pitts, R. C., & Hughes, C. E. (2014). Preference pulses without reinforcers. *JEAB*, 101(3), 317-336. <https://doi.org/10.1002/jeab.84> (abstract only consulted)

![Pulse of a generated organism without reinforcer effects, and the residual after the control](../../assets/figures/preference_pulse.png)

### Hierarchical GML — `HierarchicalGMLFit`

- **Theme** — Empirical-Bayes random-effects fit of the GML across multiple subjects. Each subject has its own `(a_i, b_i)` drawn from `(N(μ_a, τ_a²), N(μ_b, τ_b²))`. Marginalising the subject-level Gaussians analytically gives a closed-form marginal log-likelihood for the hyperparameters, maximised by Nelder-Mead (maximum likelihood, not REML). Wald 95 % CIs on the group means use the GLS standard error at the estimate. Estimates, log-likelihood and standard errors agree with statsmodels `MixedLM` (random intercept plus an independent random slope, `reml=False`).
- **Output** — `HierarchicalGMLFit(mu_sensitivity=0.85, sd_sensitivity=0.10, mu_bias=0.02, sd_bias=0.06, sigma_obs=0.05, sensitivity_ci=(0.78, 0.92), bias_ci=(-0.02, 0.06), n_subjects=8, n_observations=64, log_likelihood=...)`
- **Reference** — Gelman, A., & Hill, J. (2007). *Data analysis using regression and multilevel/hierarchical models*. Cambridge University Press.

![Per-subject lines and group-level fit overlay](../../assets/figures/hierarchical_gml.png)

### Killeen MPR — `KilleenLawParameters`

- **Theme** — Killeen (1994) extends Herrnstein's hyperbola with a *coupling* parameter `δ` (response unit time): `B = (k a R) / (a R δ + 1)`. Asymptotic rate at `R → ∞` equals `k / δ`. Because `(a, k, δ)` are not separately identifiable from `(R, B)` data alone, `δ` must be supplied (typically the minimum observed IRT).
- **Equation** — `B = (k · a · R) / (a · R · δ + 1)`
- **Output** — `KilleenLawParameters(k=2.0, a=0.5, delta=0.02, r_squared=0.99, n=7)`
- **Reference** — Killeen, P. R. (1994). Mathematical principles of reinforcement. *Behavioral and Brain Sciences*, 17(1), 105-135. <https://doi.org/10.1017/S0140525X00033628>

![Killeen MPR semilog fit with k/δ asymptote](../../assets/figures/killeen_law.png)
