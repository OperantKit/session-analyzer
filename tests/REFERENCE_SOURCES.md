# Sources of the values copied into the tests

Every number in `tests/` that was copied from an article or from the output of another program is listed here with its origin. Values that a test computes itself (by hand, from made-up data, or by calling NumPy or SciPy while it runs) are not listed.

`tests/test_reference_sources.py` reads both tables. It fails when a test file names a program of the first table (in any case, also inside a function name), or says "R package" or "reference implementation", without a row for it in the second table, and when a row points to a test that does not exist. It cannot detect a value copied from an article, or from a program missing from the first table, without a mention in the file, nor a further value from a program that already has a row for that file; add the row by hand.

Data sets that exist only in a GPL package are not copied into this repository. Use data printed in an article, or made-up data with values worked out by hand. Single output values of such a package are kept and marked `results`.

## Programs

The license is the one the program declares; "version" is the one that produced the values.

| Program | Version | License | Where |
|---|---|---|---|
| SingleCaseES | 0.7.4 | GPL-3 | https://cran.r-project.org/package=SingleCaseES |
| beezdemand | not recorded (values from the package README) | GPL (>= 2) | https://cran.r-project.org/package=beezdemand |
| discountingtools | not recorded (demo settings only) | GPL (>= 2) | https://github.com/miyamot0/discountingtools |
| statsmodels | 0.15.0 | BSD-3-Clause | https://pypi.org/project/statsmodels/ |
| hmmlearn | 0.3.3 | BSD | https://pypi.org/project/hmmlearn/ |
| lifelines | 0.30.3 | MIT | https://pypi.org/project/lifelines/ |
| SCRT | 1.3.1 | GPL (>= 2) | https://cran.r-project.org/package=SCRT |
| scan::rand_test | 0.68.1 (function body run outside the package) | GPL (>= 3) | https://cran.r-project.org/package=scan |

## Values

"Copied" says what was taken: `data` (an input series), `results` (output or printed values), `settings` (parameters of a demo). "Article" gives the place where the article prints the same value; "not checked" means the article text was not at hand when this table was written. "Disagreement" records a printed value that the test does not use.

