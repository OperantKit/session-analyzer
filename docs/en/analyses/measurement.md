# Measurement

[← Catalog index](index.md) · [日本語版](../../ja/analyses/measurement.md)

How the way behavior is recorded changes the number that comes out: the
same stream of behavior, scored by interval methods and compared with the
continuous record.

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
