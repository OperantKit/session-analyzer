# Modules and their sources

[日本語版](../ja/modules.md)

Every module in `session_analyzer.analytics` (57 modules), plus the two cumulative-record plots in `session_analyzer.visualizer`, with the source each one cites. For the equations and example output of the main analyses, see the [analysis catalog](analyses/index.md).

## Plots (`session_analyzer.visualizer`)

| Function | What it draws |
|---|---|
| `plot_cumulative_record` | Cumulative response record with reinforcement tick marks |
| `plot_irt_coded_cumulative_record` | IRT-coded cumulative record for DRL / DRO |

## Analyses (`session_analyzer.analytics`)

| Module | Analysis | Source |
|---|---|---|
| `bout` | Bout-decomposed response rate | Shull, Gaynor, & Grimes (2001) |
| `log_survivor` | Log-survivor IRT analysis with bilinear bout fit | Shull (1991) |
| `irt_spectrum` | IRT autocorrelation and periodogram spectrum | |
| `latency` | Response latency summaries | |
| `prp` | Post-reinforcement pause (PRP) summaries and quarter-life index | Felton & Lyon (1966); Herrnstein & Morse (1958) |
| `run_length` | FR run-length decomposition | Schlinger, Derenne, & Baron (2008) |
| `schneider_segment` | Two-state break-and-run segmentation | Schneider (1969) |
| `within_session` | Within-session response-rate dynamics | McSweeney, Roll, & Cannon (1994) |
| `change_point` | Change points of a learning curve (binomial test), onset latency, dynamic interval, first fraction | Gallistel, Fairhurst, & Balsam (2004) |
| `matching` | Generalized matching law fit; single-alternative hyperbola | Baum (1974); Herrnstein (1970) |
| `hierarchical_gml` | Hierarchical empirical-Bayes generalized matching law fit | Gelman & Hill (2007) |
| `matching_induction` | Matching-with-induction fit | Baum & Grace (2020) |
| `time_matching` | Time-allocation matching | Baum & Rachlin (1969) |
| `choice` | Choice allocation for concurrent schedules | |
| `stay_switch` | Stay-switch decomposition and changeover-delay (COD) compliance for concurrent schedules | Stubbs & Pliskoff (1969) |
| `reversal_learning` | Reversal learning with discrete trials: win-stay and lose-shift, perseverative and reacquisition errors, reversals per 100 trials | Bari et al. (2010); Beale (1970); Dalton et al. (2016); Verharen et al. (2020) |
| `preference_pulse` | Preference pulse: log response ratio by the position of the response, or by the time, since a reinforcer | Krägeloh, Davison, & Elliffe (2005); Boutros, Elliffe, & Davison (2011) |
| `concurrent_chains` | Concurrent-chains hyperbolic-decay prediction | Mazur (2001) |
| `delay_reduction` | Delay-reduction prediction of concurrent-chains choice | Fantino (1969); Squires & Fantino (1971) |
| `killeen_law` | Killeen's mathematical principles of reinforcement | Killeen (1994) |
| `breakpoint` | Progressive-ratio breakpoint detection | Hodos & Kalman (1963); Rickard et al. (2009) |
| `pr_schedule` | Progressive-ratio schedule classification | Hodos (1961); Richardson & Roberts (1996) |
| `demand` | Exponential demand-curve fit with P_max / O_max | Hursh & Silberberg (2008) |
| `unit_price` | Unit-price and cross-price elasticity | Hursh (1980); Hursh & Roma (2013) |
| `cross_elasticity_matrix` | Multi-good cross-elasticity matrix | Hursh & Roma (2013) |
| `discounting` | Delay- and probability-discounting fits; the two criteria for nonsystematic data | Mazur (1987); Rachlin (2006); Rachlin, Raineri, & Cross (1991); Johnson & Bickel (2008) |
| `indifference` | Adjusting indifference point | Mazur (1987) |
| `monetary_choice` | Scoring of the Monetary Choice Questionnaire: k, consistency, and k per reward magnitude | Kaplan et al. (2016); Kirby, Petry, & Bickel (1999) |
| `peak` | Peak-procedure analysis: peak time and peak rate of a rate function; start and stop of a trial by summed areas, three-state MLE, or the highest bin | Roberts (1981); Balcı & Freestone (2020) |
| `scalar_timing` | Scalar-timing summary and scalar-property test | Gibbon (1977) |
| `generalization` | Stimulus generalization gradients, Gaussian and exponential | Guttman & Kalish (1956); Shepard (1987) |
| `stimulus_control` | Discrimination ratio and peak shift | Hanson (1959); Annau & Kamin (1961) |
| `signal_detection` | Signal detection theory (d', c, β, A', B'') and ROC / AUC | Green & Swets (1966); Hautus (1995) |
| `psychometric` | Psychometric-function fit (logit / probit) | Wichmann & Hill (2001) |
| `forgetting` | Forgetting function of delayed matching to sample: log d by retention interval and its exponential fit | White (1985, 2001); Harper & White (1997) |
| `ddm` | EZ-diffusion model parameter recovery | Wagenmakers, van der Maas, & Grasman (2007) |
| `momentum` | Resistance to change / behavioral momentum | Nevin (1992) |
| `survival` | Kaplan-Meier survival / extinction curves | Kaplan & Meier (1958) |
| `extinction_burst` | Extinction-burst detection | Lerman & Iwata (1995) |
| `resurgence` | Resurgence, three-phase target / alternative paradigm | Epstein (1985); Shahan & Sweeney (2011) |
| `laws_of_covariance` | Laws-of-covariance resurgence prediction | Podlesnik & Baum (2024) |
| `renewal` | Renewal classification (ABA / ABC / AAB) | Bouton (2004) |
| `tracking` | Pavlovian conditioned-approach tracking index (sign- vs. goal-tracking) | Flagel et al. (2007); Meyer et al. (2012) |
| `observing` | Observing response and conditioned-reinforcement strength | Wyckoff (1952); Dinsmoor (1983) |
| `rescorla_wagner` | Rescorla-Wagner associative-strength simulation (single and compound CS) and single-CS fit | Rescorla & Wagner (1972) |
| `td_learning` | Tabular TD(0) reinforcement-learning trace | Sutton (1988); Schultz, Dayan, & Montague (1997) |
| `variability` | Operant-variability U-value | Page & Neuringer (1985) |
| `lag_variability` | Lag-N pass rate | Neuringer (2002) |
| `ngram_entropy` | N-gram block / conditional entropy and Markov-order estimation | Towse & Neil (1998) |
| `hmm_segment` | Gaussian hidden Markov model segmentation | Rabiner (1989) |
| `discontinuous_recording` | Partial-interval, whole-interval and momentary time-sampling records of a stream of behavior, with their error against the continuous record | Wirth, Slaven, & Taylor (2014); Brereton, Tuke, & Fernandez (2022) |
| `interobserver_agreement` | Agreement between two observers: total count, exact count per interval, interval-by-interval, occurrence, nonoccurrence, kappa | Hartmann (1977); Reed & Azulay (2011); Hawkins & Dotson (1973); Cohen (1960) |
| `single_case` | Non-overlap effect sizes for single-case designs: NAP, PND, Tau, Tau-U | Parker & Vannest (2009); Scruggs, Mastropieri, & Casto (1987); Parker, Vannest, Davis, & Sauber (2011) |
| `visual_analysis` | Visual-analysis aids for single-case designs: level, trend, variability, immediacy, overlap | Kratochwill et al. (2010) |
| `randomization_test` | Randomization tests for AB, ABA, ABAB, alternating and multiple-baseline designs whose assignment was drawn at random | Bulté & Onghena (2008, 2009); Heyvaert & Onghena (2014); Michiels & Onghena (2019) |
| `clock_drift` | Difference between apparatus time and session time of the responses in an OKL v1 log, and its linear drift (ppm), fitted separately after each restart of the apparatus clock | Riley (2008) |