| Test | Source | Program | Copied | Article | Disagreement |
|---|---|---|---|---|---|
| `test_aversive.py::test_suppression_ratio_reproduces_azrin_1960_daily_counts`, `test_aversive.py::test_suppression_ratio_below_azrin_1960_first_session_bound` | Azrin (1960) | — | results | pp. 125-126 (text) | — |
| `test_breakpoint.py::test_breakpoint_is_last_completed_ratio_on_published_series` | Richardson & Roberts (1996) | — | results | p. 4 (series, steps 1-15) | — |
| `test_cli.py::test_single_case_subcommand_reports_each_case` | Parker, Vannest, Davis & Sauber (2011) | — | data | p. 286 (text) | — |
| `test_clock_drift.py::test_line_equals_the_handbook_example_fit` | Riley (2008) | — | data, results | Tables 29 and 30, not checked | — |
| `test_ddm.py::test_matches_wagenmakers_2007_appendix_output`, `test_ddm.py::test_forward_model_matches_wagenmakers_2007_appendix_summary` | Wagenmakers, van der Maas & Grasman (2007) | — | data, results | Appendix, not checked | — |
| `test_demand.py::test_approximate_pmax_matches_beezdemand_pmaxd`, `test_demand.py::test_exact_pmax_reaches_beezdemand_omaxa` | package README | beezdemand | results | none found; Hursh (2014) and Hursh & Roma (2013) not checked | — |
| `test_discounting.py::test_recovers_k_on_a_wide_delay_grid` | demo of the package | discountingtools | settings | none; the equation is that of Mazur (1987) | — |
| `test_forgetting.py::test_reproduces_white_1985_table_2`, `test_forgetting.py::test_white_1985_bird_without_errors_is_reproduced_when_that_delay_is_left_out` | White (1985) | — | data, results | Table 1 on p. 18, Table 2 on p. 21 | T5 of condition B: log d of Equation 1 does not exist at 0.5 s (160 of 160 correct after S1) and the article does not say how it was treated; Table 2 is obtained without that delay |
| `test_discontinuous_recording.py::test_partial_interval_error_equals_brereton_table_1` | Brereton, Tuke & Fernandez (2022) | — | results | Table 1 (one-zero sampling, 5-s and 50-s intervals; the streams of behavior are made up) | — |
| `test_hierarchical_gml.py::test_matches_statsmodels_mixedlm_ml_estimates`, `test_hierarchical_gml.py::test_interval_half_width_uses_statsmodels_standard_error` | output for made-up data | statsmodels | results | none | — |
| `test_hmm_segment.py::test_fit_matches_hmmlearn_maximum_likelihood`, `test_hmm_segment.py::test_forward_and_viterbi_match_hmmlearn_at_fixed_parameters` | output for made-up data | hmmlearn | results | none | — |
| `test_monetary_choice.py::test_indifference_k_of_the_worked_example_of_kaplan_2016` | Kaplan et al. (2016) | — | data, results | Equation 6 (one item and its k) | — |
| `test_interobserver_agreement.py::test_count_indices_equal_the_reed_azulay_example`, `test_interobserver_agreement.py::test_interval_indices_equal_the_reed_azulay_example` | Reed & Azulay (2011) | — | data, results | sections "Choosing an Event-Based Algorithm" and "Choosing an Interval-Based IOA Algorithm" (text; which observer scored intervals 1 and 7 is not stated) | — |
| `test_interobserver_agreement.py::test_indices_equal_hartmann_table_2`, `test_interobserver_agreement.py::test_indices_equal_hartmann_table_3` | Hartmann (1977) | — | data, results | Table 2 (p. 108) with the values in the text (pp. 108-110); Table 3 | — |
| `test_peak.py::test_rate_function_gives_the_peak_rate_of_the_roberts_1981_example` | Roberts (1981) | — | data, results | p. 244 (peak time 19.5 s, two bins and the peak rate; the other bins are made up) | — |
| `test_pr_schedule.py::test_hodos_series_matches_richardson_roberts_first_10_steps`, `test_pr_schedule.py::test_hodos_series_matches_richardson_roberts_steps_11_to_20`, `test_pr_schedule.py::test_classify_full_richardson_roberts_series_extrapolates_step_21` | Richardson & Roberts (1996) | — | results | p. 4 (series and formula) | — |
| `test_psychometric.py::test_matches_statsmodels_binomial_glm` | output for made-up data | statsmodels | results | none | — |
| `test_randomization_test.py::test_ab_equals_the_michiels_onghena_example` | Michiels & Onghena (2019) | — | data, results | p. 2460 (text) | — |
| `test_randomization_test.py::test_abab_equals_the_bulte_onghena_example` | Bulté & Onghena (2008), data of Onghena (1992) | — | data, results | pp. 474-475 (data in Table 1, p. 475) | — |
| `test_randomization_test.py::test_abab_equals_the_heyvaert_onghena_example` | Heyvaert & Onghena (2014), data of Lorimer et al. (2002) | — | data, results | text of the authors' version, which has no journal page numbers | — |
| `test_randomization_test_alternating.py::test_restricted_equals_the_heyvaert_onghena_example`, `test_randomization_test_alternating.py::test_number_of_sequences_of_three_and_three_sessions` | Heyvaert & Onghena (2014), data of Van Laarhoven et al. (2010) | — | data, results | text of the authors' version, which has no journal page numbers | — |
| `test_randomization_test_alternating.py::test_complete_equals_the_edgington_example` | Yamada (1999), data of Edgington (1967) | — | data, results | p. 47 | the text gives a mean difference of 3.5; the printed values give 3.667, and the test does not use it |
| `test_randomization_test_alternating.py::test_blocks_equal_the_scrt_output` | data: Yamada (1999), from Edgington (1967) | SCRT | data, results | data: p. 47; result: none | — |
| `test_randomization_test_multiple_baseline.py::test_koehler_levin_size_equals_the_bulte_onghena_example` | Bulté & Onghena (2009), data of Ziegler (1994) | — | data, results | pp. 481-482 (data in Table 1, start points in Table 2) | the printed p, .006, comes from 1,000 random assignments; the test checks that it agrees with the exhaustive 69/15,000 within sampling error |
| `test_randomization_test_multiple_baseline.py::test_sizes_and_statistic_equal_the_yamada_example` | Yamada (1999), data of Wampold & Worsham (1986) | — | data, results | pp. 52-53 | the printed p values, 5/24 and 630/28,561, do not follow from the printed data, which give 1/24 and 6/28,561; the original article was not at hand |
| `test_randomization_test_multiple_baseline.py::test_p_values_equal_the_output_of_scrt_and_scan` | data: Yamada (1999), from Wampold & Worsham (1986) | SCRT | data, results | data: pp. 52-53; results: none | see the row above |
| `test_randomization_test_multiple_baseline.py::test_p_values_equal_the_output_of_scrt_and_scan` | data: Yamada (1999), from Wampold & Worsham (1986) | scan::rand_test | data, results | data: pp. 52-53; result (6/28,561): none | see the row above |
| `test_signal_detection.py::test_matches_stanislaw_todorov_1999_figure_1` | Stanislaw & Todorov (1999) | — | results | Figure 1, not checked | — |
| `test_single_case.py::test_nap_parker_vannest_davis_2011`, `test_single_case.py::test_pnd_parker_vannest_davis_2011`, `test_single_case.py::test_tau_parker_vannest_davis_2011`, `test_single_case.py::test_tau_u_default_parker_vannest_davis_2011` | Parker, Vannest & Davis (2011) | SingleCaseES | data, results | results: pp. 8 and 10-12 of the online-first version; data: drawn in Figure 1, listed as numbers by the program and by Pustejovsky (2016) | — |
| `test_single_case.py::test_nap_parker_vannest_2009_example` | Parker & Vannest (2009) | — | data, results | pp. 360-361 (text) | — |
| `test_single_case.py::test_parker2011_table1_counts`, `test_single_case.py::test_parker2011_tau_values`, `test_single_case.py::test_parker2011_original_control_method` | Parker, Vannest, Davis & Sauber (2011) | — | data, results | p. 286 (data), Table 1 on p. 291, steps on p. 292 | #neg of "A vs. B + trend B": Table 1 prints 3, the test uses 2, which the worked step on p. 292, S = 25 - 2 = 23, and the S and Tau of the same column require |
| `test_single_case.py::test_tau_u_parker_original_denominator_pustejovsky`, `test_single_case.py::test_tau_u_pustejovsky_table` | Pustejovsky (2016), web page; no license stated | — | data, results | 31/42 (second series, revised) is printed by Parker, Vannest & Davis (2011); the other values were found only on the web page | — |
| `test_survival.py::test_matches_lifelines_on_freireich_6mp_arm` | data: Gehan (1965) | lifelines | data, results | data: Gehan (1965), not checked; results: none searched | — |
| `test_visual_analysis.py::test_contrast_overlap_nap_pnd_on_parker_2011` | Parker, Vannest, Davis & Sauber (2011) | — | data | p. 286 (text) | — |

