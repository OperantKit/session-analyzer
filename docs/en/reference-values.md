# Reference values

[日本語版](../ja/reference-values.md)

How each analysis in `session_analyzer.analytics` is checked against its source. 57 analytics modules: 10 match published values, 4 match an independent reference implementation, 6 match the source's formulas, 6 have published values whose text was not retrieved and 31 have no published values; those 37 are checked by closed forms, recovery of known parameters and hand computation.

Each row is a test marked `@pytest.mark.reference(module=..., verdict=..., source=...)`. `tests/test_reference_value_coverage.py` fails when an analytics module has no such test, when a `properties` or `not-retrieved` module is missing from its allowlist with a reason, or when this table disagrees with the marks.

Verdicts:

- `published`: equals values printed in the source or in a reference package's published output.
- `reference-implementation`: equals an independent package run on the same data.
- `definition`: equals the source's formulas (the source has no numeric example).
- `not-retrieved`: the source prints values, but its text was not retrieved (scanned or paywalled); checked by properties meanwhile.
- `properties`: no published values exist; checked by closed forms, recovery of known parameters and hand computation.

| Module | Verdict | Source | Reference implementation | What the test checks |
|---|---|---|---|---|
| `aversive` | `published` | Azrin (1960) | — | suppression ratio equals the printed daily counts 900 / 2800; first-session rate 40 → below 15 per minute |
| `ddm` | `published` | Wagenmakers, van der Maas & Grasman (2007) | EZ-diffusion (R, appendix) | appendix output v 0.09993853, a 0.1399702, Ter 0.30003 |
| `forgetting` | `published` | White (1985) | — | log d0, b, VAC and mean square of Table 2 from the counts of Table 1, 10 fits within 0.0015; the bird with no errors at 0.5 s agrees when that delay is left out |
| `delay_reduction` | `published` | Fantino (1969) | — | the four predictions of Table II: .90, .55, .75 and 1.00 |
| `discontinuous_recording` | `published` | Brereton, Tuke & Fernandez (2022) | — | Table 1: mean errors of one-zero sampling at 5-s and 50-s intervals (6 cells) |
| `interobserver_agreement` | `published` | Reed & Azulay (2011); Hartmann (1977) | — | Reed & Azulay's examples: total count 100%, exact count 66.7%, interval 71.4%, occurrence 50%, nonoccurrence 60%; Hartmann's Tables 2 and 3: percentage and occurrence agreement and κ of 5 tables, nonoccurrence agreement of 1 |
| `pr_schedule` | `published` | Richardson & Roberts (1996) | — | ratio series steps 1-20 equal the printed series |
| `randomization_test` | `published` | Bulté & Onghena (2008, 2009); Heyvaert & Onghena (2014); Michiels & Onghena (2019); Yamada (1999) | — | AB: 21 assignments, 4.07, p = 1/21; ABAB: 165 and p = .0242, 455 and p = .01318681; alternating: 84 and p = .04761905, 924 and p = 5/924; multiple baseline: 15,000, 24 and 28,561 assignments and 11.02, but no printed p value (one is sampled, two do not follow from the printed data); counts equal exact fractions on made-up data |
| `signal_detection` | `published` | Stanislaw & Todorov (1999) | — | Figure 1: d′ 2.00, c −0.50, ln β −1.00, A′ .89, B″ −0.55 |
| `single_case` | `published` | Parker, Vannest & Davis (2011) | `scipy.stats.kendalltau` | NAP 38.5/42, PND 5/7, Tau 35/42, Tau-U 31/42; Tau-U counts of Parker, Vannest, Davis & Sauber (2011) Table 1; tau-b of the trend rows equals SciPy |
| `hierarchical_gml` | `reference-implementation` | Gelman & Hill (2007) | statsmodels `MixedLM` | estimates, log-likelihood and fixed-effect SEs equal statsmodels (ML) |
| `hmm_segment` | `reference-implementation` | Rabiner (1989) | hmmlearn `GaussianHMM` | estimates, log-likelihood and Viterbi path equal hmmlearn |
| `psychometric` | `reference-implementation` | Wichmann & Hill (2001) | statsmodels binomial GLM | μ, σ and log-likelihood equal statsmodels (γ = 0, lapse = 0) |
| `survival` | `reference-implementation` | Kaplan & Meier (1958) | lifelines `KaplanMeierFitter` | Freireich 6-MP arm: S(t) and median 23 equal lifelines |
| `clock_drift` | `definition` | Riley (2008) | — | slope and intercept equal the least squares line of section 5.18; recovers a known 100 ppm drift |
| `peak` | `definition` | Roberts (1981); Balcı & Freestone (2020) | — | peak time by the iterated median, and the article's worked peak rate of 24 per minute; `analyze_peak_trial_lhl` equals the printed formula by hand; its attribution to Church, Meck & Gibbon (1994) is not checked (paywalled). `analyze_peak_trial_mle` and `analyze_peak_trial_binned` are this package's own and only recover known low-high-low trials |
| `monetary_choice` | `definition` | Kaplan et al. (2016) | — | k of the worked example (Equation 6); scoring steps by hand on made-up items, not compared with a printed score |
| `reversal_learning` | `definition` | Bari et al. (2010); Dalton et al. (2016) | — | every count equals a hand count on a made-up session of 14 trials with two reversals (no numeric example) |
| `tracking` | `definition` | Meyer et al. (2012) | — | formulas and ±0.5 cut-offs of Table 1 (no numeric example) |
| `preference_pulse` | `definition` | Krägeloh, Davison, & Elliffe (2005); Boutros, Elliffe, & Davison (2011) | — | response window, 40-response and 20-response floors, 2-s bins and ±3.5 of the procedures; pulse sizes are printed only in figures; recovers a planted pulse size and length |
| `generalization` | `not-retrieved` | Guttman & Kalish (1956) | — | paywalled; equals an independent profiled least-squares fit |
| `killeen_law` | `not-retrieved` | Killeen (1994) | — | fitted-parameter table paywalled; β and γ identifiable |
| `matching` | `not-retrieved` | Baum (1974) | `numpy.polyfit` | Table 1 not retrieved; fit equals ordinary least squares, single-observation case by hand |
| `momentum` | `not-retrieved` | Nevin (1992) | `numpy.linalg.lstsq` | published values not retrieved; recovers a known m |
| `schneider_segment` | `not-retrieved` | Schneider (1969) | — | breakpoint table not retrieved; recovers an exact two-line record |
| `time_matching` | `not-retrieved` | Baum & Rachlin (1969) | `numpy.polyfit` | data table not retrieved; equals least squares and `matching` |
| `demand` | `properties` | Hursh & Silberberg (2008); Kaplan et al. (2019) | beezdemand (R), P_max only | recovers known parameters; the log10 fit equals SciPy least squares; approximate and exact P_max equal the beezdemand README output (Pmaxd 8.453799, Omaxd 22.63159) |
| `discounting` | `properties` | Myerson & Green (1995) | — | recovers known k, s, and h; reduces to the hyperbola at s = 1 and to the expected value at h = 1 |
| `visual_analysis` | `properties` | Kratochwill et al. (2010) | — | level, trend, variability, immediacy and overlap by hand |
| `bout` | `properties` | Shull, Gaynor & Grimes (2001) | — | recovers a known two-component mixture (estimator differs from the original log-survivor method) |
| `breakpoint` | `properties` | Richardson & Roberts (1996) | — | last completed ratio on the published ratio series, threshold included |
| `change_point` | `properties` | Gallistel, Fairhurst & Balsam (2004) | — | recovers known rate steps in 0/1, count and event-time records; bounds the change points found in stationary records |
| `choice` | `properties` | Herrnstein (1961) | — | proportions and thresholds by hand |
| `concurrent_chains` | `properties` | Mazur (2001) | — | V = A/(1 + kD) closed form |
| `cross_elasticity_matrix` | `properties` | Hursh & Roma (2013) | `numpy.polyfit` | recovers partial elasticities; agrees with `unit_price` |
| `extinction_burst` | `properties` | Lerman & Iwata (1995) | — | threshold and window boundary by hand |
| `indifference` | `properties` | Mazur (1987) | — | stability window by hand, titration converges |
| `irt_spectrum` | `properties` | Wei (2006) | `numpy.correlate`, `scipy.signal.periodogram` | equals NumPy / SciPy standard functions |
| `lag_variability` | `properties` | Page & Neuringer (1985) | — | Lag-N pass rate by hand |
| `latency` | `properties` | none cited | Python `statistics` | pairing and cut-off by hand; summary equals `statistics` |
| `laws_of_covariance` | `properties` | Podlesnik & Baum (2024) | — | closed form (the point prediction is this module's own) |
| `log_survivor` | `properties` | Shull (1991) | — | Poisson IRTs give a line with slope −rate |
| `matching_induction` | `properties` | Baum & Grace (2020) | — | induction term is tanh(ln r / 2); parameters recovered (the form is this module's own) |
| `ngram_entropy` | `properties` | Towse & Neil (1998) | `scipy.stats.entropy` | de Bruijn sequence gives H_n = n bits |
| `observing` | `properties` | Dinsmoor (1983) | — | rates and ratios by hand |
| `prp` | `properties` | Fry, Kelleher & Cook (1960) | — | quarter-life equals 0.25^(1/p) for power cumulative records |
| `renewal` | `properties` | Bouton (2004) | — | all context designs and ratios by hand |
| `rescorla_wagner` | `properties` | Rescorla & Wagner (1972) | — | V_n = λ(1 − (1 − αβ)^n); compound CS: summed error, blocking after A+ pretraining, single CS equals the one-stimulus case |
| `resurgence` | `properties` | Epstein (1985) | — | windowed means, differences and ratios by hand |
| `run_length` | `properties` | Schlinger, Derenne & Baron (2008) | — | pause and run by hand |
| `scalar_timing` | `properties` | Gibbon (1977) | — | coefficient of variation by hand |
| `stay_switch` | `properties` | Stubbs & Pliskoff (1969) | — | changeovers and COD compliance by hand |
| `stimulus_control` | `properties` | Hanson (1959) | — | suppression ratio and peak shift by hand |
| `td_learning` | `properties` | Sutton (1988) | — | converges to the discounted return (closed form) |
| `unit_price` | `properties` | Hursh (1980) | `numpy.polyfit` | unit-price equivalence, elasticity recovery, equals least squares |
| `variability` | `properties` | Page & Neuringer (1985) | `scipy.stats.entropy` | U = 1 / 0 / 2/3 closed forms |
| `within_session` | `properties` | McSweeney, Roll & Cannon (1994) | — | recovers a known inverted U |

Full references for each source are in the [analysis catalog](analyses/index.md) and in each module's docstring.
