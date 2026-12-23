# Single-case designs

[← Catalog index](index.md) · [日本語版](../../ja/analyses/single-case.md)

Tests for designs in which one participant is observed under each
condition. Level, trend, overlap and the non-overlap effect sizes
(`visual_analysis`, `nonoverlap`) are shown in the
[README](../../../README.md#single-case-designs).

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

#### Data whose start was not randomized

The p value has a meaning only when the sessions at which the condition
changed were actually drawn at random from the set you pass. If the
intervention began because the baseline looked stable, or on a date fixed for
other reasons, pass `randomized=False`. Then `p_value` is `None`, and
`reference_proportion` describes where the observed change stands among the
other possible start points. Do not report it as a p value (Bulté & Onghena,
2009). The function cannot tell from the data whether a draw took place, so
`randomized` has no default.

You can wait for a stable baseline and still randomize: decide in advance to
draw the start from the sessions that follow stability, and pass those
sessions as `start_points` (Heyvaert & Onghena, 2014).