## References

- Azrin, N. H. (1960). Effects of punishment intensity during variable-interval reinforcement. *Journal of the Experimental Analysis of Behavior, 3*(2), 123-142. https://doi.org/10.1901/jeab.1960.3-123
- Brereton, J. E., Tuke, J., & Fernandez, E. J. (2022). A simulated comparison of behavioural observation sampling methods. *Scientific Reports, 12*(1), Article 3096. https://doi.org/10.1038/s41598-022-07169-5
- Bulté, I., & Onghena, P. (2008). An R package for single-case randomization tests. *Behavior Research Methods, 40*(2), 467-478. https://doi.org/10.3758/BRM.40.2.467
- Bulté, I., & Onghena, P. (2009). Randomization tests for multiple-baseline designs: An extension of the SCRT-R package. *Behavior Research Methods, 41*(2), 477-485. https://doi.org/10.3758/BRM.41.2.477
- Gehan, E. A. (1965). A generalized Wilcoxon test for comparing arbitrarily singly-censored samples. *Biometrika, 52*(1/2), 203-224. https://doi.org/10.1093/biomet/52.1-2.203
- Hartmann, D. P. (1977). Considerations in the choice of interobserver reliability estimates. *Journal of Applied Behavior Analysis, 10*(1), 103-116. https://doi.org/10.1901/jaba.1977.10-103
- Heyvaert, M., & Onghena, P. (2014). Randomization tests for single-case experiments: State of the art, state of the science, and state of the application. *Journal of Contextual Behavioral Science, 3*(1), 51-64. https://doi.org/10.1016/j.jcbs.2013.10.002
- Kaplan, B. A., Amlung, M., Reed, D. D., Jarmolowicz, D. P., McKerchar, T. L., & Lemley, S. M. (2016). Automating scoring of delay discounting for the 21- and 27-item Monetary Choice Questionnaires. *The Behavior Analyst, 39*(2), 293-304. https://doi.org/10.1007/s40614-016-0070-9
- Michiels, B., & Onghena, P. (2019). Randomized single-case AB phase designs: Prospects and pitfalls. *Behavior Research Methods, 51*(6), 2454-2476. https://doi.org/10.3758/s13428-018-1084-x
- Parker, R. I., & Vannest, K. J. (2009). An improved effect size for single-case research: Nonoverlap of all pairs. *Behavior Therapy, 40*(4), 357-367. https://doi.org/10.1016/j.beth.2008.10.006
- Parker, R. I., Vannest, K. J., & Davis, J. L. (2011). Effect size in single-case research: A review of nine nonoverlap techniques. *Behavior Modification, 35*(4), 303-322. https://doi.org/10.1177/0145445511399147
- Parker, R. I., Vannest, K. J., Davis, J. L., & Sauber, S. B. (2011). Combining nonoverlap and trend for single-case research: Tau-U. *Behavior Therapy, 42*(2), 284-299. https://doi.org/10.1016/j.beth.2010.08.006
- Pustejovsky, J. E. (2016). What is Tau-U? https://jepusto.com/posts/What-is-Tau-U/
- Reed, D. D., & Azulay, R. L. (2011). A Microsoft Excel 2010 based tool for calculating interobserver agreement. *Behavior Analysis in Practice, 4*(2), 45-52. https://doi.org/10.1007/BF03391783
- Richardson, N. R., & Roberts, D. C. S. (1996). Progressive ratio schedules in drug self-administration studies in rats: A method to evaluate reinforcing efficacy. *Journal of Neuroscience Methods, 66*(1), 1-11. https://doi.org/10.1016/0165-0270(95)00153-0
- Riley, W. J. (2008). *Handbook of frequency stability analysis* (NIST Special Publication 1065). National Institute of Standards and Technology.
- Roberts, S. (1981). Isolation of an internal clock. *Journal of Experimental Psychology: Animal Behavior Processes, 7*(3), 242-268. https://doi.org/10.1037/0097-7403.7.3.242
- Stanislaw, H., & Todorov, N. (1999). Calculation of signal detection theory measures. *Behavior Research Methods, Instruments, & Computers, 31*(1), 137-149. https://doi.org/10.3758/BF03207704
- Wagenmakers, E.-J., van der Maas, H. L. J., & Grasman, R. P. P. P. (2007). An EZ-diffusion model for response time and accuracy. *Psychonomic Bulletin & Review, 14*(1), 3-22. https://doi.org/10.3758/BF03194023
- White, K. G. (1985). Characteristics of forgetting functions in delayed matching to sample. *Journal of the Experimental Analysis of Behavior, 44*(1), 15-34. https://doi.org/10.1901/jeab.1985.44-15
- Yamada, T. (1999). Introduction of randomization tests as methods for analyzing single-case data. *Japanese Journal of Behavior Analysis, 13*(1), 44-58. https://doi.org/10.24456/jjba.13.1_44 (in Japanese)
