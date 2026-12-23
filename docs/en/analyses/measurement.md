# Measurement

[← Catalog index](index.md) · [日本語版](../../ja/analyses/measurement.md)

How the way behavior is recorded changes the number that comes out: the
same stream of behavior, scored by interval methods and compared with the
continuous record; and how far two observers of the same session agree.

---

### Discontinuous recording — `IntervalRecord`

- **Theme** — An observer who cannot time every occurrence divides the observation into equal intervals and scores each one. `record_intervals` takes the onset and offset of every event and returns the scores of three methods, with the error of each against the continuous record.
- **Rules** — For the interval from `a` to `b` and an event from `s` to `e`:

| Method | Scored when | Condition | Direction of the error |
|---|---|---|---|
| Partial-interval recording (`partial`) | the behavior occurs in any portion of the interval | `s < b` and `e > a` | never below the true proportion |
| Whole-interval recording (`whole`) | the behavior occurs throughout the interval | `s <= a` and `e >= b` | never above the true proportion |
| Momentary time sampling (`momentary`) | the behavior is occurring when the interval ends | `s < b <= e` | either way |

- **Equations** — `true_proportion = Σ (e − s) / observation_time`; `error = scored intervals / all intervals − true_proportion` (positive = overestimate); `relative_error = error / true_proportion` (`None` when the true proportion is 0); `count_error = scored intervals − event_count`
- **Input** — Times are seconds from the start of the observation. Events that touch count as one stretch for whole-interval recording and as separate events in `event_count`. An instantaneous response (`s == e`) scores `partial` only. An event that runs past the end is cut there. Overlapping events, and an observation that is not a whole number of intervals, raise `ValueError`.
- **Output** — `record_intervals([(2, 5), (14, 31), (44, 47)], observation_time=60, interval_length=10)` returns `IntervalRecord(partial=(True, True, True, True, True, False), whole=(False, False, True, False, False, False), momentary=(False, True, True, False, False, False), interval_length=10.0, observation_time=60.0, event_count=3, true_proportion=0.383)`; its errors are 0.45 (`partial`), −0.217 (`whole`) and −0.05 (`momentary`)
- **References** — Wirth, O., Slaven, J., & Taylor, M. A. (2014). Interval sampling methods and measurement error: A computer simulation. *J. Appl. Behav. Anal.*, 47(1), 83-100. <https://doi.org/10.1002/jaba.93> — Brereton, J. E., Tuke, J., & Fernandez, E. J. (2022). A simulated comparison of behavioural observation sampling methods. *Scientific Reports*, 12(1), Article 3096. <https://doi.org/10.1038/s41598-022-07169-5>

### Interobserver agreement — `float`

- **Theme** — Two observers record the same session independently; the indices say how closely the two records agree. Each function takes one value per interval from each observer and returns one number.
- **Equations** — Sort the intervals into *both* (both observers scored an occurrence), *neither* (both scored a nonoccurrence) and *disagree*:

| Function | Input per interval | Equation | Raises `ValueError` when |
|---|---|---|---|
| `total_count_agreement` | count | `smaller total / larger total` | both totals are 0 |
| `exact_count_agreement` | count | `intervals with the same count / all intervals` | — |
| `interval_agreement` | occurrence | `(both + neither) / all intervals` | — |
| `occurrence_agreement` | occurrence | `both / (both + disagree)` | neither observer scored an occurrence |
| `nonoccurrence_agreement` | occurrence | `neither / (neither + disagree)` | neither observer scored a nonoccurrence |
| `cohens_kappa` | occurrence | `(p_o − p_c) / (1 − p_c)` | both observers scored every interval an occurrence, or every interval a nonoccurrence |

- **Kappa** — `p_o` is `interval_agreement`; with `p_a` and `p_b` the proportions of intervals each observer scored as occurrence, `p_c = p_a p_b + (1 − p_a)(1 − p_b)` is the agreement expected if the two records were unrelated.
- **Reading** — Equal totals do not show that the observers recorded the same responses. When both observers score few intervals, `interval_agreement` is high even if they never score the same one, because most intervals are empty for both; `occurrence_agreement` leaves those out. `nonoccurrence_agreement` does the same for behavior that fills most intervals.
- **Input** — Counts are whole numbers of 0 or more; occurrence is `True` / `False` or 1 / 0, such as `IntervalRecord.partial`. Records are compared by position. Every function also raises `ValueError` for records of unequal length, empty records, missing or other values, and containers that do not hold one value per interval in order (a mapping, a set, a two-dimensional array). An undefined index is never returned as 0 or 1.
- **Output** — Proportions from 0 to 1; kappa from −1 to 1. For `a = [1, 1, 0, 0, 0, 0, 1, 0]` and `b = [1, 0, 0, 0, 0, 0, 1, 0]`: `interval_agreement(a, b)` returns 0.875, `occurrence_agreement(a, b)` 0.667, `nonoccurrence_agreement(a, b)` 0.833 and `cohens_kappa(a, b)` 0.714. For the counts `[3, 0, 2]` and `[3, 1, 0]`: `total_count_agreement` returns 0.8 and `exact_count_agreement` 0.333.
- **References** — Hartmann, D. P. (1977). Considerations in the choice of interobserver reliability estimates. *J. Appl. Behav. Anal.*, 10(1), 103-116. <https://doi.org/10.1901/jaba.1977.10-103> — Reed, D. D., & Azulay, R. L. (2011). A Microsoft Excel 2010 based tool for calculating interobserver agreement. *Behav. Anal. Pract.*, 4(2), 45-52. <https://doi.org/10.1007/BF03391783> — Hawkins, R. P., & Dotson, V. A. (1973). *Reliability scores that delude* (ERIC ED094277). <https://files.eric.ed.gov/fulltext/ED094277.pdf> — Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educ. Psychol. Meas.*, 20(1), 37-46.