The table gives the main published model behind each analysis. Each module's docstring has its full reference list, including works not listed here (for example in `irt_spectrum`, `choice`, and the cumulative-record plots).

## References

- Annau, Z., & Kamin, L. J. (1961). The conditioned emotional response as a function of intensity of the US. *Journal of Comparative and Physiological Psychology*, 54(4), 428-432. https://doi.org/10.1037/h0042199
- Bari, A., Theobald, D. E., Caprioli, D., Mar, A. C., Aidoo-Micah, A., Dalley, J. W., & Robbins, T. W. (2010). Serotonin modulates sensitivity to reward and negative feedback in a probabilistic reversal learning task in rats. *Neuropsychopharmacology*, 35(6), 1290-1301. https://doi.org/10.1038/npp.2009.233
- Baum, W. M. (1974). On two types of deviation from the matching law: bias and undermatching. *Journal of the Experimental Analysis of Behavior*, 22(1), 231-242. https://doi.org/10.1901/jeab.1974.22-231
- Baum, W. M., & Grace, R. C. (2020). Matching theory and induction explain operant performance. *Journal of the Experimental Analysis of Behavior*, 113(2), 390-418. https://doi.org/10.1002/jeab.583
- Baum, W. M., & Rachlin, H. C. (1969). Choice as time allocation. *Journal of the Experimental Analysis of Behavior*, 12(6), 861-874. https://doi.org/10.1901/jeab.1969.12-861
- Beale, I. L. (1970). The effects of amount of training per reversal on successive reversals of a color discrimination. *Journal of the Experimental Analysis of Behavior*, 14(3), 345-352. https://doi.org/10.1901/jeab.1970.14-345
- Bouton, M. E. (2004). Context and behavioral processes in extinction. *Learning & Memory*, 11(5), 485-494. https://doi.org/10.1101/lm.78804
- Boutros, N., Elliffe, D., & Davison, M. (2011). Examining the discriminative and strengthening effects of reinforcers in concurrent schedules. *Journal of the Experimental Analysis of Behavior*, 96(2), 227-241. https://doi.org/10.1901/jeab.2011.96-227
- Brereton, J. E., Tuke, J., & Fernandez, E. J. (2022). A simulated comparison of behavioural observation sampling methods. *Scientific Reports*, 12(1), Article 3096. https://doi.org/10.1038/s41598-022-07169-5
- Bulté, I., & Onghena, P. (2008). An R package for single-case randomization tests. *Behavior Research Methods*, 40(2), 467-478. https://doi.org/10.3758/BRM.40.2.467
- Bulté, I., & Onghena, P. (2009). Randomization tests for multiple-baseline designs: An extension of the SCRT-R package. *Behavior Research Methods*, 41(2), 477-485. https://doi.org/10.3758/BRM.41.2.477
- Church, R. M., Meck, W. H., & Gibbon, J. (1994). Application of scalar timing theory to individual trials. *Journal of Experimental Psychology: Animal Behavior Processes*, 20(2), 135-155. https://doi.org/10.1037/0097-7403.20.2.135
- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1), 37-46.
- Dalton, G. L., Wang, N. Y., Phillips, A. G., & Floresco, S. B. (2016). Multifaceted contributions by different regions of the orbitofrontal and medial prefrontal cortex to probabilistic reversal learning. *Journal of Neuroscience*, 36(6), 1996-2006. https://doi.org/10.1523/JNEUROSCI.3366-15.2016
- Dinsmoor, J. A. (1983). Observing and conditioned reinforcement. *Behavioral and Brain Sciences*, 6(4), 693-704. https://doi.org/10.1017/S0140525X00017969
- Epstein, R. (1985). Extinction-induced resurgence: Preliminary investigations and possible applications. *The Psychological Record*, 35(2), 143-153. https://doi.org/10.1007/BF03394918
- Fantino, E. (1969). Choice and rate of reinforcement. *Journal of the Experimental Analysis of Behavior*, 12(5), 723-730. https://doi.org/10.1901/jeab.1969.12-723
- Felton, M., & Lyon, D. O. (1966). The post-reinforcement pause. *Journal of the Experimental Analysis of Behavior*, 9(2), 131-134. https://doi.org/10.1901/jeab.1966.9-131
- Flagel, S. B., Watson, S. J., Robinson, T. E., & Akil, H. (2007). Individual differences in the propensity to approach signals vs goals promote different adaptations in the dopamine system of rats. *Psychopharmacology*, 191(3), 599-607. https://doi.org/10.1007/s00213-006-0535-8
- Gallistel, C. R., Fairhurst, S., & Balsam, P. (2004). The learning curve: Implications of a quantitative analysis. *Proceedings of the National Academy of Sciences*, 101(36), 13124-13131. https://doi.org/10.1073/pnas.0404965101
- Gelman, A., & Hill, J. (2007). *Data analysis using regression and multilevel/hierarchical models*. Cambridge University Press.
- Gibbon, J. (1977). Scalar expectancy theory and Weber's law in animal timing. *Psychological Review*, 84(3), 279-325. https://doi.org/10.1037/0033-295X.84.3.279
- Green, D. M., & Swets, J. A. (1966). *Signal detection theory and psychophysics*. Wiley.
- Guttman, N., & Kalish, H. I. (1956). Discriminability and stimulus generalization. *Journal of Experimental Psychology*, 51(1), 79-88. https://doi.org/10.1037/h0046219
- Hanson, H. M. (1959). Effects of discrimination training on stimulus generalization. *Journal of Experimental Psychology*, 58(5), 321-334. https://doi.org/10.1037/h0042606
- Harper, D. N., & White, K. G. (1997). Retroactive interference and rate of forgetting in delayed matching-to-sample performance. *Animal Learning & Behavior*, 25(2), 158-164. https://doi.org/10.3758/BF03199053
- Hartmann, D. P. (1977). Considerations in the choice of interobserver reliability estimates. *Journal of Applied Behavior Analysis*, 10(1), 103-116. https://doi.org/10.1901/jaba.1977.10-103
- Hautus, M. J. (1995). Corrections for extreme proportions and their biasing effects on estimated values of d'. *Behavior Research Methods, Instruments, & Computers*, 27(1), 46-51. https://doi.org/10.3758/BF03203619
- Hawkins, R. P., & Dotson, V. A. (1973). *Reliability scores that delude: An Alice in Wonderland trip through the misleading characteristics of inter-observer agreement scores in interval recording* (ERIC ED094277). https://files.eric.ed.gov/fulltext/ED094277.pdf
- Herrnstein, R. J. (1970). On the law of effect. *Journal of the Experimental Analysis of Behavior*, 13(2), 243-266. https://doi.org/10.1901/jeab.1970.13-243
- Herrnstein, R. J., & Morse, W. H. (1958). A conjunctive schedule of reinforcement. *Journal of the Experimental Analysis of Behavior*, 1(1), 15-24. https://doi.org/10.1901/jeab.1958.1-15
- Heyvaert, M., & Onghena, P. (2014). Randomization tests for single-case experiments: State of the art, state of the science, and state of the application. *Journal of Contextual Behavioral Science*, 3(1), 51-64. https://doi.org/10.1016/j.jcbs.2013.10.002
- Hodos, W. (1961). Progressive ratio as a measure of reward strength. *Science*, 134(3483), 943-944. https://doi.org/10.1126/science.134.3483.943
- Hodos, W., & Kalman, G. (1963). Effects of increment size and reinforcer volume on progressive ratio performance. *Journal of the Experimental Analysis of Behavior*, 6(3), 387-392. https://doi.org/10.1901/jeab.1963.6-387
- Hursh, S. R. (1980). Economic concepts for the analysis of behavior. *Journal of the Experimental Analysis of Behavior*, 34(2), 219-238. https://doi.org/10.1901/jeab.1980.34-219
- Hursh, S. R., & Roma, P. G. (2013). Behavioral economics and empirical public policy. *Journal of the Experimental Analysis of Behavior*, 99(1), 98-124. https://doi.org/10.1002/jeab.7
- Hursh, S. R., & Silberberg, A. (2008). Economic demand and essential value. *Psychological Review*, 115(1), 186-198. https://doi.org/10.1037/0033-295X.115.1.186
- Johnson, M. W., & Bickel, W. K. (2008). An algorithm for identifying nonsystematic delay-discounting data. *Experimental and Clinical Psychopharmacology*, 16(3), 264-274. https://doi.org/10.1037/1064-1297.16.3.264
- Kaplan, B. A., Amlung, M., Reed, D. D., Jarmolowicz, D. P., McKerchar, T. L., & Lemley, S. M. (2016). Automating scoring of delay discounting for the 21- and 27-item Monetary Choice Questionnaires. *The Behavior Analyst*, 39(2), 293-304. https://doi.org/10.1007/s40614-016-0070-9
- Kaplan, E. L., & Meier, P. (1958). Nonparametric estimation from incomplete observations. *Journal of the American Statistical Association*, 53(282), 457-481. https://doi.org/10.1080/01621459.1958.10501452
- Killeen, P. R. (1994). Mathematical principles of reinforcement. *Behavioral and Brain Sciences*, 17(1), 105-135. https://doi.org/10.1017/S0140525X00033628
- Kirby, K. N., Petry, N. M., & Bickel, W. K. (1999). Heroin addicts have higher discount rates for delayed rewards than non-drug-using controls. *Journal of Experimental Psychology: General*, 128(1), 78-87. https://doi.org/10.1037/0096-3445.128.1.78
- Krägeloh, C. U., Davison, M., & Elliffe, D. M. (2005). Local preference in concurrent schedules: The effects of reinforcer sequences. *Journal of the Experimental Analysis of Behavior*, 84(1), 37-64. https://doi.org/10.1901/jeab.2005.114-04
- Kratochwill, T. R., Hitchcock, J. H., Horner, R. H., Levin, J. R., Odom, S. L., Rindskopf, D. M., & Shadish, W. R. (2010). *Single-case designs technical documentation*. What Works Clearinghouse. https://ies.ed.gov/ncee/wwc/Docs/ReferenceResources/wwc_scd.pdf
- Lerman, D. C., & Iwata, B. A. (1995). Prevalence of the extinction burst and its attenuation during treatment. *Journal of Applied Behavior Analysis*, 28(1), 93-94. https://doi.org/10.1901/jaba.1995.28-93
- Mazur, J. E. (1987). An adjusting procedure for studying delayed reinforcement. In M. L. Commons, J. E. Mazur, J. A. Nevin, & H. Rachlin (Eds.), *Quantitative analyses of behavior, Vol. 5: The effect of delay and of intervening events on reinforcement value* (pp. 55-73). Lawrence Erlbaum Associates.
- Mazur, J. E. (2001). Hyperbolic value addition and general models of animal choice. *Psychological Review*, 108(1), 96-112. https://doi.org/10.1037/0033-295X.108.1.96
- McSweeney, F. K., Roll, J. M., & Cannon, C. B. (1994). The generality of within-session patterns of responding. *Animal Learning & Behavior*, 22(3), 252-266. https://doi.org/10.3758/BF03209833
- Meyer, P. J., Lovic, V., Saunders, B. T., Yager, L. M., Flagel, S. B., Morrow, J. D., & Robinson, T. E. (2012). Quantifying individual variation in the propensity to attribute incentive salience to reward cues. *PLoS ONE*, 7(6), e38987. https://doi.org/10.1371/journal.pone.0038987
- Michiels, B., & Onghena, P. (2019). Randomized single-case AB phase designs: Prospects and pitfalls. *Behavior Research Methods*, 51(6), 2454-2476. https://doi.org/10.3758/s13428-018-1084-x
- Neuringer, A. (2002). Operant variability: Evidence, functions, and theory. *Psychonomic Bulletin & Review*, 9(4), 672-705. https://doi.org/10.3758/BF03196324
- Nevin, J. A. (1992). An integrative model for the study of behavioral momentum. *Journal of the Experimental Analysis of Behavior*, 57(3), 301-316. https://doi.org/10.1901/jeab.1992.57-301
- Page, S., & Neuringer, A. (1985). Variability is an operant. *Journal of Experimental Psychology: Animal Behavior Processes*, 11(3), 429-452. https://doi.org/10.1037/0097-7403.11.3.429
- Parker, R. I., & Vannest, K. J. (2009). An improved effect size for single-case research: Nonoverlap of all pairs. *Behavior Therapy*, 40(4), 357-367. https://doi.org/10.1016/j.beth.2008.10.006
- Parker, R. I., Vannest, K. J., Davis, J. L., & Sauber, S. B. (2011). Combining nonoverlap and trend for single-case research: Tau-U. *Behavior Therapy*, 42(2), 284-299. https://doi.org/10.1016/j.beth.2010.08.006
- Podlesnik, C. A., & Baum, W. M. (2024). Understanding resurgence and other emergent activity with the laws of allocation, induction, and covariance. *Journal of the Experimental Analysis of Behavior*, 122(3), 375-391. https://doi.org/10.1002/jeab.4212
- Rabiner, L. R. (1989). A tutorial on hidden Markov models and selected applications in speech recognition. *Proceedings of the IEEE*, 77(2), 257-286. https://doi.org/10.1109/5.18626
- Rachlin, H. (2006). Notes on discounting. *Journal of the Experimental Analysis of Behavior*, 85(3), 425-435. https://doi.org/10.1901/jeab.2006.85-05
- Rachlin, H., Raineri, A., & Cross, D. (1991). Subjective probability and delay. *Journal of the Experimental Analysis of Behavior*, 55(2), 233-244. https://doi.org/10.1901/jeab.1991.55-233
- Reed, D. D., & Azulay, R. L. (2011). A Microsoft Excel 2010 based tool for calculating interobserver agreement. *Behavior Analysis in Practice*, 4(2), 45-52. https://doi.org/10.1007/BF03391783
- Rescorla, R. A., & Wagner, A. R. (1972). A theory of Pavlovian conditioning: Variations in the effectiveness of reinforcement and nonreinforcement. In A. H. Black & W. F. Prokasy (Eds.), *Classical conditioning II: Current research and theory* (pp. 64-99). Appleton-Century-Crofts.
- Richardson, N. R., & Roberts, D. C. S. (1996). Progressive ratio schedules in drug self-administration studies in rats: a method to evaluate reinforcing efficacy. *Journal of Neuroscience Methods*, 66(1), 1-11. https://doi.org/10.1016/0165-0270(95)00153-0
- Rickard, J. F., Body, S., Zhang, Z., Bradshaw, C. M., & Szabadi, E. (2009). Effect of reinforcer magnitude on performance maintained by progressive-ratio schedules. *Journal of the Experimental Analysis of Behavior*, 91(1), 75-87. https://doi.org/10.1901/jeab.2009.91-75
- Riley, W. J. (2008). *Handbook of frequency stability analysis* (NIST Special Publication 1065). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.1065
- Roberts, S. (1981). Isolation of an internal clock. *Journal of Experimental Psychology: Animal Behavior Processes*, 7(3), 242-268. https://doi.org/10.1037/0097-7403.7.3.242
- Schlinger, H. D., Derenne, A., & Baron, A. (2008). What 50 years of research tell us about pausing under ratio schedules of reinforcement. *The Behavior Analyst*, 31(1), 39-60. https://doi.org/10.1007/BF03392160
- Schneider, B. A. (1969). A two-state analysis of fixed-interval responding in the pigeon. *Journal of the Experimental Analysis of Behavior*, 12(5), 677-687. https://doi.org/10.1901/jeab.1969.12-677
- Schultz, W., Dayan, P., & Montague, P. R. (1997). A neural substrate of prediction and reward. *Science*, 275(5306), 1593-1599. https://doi.org/10.1126/science.275.5306.1593
- Scruggs, T. E., Mastropieri, M. A., & Casto, G. (1987). The quantitative synthesis of single-subject research: Methodology and validation. *Remedial and Special Education*, 8(2), 24-33. https://doi.org/10.1177/074193258700800206
- Shahan, T. A., & Sweeney, M. M. (2011). A model of resurgence based on behavioral momentum theory. *Journal of the Experimental Analysis of Behavior*, 95(1), 91-108. https://doi.org/10.1901/jeab.2011.95-91
- Shepard, R. N. (1987). Toward a universal law of generalization for psychological science. *Science*, 237(4820), 1317-1323. https://doi.org/10.1126/science.3629243
- Shull, R. L. (1991). Mathematical description of operant behavior: An introduction. In I. H. Iversen & K. A. Lattal (Eds.), *Experimental analysis of behavior* (Vol. 2, pp. 243-282). Elsevier.
- Shull, R. L., Gaynor, S. T., & Grimes, J. A. (2001). Response rate viewed as engagement bouts: effects of relative reinforcement and schedule type. *Journal of the Experimental Analysis of Behavior*, 75(3), 247-274. https://doi.org/10.1901/jeab.2001.75-247
- Squires, N., & Fantino, E. (1971). A model for choice in simple concurrent and concurrent-chains schedules. *Journal of the Experimental Analysis of Behavior*, 15(1), 27-38. https://doi.org/10.1901/jeab.1971.15-27
- Stubbs, D. A., & Pliskoff, S. S. (1969). Concurrent responding with fixed relative rate of reinforcement. *Journal of the Experimental Analysis of Behavior*, 12(6), 887-895. https://doi.org/10.1901/jeab.1969.12-887
- Sutton, R. S. (1988). Learning to predict by the methods of temporal differences. *Machine Learning*, 3(1), 9-44. https://doi.org/10.1007/BF00115009
- Towse, J. N., & Neil, D. (1998). Analyzing human random generation behavior: A review of methods used and a computer program for describing performance. *Behavior Research Methods, Instruments, & Computers*, 30(4), 583-591. https://doi.org/10.3758/BF03209475
- Verharen, J. P. H., den Ouden, H. E. M., Adan, R. A. H., & Vanderschuren, L. J. M. J. (2020). Modulation of value-based decision making behavior by subregions of the rat prefrontal cortex. *Psychopharmacology*, 237(5), 1267-1280. https://doi.org/10.1007/s00213-020-05454-7
- Wagenmakers, E.-J., van der Maas, H. L. J., & Grasman, R. P. P. P. (2007). An EZ-diffusion model for response time and accuracy. *Psychonomic Bulletin & Review*, 14(1), 3-22. https://doi.org/10.3758/BF03194023
- White, K. G. (1985). Characteristics of forgetting functions in delayed matching to sample. *Journal of the Experimental Analysis of Behavior*, 44(1), 15-34. https://doi.org/10.1901/jeab.1985.44-15
- White, K. G. (2001). Forgetting functions. *Animal Learning & Behavior*, 29(3), 193-207. https://doi.org/10.3758/BF03192887
- Wichmann, F. A., & Hill, N. J. (2001). The psychometric function: I. Fitting, sampling, and goodness of fit. *Perception & Psychophysics*, 63(8), 1293-1313. https://doi.org/10.3758/BF03194544
- Wirth, O., Slaven, J., & Taylor, M. A. (2014). Interval sampling methods and measurement error: A computer simulation. *Journal of Applied Behavior Analysis*, 47(1), 83-100. https://doi.org/10.1002/jaba.93
- Wyckoff, L. B. (1952). The role of observing responses in discrimination learning. Part I. *Psychological Review*, 59(6), 431-442. https://doi.org/10.1037/h0053932
