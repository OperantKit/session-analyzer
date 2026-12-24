"""Forgetting functions of delayed matching to sample."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.optimize import curve_fit

from session_analyzer.analytics import analyze_forgetting, fit_forgetting_function

# White (1985), Table 1: correct choices out of 160 after each sample, by delay (s).
WHITE_DELAYS = [0.5, 2.0, 4.0, 8.0, 20.0]
WHITE_TRIALS = 160
WHITE_TABLE_1 = {
    "A-T1": ([154, 152, 118, 124, 93], [152, 136, 116, 96, 83]),
    "A-T2": ([144, 132, 136, 121, 88], [142, 146, 135, 117, 90]),
    "A-T3": ([145, 141, 126, 122, 98], [148, 133, 134, 104, 99]),
    "A-T4": ([159, 153, 147, 136, 112], [156, 148, 149, 129, 123]),
    "A-T5": ([157, 146, 142, 120, 89], [157, 145, 131, 127, 100]),
    "B-T1": ([159, 155, 138, 137, 95], [153, 148, 138, 114, 93]),
    "B-T2": ([146, 149, 147, 129, 97], [150, 144, 153, 131, 94]),
    "B-T3": ([158, 150, 146, 129, 116], [154, 147, 140, 112, 105]),
    "B-T4": ([159, 157, 150, 151, 116], [159, 157, 148, 124, 130]),
    "B-T5": ([160, 159, 149, 145, 92], [158, 157, 151, 120, 105]),
}
# White (1985), Table 2: log d0, b, VAC, MS.
WHITE_TABLE_2 = {
    "A-T1": (1.509, 0.233, 0.953, 0.010),
    "A-T2": (1.014, 0.097, 0.985, 0.001),
    "A-T3": (1.039, 0.113, 0.962, 0.003),
    "A-T4": (1.781, 0.110, 0.873, 0.031),
    "A-T5": (1.734, 0.185, 0.932, 0.018),
    "B-T1": (1.859, 0.172, 0.971, 0.009),
    "B-T2": (1.262, 0.076, 0.863, 0.020),
    "B-T3": (1.645, 0.138, 0.912, 0.019),
    "B-T4": (2.162, 0.111, 0.902, 0.035),
    "B-T5": (2.637, 0.170, 0.971, 0.012),
}


def _trials(
    delays: list[float], counts: tuple[list[int], list[int]], n: int
) -> tuple[list[float], list[bool], list[str]]:
    """Expand correct counts per sample into one entry per trial."""
    intervals: list[float] = []
    correct: list[bool] = []
    samples: list[str] = []
    for sample, per_delay in zip(("S1", "S2"), counts, strict=True):
        for delay, c in zip(delays, per_delay, strict=True):
            intervals += [delay] * n
            correct += [True] * c + [False] * (n - c)
            samples += [sample] * n
    return intervals, correct, samples


@pytest.mark.unit
@pytest.mark.reference(module="forgetting", verdict="published", source="White (1985)")
@pytest.mark.parametrize("bird", sorted(set(WHITE_TABLE_1) - {"B-T5"}))
def test_reproduces_white_1985_table_2(bird: str) -> None:
    intervals, correct, samples = _trials(WHITE_DELAYS, WHITE_TABLE_1[bird], WHITE_TRIALS)
    result = analyze_forgetting(intervals, correct, samples=samples)
    log_d0, b, vac, ms = WHITE_TABLE_2[bird]
    assert result.fit.log_d0 == pytest.approx(log_d0, abs=0.0015)
    assert result.fit.b == pytest.approx(b, abs=0.0015)
    assert result.fit.r_squared == pytest.approx(vac, abs=0.0015)
    assert result.fit.rss / result.fit.n == pytest.approx(ms, abs=0.0011)


@pytest.mark.unit
def test_white_1985_bird_without_errors_is_reproduced_when_that_delay_is_left_out() -> None:
    # B-T5 made no error after one sample at 0.5 s, so log d does not exist there.
    counts = WHITE_TABLE_1["B-T5"]
    with pytest.raises(ValueError, match=r"0\.5"):
        intervals, correct, samples = _trials(WHITE_DELAYS, counts, WHITE_TRIALS)
        analyze_forgetting(intervals, correct, samples=samples)

    rest = (counts[0][1:], counts[1][1:])
    intervals, correct, samples = _trials(WHITE_DELAYS[1:], rest, WHITE_TRIALS)
    fit = analyze_forgetting(intervals, correct, samples=samples).fit
    log_d0, b, vac, ms = WHITE_TABLE_2["B-T5"]
    assert fit.log_d0 == pytest.approx(log_d0, abs=0.0015)
    assert fit.b == pytest.approx(b, abs=0.0015)
    assert fit.r_squared == pytest.approx(vac, abs=0.0015)
    assert fit.rss / fit.n == pytest.approx(ms, abs=0.0011)


@pytest.mark.unit
def test_points_by_hand_with_samples() -> None:
    # 1 s: 9/1 and 9/1 -> log d = 0.5 log10(81) = log10(9).
    # 5 s: 8/2 and 5/5 -> log d = 0.5 log10(4) = log10(2); 13 of 20 correct.
    intervals, correct, samples = _trials([1.0, 5.0], ([9, 8], [9, 5]), 10)
    first, second = analyze_forgetting(intervals, correct, samples=samples).points
    assert (first.retention_interval, first.n_correct, first.n_trials) == (1.0, 18, 20)
    assert first.proportion_correct == pytest.approx(0.9)
    assert first.log_d == pytest.approx(math.log10(9.0))
    assert (second.retention_interval, second.n_correct, second.n_trials) == (5.0, 13, 20)
    assert second.proportion_correct == pytest.approx(0.65)
    assert second.log_d == pytest.approx(math.log10(2.0))


@pytest.mark.unit
def test_two_levels_by_hand() -> None:
    # log d falls from log10(9) at 1 s to log10(2) at 5 s:
    # b = ln(log10 9 / log10 2) / 4 and log d0 = log10(9) exp(b).
    intervals, correct, samples = _trials([1.0, 5.0], ([9, 8], [9, 5]), 10)
    fit = analyze_forgetting(intervals, correct, samples=samples).fit
    b = math.log(math.log10(9.0) / math.log10(2.0)) / 4.0
    assert fit.b == pytest.approx(b, rel=1e-6)
    assert fit.log_d0 == pytest.approx(math.log10(9.0) * math.exp(b), rel=1e-6)
    assert fit.n == 2


@pytest.mark.unit
def test_without_samples_log_d_is_the_logit_of_the_proportion_correct() -> None:
    intervals, correct, samples = _trials([1.0, 5.0], ([9, 8], [9, 5]), 10)
    pooled = analyze_forgetting(intervals, correct).points
    assert pooled[0].log_d == pytest.approx(math.log10(18 / 2))
    assert pooled[1].log_d == pytest.approx(math.log10(13 / 7))
    # Equal accuracy after both samples: the two measures agree. Unequal: they do not.
    split = analyze_forgetting(intervals, correct, samples=samples).points
    assert pooled[0].log_d == pytest.approx(split[0].log_d)
    assert pooled[1].log_d < split[1].log_d


@pytest.mark.unit
def test_order_of_trials_does_not_matter() -> None:
    intervals, correct, samples = _trials(WHITE_DELAYS, WHITE_TABLE_1["A-T1"], WHITE_TRIALS)
    order = np.random.default_rng(1).permutation(len(correct))
    shuffled = analyze_forgetting(
        [intervals[i] for i in order],
        [correct[i] for i in order],
        samples=[samples[i] for i in order],
    )
    assert shuffled == analyze_forgetting(intervals, correct, samples=samples)


@pytest.mark.unit
def test_correction_is_added_to_every_count() -> None:
    intervals, correct, samples = _trials([0.0, 4.0], ([10, 8], [9, 7]), 10)
    points = analyze_forgetting(intervals, correct, samples=samples, correction=0.5).points
    assert points[0].log_d == pytest.approx(0.5 * math.log10((10.5 / 0.5) * (9.5 / 1.5)))
    assert points[1].log_d == pytest.approx(0.5 * math.log10((8.5 / 2.5) * (7.5 / 3.5)))
    assert points[0].proportion_correct == pytest.approx(0.95)  # counts stay as observed


@pytest.mark.unit
@pytest.mark.parametrize(("log_d0", "b"), [(1.4, 0.14), (2.5, 3.0), (0.8, 0.001), (-0.5, 0.2)])
def test_recovers_known_parameters(log_d0: float, b: float) -> None:
    t = np.array([0.0, 0.5, 2.0, 8.0, 30.0])
    fit = fit_forgetting_function(t, log_d0 * np.exp(-b * t))
    assert fit.log_d0 == pytest.approx(log_d0, rel=1e-5)
    assert fit.b == pytest.approx(b, rel=1e-4)
    assert fit.r_squared == pytest.approx(1.0)


@pytest.mark.unit
def test_improving_accuracy_gives_a_negative_b() -> None:
    t = np.array([1.0, 2.0, 4.0])
    assert fit_forgetting_function(t, 0.5 * np.exp(0.1 * t)).b == pytest.approx(-0.1, rel=1e-5)


@pytest.mark.unit
def test_never_worse_than_scipy_curve_fit_on_noisy_data() -> None:
    rng = np.random.default_rng(821)
    t = np.array([0.5, 2.0, 4.0, 8.0, 20.0])
    for _ in range(50):
        y = rng.uniform(0.8, 2.5) * np.exp(-rng.uniform(0.02, 0.5) * t) + rng.normal(0, 0.05, 5)
        popt, _ = curve_fit(lambda x, a, b: a * np.exp(-b * x), t, y, p0=[1.5, 0.1], maxfev=20_000)
        rss = float(np.sum((y - popt[0] * np.exp(-popt[1] * t)) ** 2))
        assert fit_forgetting_function(t, y).rss <= rss * (1 + 1e-6) + 1e-12


@pytest.mark.unit
def test_time_unit_only_rescales_b() -> None:
    t = np.array([0.5, 2.0, 4.0, 8.0, 20.0])
    y = [1.34, 1.02, 0.43, 0.36, 0.09]
    seconds, millis = fit_forgetting_function(t, y), fit_forgetting_function(t * 1000, y)
    assert millis.log_d0 == pytest.approx(seconds.log_d0, rel=1e-5)
    assert millis.b * 1000 == pytest.approx(seconds.b, rel=1e-5)


@pytest.mark.unit
def test_constant_discriminability_has_no_forgetting_and_no_r_squared() -> None:
    fit = fit_forgetting_function([1.0, 2.0, 4.0], [0.7, 0.7, 0.7])
    assert fit.b == pytest.approx(0.0, abs=1e-9)
    assert fit.log_d0 == pytest.approx(0.7)
    assert math.isnan(fit.r_squared)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("t", "y", "message"),
    [
        ([2.0, 2.0, 2.0], [1.0, 0.9, 1.1], "at least 2 different"),
        ([], [], "at least 2 different"),
        ([1.0, 2.0], [1.0], "same length"),
        ([-1.0, 2.0], [1.0, 0.5], "non-negative"),
        ([1.0, math.nan], [1.0, 0.5], "finite"),
        ([1.0, 2.0], [math.inf, 0.5], "finite"),
        ([0.0, 2.0, 4.0], [0.0, 0.0, 0.0], "not determined"),
        # Everything is lost before the second level: any large b fits equally well.
        ([0.0, 2.0, 4.0], [1.5, 0.0, 0.0], "not determined"),
        ([0.5, 2.0, 4.0], [1.5, -0.1, 0.0], "not determined"),
        # The mirror image: only the last level differs from zero.
        ([0.0, 2.0, 4.0], [0.0, 0.0, 1.5], "not determined"),
    ],
)
def test_fit_rejects_input_that_does_not_determine_the_parameters(
    t: list[float], y: list[float], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        fit_forgetting_function(t, y)


@pytest.mark.unit
def test_one_retention_interval_is_rejected() -> None:
    with pytest.raises(ValueError, match="at least 2 different"):
        analyze_forgetting([2.0] * 4, [True, False, True, True])


@pytest.mark.unit
@pytest.mark.parametrize("outcome", [True, False])
@pytest.mark.parametrize("correction", [0.0, 0.5])
def test_all_correct_or_all_wrong_is_rejected_with_any_correction(
    outcome: bool, correction: float
) -> None:
    with pytest.raises(ValueError, match="every trial"):
        analyze_forgetting([0.0, 0.0, 4.0, 4.0], [outcome] * 4, correction=correction)


@pytest.mark.unit
def test_zero_errors_at_one_interval_names_it_and_the_ways_out() -> None:
    with pytest.raises(ValueError, match=r"3\.0.*correction"):
        analyze_forgetting([3.0, 3.0, 6.0, 6.0], [True, True, True, False])


@pytest.mark.unit
@pytest.mark.parametrize(
    ("intervals", "correct", "samples", "correction", "message"),
    [
        ([1.0, 2.0], [True], None, 0.0, "same length"),
        ([1.0, 2.0], [True, False], ["a"], 0.0, "same length"),
        ([], [], None, 0.0, "no trials"),
        ([1.0, 2.0], [True, 2], None, 0.0, "True or False"),
        ([1.0, 2.0], [True, False], ["a", "a"], 0.0, "exactly 2"),
        ([1.0, 1.0, 2.0], [True, False, True], ["a", "b", "a"], 0.5, "both samples"),
        ([1.0, 2.0], [True, False], None, -0.5, "correction"),
        ([1.0, 2.0], [True, False], None, math.nan, "correction"),
        ([-1.0, 2.0], [True, False], None, 0.5, "non-negative"),
        ([math.nan, 2.0], [True, False], None, 0.5, "finite"),
    ],
)
def test_malformed_trials_are_rejected(
    intervals: list[float],
    correct: list[bool],
    samples: list[str] | None,
    correction: float,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        analyze_forgetting(intervals, correct, samples=samples, correction=correction)


@pytest.mark.unit
def test_column_vectors_are_rejected() -> None:
    # A column would be broadcast against the other input and give wrong counts.
    t = np.array([0.0] * 4 + [4.0] * 4)
    correct = np.array([1, 1, 1, 0, 1, 1, 0, 0])
    with pytest.raises(ValueError, match="one-dimensional"):
        analyze_forgetting(t[:, None], correct)
    with pytest.raises(ValueError, match="one-dimensional"):
        analyze_forgetting(t, correct[:, None])
    with pytest.raises(ValueError, match="one-dimensional"):
        fit_forgetting_function([[0.0], [1.0]], [[1.0], [0.5]])


@pytest.mark.unit
def test_integer_outcomes_equal_booleans() -> None:
    t = np.array([0.0] * 6 + [4.0] * 6)
    correct = np.array([1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 0])
    assert analyze_forgetting(t, correct) == analyze_forgetting(list(t), correct.astype(bool))


@pytest.mark.unit
def test_steep_forgetting_is_determined() -> None:
    fit = fit_forgetting_function([0.0, 1.0, 2.0], 2.0 * np.exp(-11.0 * np.arange(3)))
    assert fit.b == pytest.approx(11.0, rel=1e-3)


@pytest.mark.unit
def test_log_d0_beyond_the_float_range_is_named_as_such() -> None:
    with pytest.raises(ValueError, match="too large to represent"):
        fit_forgetting_function([1e6, 1e6 + 1, 1e6 + 2], [1.0, 0.5, 0.25])
