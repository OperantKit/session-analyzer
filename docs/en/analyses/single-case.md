# Single-case designs

[← Catalog index](index.md) · [日本語版](../../ja/analyses/single-case.md)

Measures and tests for designs in which one participant is observed under each condition.

## Level, trend, and overlap

For reversal, multiple-baseline, and alternating-treatments designs, give one value per session labelled with its phase. `visual_analysis` returns what visual inspection rests on: for each phase the level (mean, median), trend (least-squares slope; session numbers start at 0 in each phase), and variability; for each pair of adjacent phases the change in level and trend, immediacy (first three points of the later phase minus the last three of the earlier one), and overlap. The definitions follow the What Works Clearinghouse single-case design standards (Kratochwill et al., 2010). `nonoverlap` adds NAP, PND, Tau, and Tau-U.

```python
from session_analyzer.analytics import SingleCaseSeries, nonoverlap, visual_analysis
from session_analyzer.visualizer import render_single_case_plot

case = SingleCaseSeries(
    values=(10, 12, 11, 13, 14, 20, 22, 21, 25, 24, 26),
    phases=("A",) * 5 + ("B",) * 6,
    name="Case 1",
)
va = visual_analysis(case)
print([(p.label, round(p.mean, 1), round(p.slope, 2)) for p in va.phases])
# [('A', 12.0, 0.9), ('B', 23.0, 1.14)]
print(round(va.contrasts[0].immediacy, 2), va.contrasts[0].overlap)  # 8.33 0.0
print(round(nonoverlap(case).nap, 3))  # 1.0
render_single_case_plot(case, "case1.png")
```

Phases are contiguous runs, so a reversal labelled `A, A, B, B, A, A, B, B` gives four phases and three contrasts. For alternating treatments pass `by="label"`. Several series are drawn as stacked panels sharing the session axis (multiple baseline), as in this figure drawn from synthetic data in [`single_case_multiple_baseline.csv`](../../examples/single_case_multiple_baseline.csv):

![Multiple-baseline graph with phase-change lines, level (dotted) and trend (dashed) lines](../../assets/figures/single_case.png)

When the sessions at which the condition changed were drawn at random, `phase_randomization_test` gives the p value of a randomization test for AB, ABA and ABAB designs. `alternating_randomization_test` and `multiple_baseline_randomization_test` do the same for a randomly drawn sequence of conditions and for randomly drawn start points of several series. If nothing was drawn at random, pass `randomized=False`: it then returns a descriptive proportion and no p value ([details](#randomization-test-for-phase-designs--randomizationtest)).

These are aids to visual inspection; deciding whether an effect was demonstrated is left to the analyst.

- Kratochwill, T. R., Hitchcock, J. H., Horner, R. H., Levin, J. R., Odom, S. L., Rindskopf, D. M., & Shadish, W. R. (2010). *Single-case designs technical documentation*. What Works Clearinghouse. https://ies.ed.gov/ncee/wwc/Docs/ReferenceResources/wwc_scd.pdf

---

### Randomization test for phase designs — `RandomizationTest`

- **Theme** — In a randomized AB, ABA or ABAB design, the sessions at which the condition changes are drawn at random from a set of admissible assignments. `phase_randomization_test` computes the statistic for every assignment of that set, with the values kept in their order, and reports how many are at least as large as the observed one.
- **Equation** — `p = #{assignments with statistic >= observed} / #{assignments}`. The observed assignment is one of them, so `p` is never 0.
- **Set of assignments** — Give the one the change was drawn from; there is no default. An observed design that is not in the set raises `ValueError`.

| Argument | Set | Size for `N` sessions |
|---|---|---|
| `min_phase_length=n` | every phase has at least `n` sessions | AB: `N − 2n + 1`; ABAB: `C(N − 4n + 3, 3)` |
| `start_points=(...)` | B begins at one of the listed sessions, counted from 1 (AB only) | length of the list |

- **Statistic** — `"phase_means"` (default) is the mean of the B phase means minus the mean of the A phase means. The articles use the difference of the sums for ABAB, which is twice this value and gives the same p. `"pooled_means"` averages all B sessions and all A sessions; when phases differ in length it can give another p. With `improvement="decrease"` the sign is reversed. `two_sided=True` uses the absolute value.
- **Exhaustive or sampled** — Up to `max_exhaustive` (50,000) assignments are all evaluated. A larger set is sampled: the observed assignment plus `n_samples − 1` random ones, with a fixed `seed`. `exhaustive` and `n_evaluated` in the result say which was done.
- **Smallest possible p** — `result.smallest_p` is `1 / n_evaluated`. A design with fewer than 20 assignments cannot reach .05 whatever the data; check this before the experiment.
- **Example** — made-up data, ABAB, a behavior that should decrease:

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

- **Output** — `RandomizationTest(observed=4.67, reference_proportion=0.0061, p_value=0.0061, n_assignments=165, n_evaluated=165, exhaustive=True, seed=None, scheme='min_phase_length', statistic='phase_means', two_sided=False, randomized=True)`
- **References**
  - Bulté, I., & Onghena, P. (2008). An R package for single-case randomization tests. *Behavior Research Methods*, 40(2), 467-478. <https://doi.org/10.3758/BRM.40.2.467>
  - Bulté, I., & Onghena, P. (2009). Randomization tests for multiple-baseline designs: An extension of the SCRT-R package. *Behavior Research Methods*, 41(2), 477-485. <https://doi.org/10.3758/BRM.41.2.477>
  - Heyvaert, M., & Onghena, P. (2014). Randomization tests for single-case experiments: State of the art, state of the science, and state of the application. *Journal of Contextual Behavioral Science*, 3(1), 51-64. <https://doi.org/10.1016/j.jcbs.2013.10.002>
  - Michiels, B., & Onghena, P. (2019). Randomized single-case AB phase designs: Prospects and pitfalls. *Behavior Research Methods*, 51(6), 2454-2476. <https://doi.org/10.3758/s13428-018-1084-x>
  - Tanious, R., & Onghena, P. (2019). Randomized single-case experimental designs in healthcare research: What, why, and how? *Healthcare*, 7(4), 143. <https://doi.org/10.3390/healthcare7040143>

### Randomization test for alternating designs — `RandomizationTest`

- **Theme** — In an alternating (alternation) design the condition of each session is drawn at random. `alternating_randomization_test` keeps the values in their order and computes the statistic for every sequence of conditions that could have been drawn.
- **Set of sequences** — `scheme` names it; there is no default. The numbers of A and B sessions are those observed.

| `scheme` | Set | Size | 3 A and 3 B |
|---|---|---|---|
| `"complete"` | every order of the sessions | `C(N_A + N_B, N_A)` | 20 |
| `"blocks"` | sessions 1-2, 3-4, ... are pairs with one session of each condition; the order within a pair is drawn | `2^(N / 2)` | 8 |
| `"restricted"` | the orders of `"complete"` with at most `max_consecutive` sessions of one condition in a row | counted by the function | 14 for `max_consecutive=2` |

- **Statistic** — Mean of all B sessions minus mean of all A sessions, with the sign and `two_sided` as above.
- **Labels** — `a` and `b` are required. Which condition comes first is a result of the draw, so the first session cannot tell which one is A.
- **Example** — made-up data:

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

- **Output** — `RandomizationTest(observed=3.2, reference_proportion=0.0119, p_value=0.0119, n_assignments=84, n_evaluated=84, exhaustive=True, seed=None, scheme='restricted', statistic='pooled_means', two_sided=False, randomized=True)`
- **References**
  - Heyvaert, M., & Onghena, P. (2014). Randomization tests for single-case experiments: State of the art, state of the science, and state of the application. *Journal of Contextual Behavioral Science*, 3(1), 51-64. <https://doi.org/10.1016/j.jcbs.2013.10.002>

### Randomization test for multiple-baseline designs — `RandomizationTest`

- **Theme** — Several AB series (participants, behaviors or settings) receive the intervention at staggered sessions. `multiple_baseline_randomization_test` compares the observed start points with all the others that could have been drawn.
- **Set of assignments** — `scheme` says what was drawn; there is no default. `m` is the number of series, and `k_1, ..., k_m` are the lengths of the lists in `start_points`.

| `scheme` | Drawn | `start_points` | Size |
|---|---|---|---|
| `"wampold_worsham"` | which series gets which of the fixed start points | not accepted | `m!` |
| `"marascuilo_busk"` | the start of each series, independently, from its own list | one list per series | `k_1 × ... × k_m` |
| `"koehler_levin"` | a start from the list of each place, and which series gets which place | the list of the place each series was assigned to | `m! × k_1 × ... × k_m` |

- **Statistic** — Mean over the series of (mean of B − mean of A), each in the direction of its own `improvement`. `two_sided=True` takes the absolute value of that mean, so changes in opposite directions cancel (the statistic `|A-B|` of SCRT averages the absolute values instead).
- **Equal lengths** — `"wampold_worsham"` and `"koehler_levin"` move a start point from one series to another, so all series need the same number of sessions.
- **Lists that share a session** — With `"koehler_levin"`, an assignment that can be drawn in several ways counts that many times, as in the example of Bulté and Onghena (2009). Use lists without a common session if the starts must be staggered.
- **Example** — made-up data, three participants:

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

- **Output** — `RandomizationTest(observed=4.47, reference_proportion=0.0208, p_value=0.0208, n_assignments=48, n_evaluated=48, exhaustive=True, seed=None, scheme='koehler_levin', statistic='mean_of_series_differences', two_sided=False, randomized=True)`
- **Checked against** — The number of assignments and the statistic equal printed examples. No printed p value could be reproduced exactly: the one of Bulté and Onghena (2009) comes from 1,000 random assignments, and those of Yamada (1999) do not follow from the data printed there. The p values equal those of the R programs SCRT and scan for the same data.
- **References**
  - Bulté, I., & Onghena, P. (2009). Randomization tests for multiple-baseline designs: An extension of the SCRT-R package. *Behavior Research Methods*, 41(2), 477-485. <https://doi.org/10.3758/BRM.41.2.477>
  - Yamada, T. (1999). Introduction of randomization tests as methods for analyzing single-case data. *Japanese Journal of Behavior Analysis*, 13(1), 44-58. <https://doi.org/10.24456/jjba.13.1_44> (in Japanese)

### Data that were not randomized

The p value has a meaning only when the assignment (the sessions at which the
condition changed, the sequence of conditions, or the start points) was
actually drawn at random from the set you pass. If the intervention began
because the baseline looked stable, or on a date fixed for
other reasons, pass `randomized=False`. Then `p_value` is `None`, and
`reference_proportion` describes where the observed change stands among the
other possible assignments. Do not report it as a p value (Bulté & Onghena,
2009). The functions cannot tell from the data whether a draw took place, so
`randomized` has no default.

With `phase_randomization_test`, you can wait for a stable baseline and still randomize: decide in advance to
draw the start from the sessions that follow stability, and pass those
sessions as `start_points` (Heyvaert & Onghena, 2014).

#### How often data without an effect look like an effect

Simulated AB data with no intervention effect: 25 sessions, at least 3 per
phase (20 possible starts, sessions 4 to 23), 4,000 series per row. The noise is
a stationary first-order autoregressive process with variance 1, and the trend
is given in standard deviations per session, toward improvement. The cells are
the proportion of series whose `reference_proportion` is .05 or less.

| Autocorrelation | Trend | Start drawn at random | Fixed at session 4 | Fixed at session 13 | Fixed at session 23 |
|---|---|---|---|---|---|
| 0 | 0 | .046 | .161 | .022 | .163 |
| 0 | 0.1 | .046 | .166 | .023 | .163 |
| 0.3 | 0 | .053 | .170 | .028 | .167 |
| 0.3 | 0.1 | .049 | .174 | .026 | .174 |
| 0.6 | 0 | .047 | .169 | .024 | .173 |
| 0.6 | 0.1 | .051 | .178 | .028 | .186 |
| 0.9 | 0 | .051 | .204 | .026 | .195 |
| 0.9 | 0.1 | .056 | .196 | .028 | .204 |

- **Start drawn at random** — the rate agrees with .05 within the error of the simulation (three standard errors are .010). Without ties, exactly one of the 20 starts has the largest statistic, whatever the series, so a random draw picks it with probability 1/20. This is the false-alarm rate only. It does not say how often a real effect is found.
- **Start fixed** — the same calculation gives about .16 to .20 when the start is at either end of the range and .02 to .03 in the middle. The proportion is not a p value in either case, and the error can go in both directions.
- **Number of assignments** — with `N` assignments and no ties, the rate for a random start is `floor(.05 × N) / N`. It is 5% here because `N` is 20. With 21 it is 4.8%, and below 20 it is 0.

The same series give these effect sizes: the median, with the 5th and 95th
percentiles in parentheses. `tau_u` uses its default `method`. No cut-off for a
"large" value is applied, because this package cites none.

| Autocorrelation | Trend | `nap`, random start | `nap`, start at session 13 | `tau_u`, random start | `tau_u`, start at session 13 |
|---|---|---|---|---|---|
| 0 | 0 | 0.50 (0.27, 0.74) | 0.50 (0.31, 0.69) | 0.00 (−0.53, 0.54) | 0.00 (−0.41, 0.42) |
| 0 | 0.1 | 0.80 (0.62, 0.94) | 0.80 (0.65, 0.93) | 0.43 (−0.59, 0.83) | 0.50 (0.17, 0.81) |
| 0.3 | 0 | 0.50 (0.22, 0.79) | 0.50 (0.26, 0.76) | 0.00 (−0.68, 0.67) | 0.00 (−0.54, 0.54) |
| 0.3 | 0.1 | 0.81 (0.56, 0.97) | 0.81 (0.60, 0.96) | 0.43 (−0.67, 0.89) | 0.50 (0.06, 0.86) |
| 0.6 | 0 | 0.50 (0.13, 0.87) | 0.51 (0.15, 0.84) | 0.00 (−0.84, 0.83) | 0.00 (−0.72, 0.68) |
| 0.6 | 0.1 | 0.83 (0.51, 0.99) | 0.83 (0.53, 0.98) | 0.44 (−0.74, 0.96) | 0.53 (−0.06, 0.94) |
| 0.9 | 0 | 0.50 (0.03, 0.97) | 0.51 (0.04, 0.97) | 0.00 (−1.00, 1.00) | 0.03 (−0.90, 0.91) |
| 0.9 | 0.1 | 0.90 (0.37, 1.00) | 0.92 (0.40, 1.00) | 0.50 (−1.01, 1.00) | 0.62 (−0.29, 1.00) |

Without an effect or a trend, `nap` is centered on 0.5 and `tau_u` on 0, and
both spread out as the autocorrelation grows. With a trend, `nap` is centered on
0.80 to 0.92 although the intervention did nothing. `tau_u` subtracts the
baseline trend, but its median stays at 0.43 to 0.62.

`tests/test_randomization_test_error_rates.py` generates the data and checks both
tables.
