"""Tests for peak-procedure analysis."""

from __future__ import annotations

import math

import numpy as np
import pytest

from session_analyzer.analytics.peak import (
    PeakRateFunctionMetrics,
    PeakTrialBinnedMetrics,
    PeakTrialLHLMetrics,
    PeakTrialMLEMetrics,
    analyze_peak_rate_function,
    analyze_peak_trial_binned,
    analyze_peak_trial_lhl,
    analyze_peak_trial_mle,
)


@pytest.mark.unit
def test_binned_returns_none_for_no_responses() -> None:
    assert analyze_peak_trial_binned([], trial_duration=60.0) is None


@pytest.mark.unit
def test_binned_recovers_peak_from_gaussian_responses() -> None:
    rng = np.random.default_rng(7)
    # Responses concentrated around t=30 (simulate FI 30 peak trial).
    times = np.sort(
        np.clip(rng.normal(loc=30.0, scale=5.0, size=400), 0.0, 120.0)
    )

    result = analyze_peak_trial_binned(
        times.tolist(), trial_duration=120.0, bin_width=2.0
    )
    assert isinstance(result, PeakTrialBinnedMetrics)
    assert result.peak_time == pytest.approx(30.0, abs=2.0)
    assert result.start_time < result.peak_time < result.stop_time
    assert result.middle_time == pytest.approx(30.0, abs=3.0)
    assert result.n_responses == len(times)


@pytest.mark.unit
def test_binned_rejects_non_positive_trial_duration() -> None:
    with pytest.raises(ValueError, match="trial_duration"):
        analyze_peak_trial_binned([1.0], trial_duration=0.0)


@pytest.mark.unit
def test_binned_rejects_non_positive_bin_width() -> None:
    with pytest.raises(ValueError, match="bin_width"):
        analyze_peak_trial_binned([1.0], trial_duration=10.0, bin_width=0.0)


@pytest.mark.unit
def test_binned_rejects_out_of_range_response() -> None:
    with pytest.raises(ValueError, match="within"):
        analyze_peak_trial_binned([150.0], trial_duration=60.0)


@pytest.mark.unit
def test_mle_returns_none_for_too_few_responses() -> None:
    assert analyze_peak_trial_mle([], trial_duration=60.0) is None
    assert analyze_peak_trial_mle([15.0], trial_duration=60.0) is None


@pytest.mark.unit
def test_mle_recovers_start_stop_from_three_rate_mixture() -> None:
    rng = np.random.default_rng(11)
    T = 120.0
    # Low rate 0.02/s on [0,20) and (60,120]; high rate 1.0/s on [20,60].
    low_1 = rng.uniform(0.0, 20.0, size=rng.poisson(0.02 * 20.0))
    mid = rng.uniform(20.0, 60.0, size=rng.poisson(1.0 * 40.0))
    low_2 = rng.uniform(60.0, 120.0, size=rng.poisson(0.02 * 60.0))
    times = np.sort(np.concatenate([low_1, mid, low_2]))

    result = analyze_peak_trial_mle(times.tolist(), trial_duration=T)
    assert isinstance(result, PeakTrialMLEMetrics)
    assert result.start_time == pytest.approx(20.0, abs=3.0)
    assert result.stop_time == pytest.approx(60.0, abs=3.0)
    assert result.high_rate > result.low_rate
    assert result.middle_time == pytest.approx(
        (result.start_time + result.stop_time) / 2.0
    )


@pytest.mark.unit
def test_mle_rejects_out_of_range_response() -> None:
    with pytest.raises(ValueError, match="within"):
        analyze_peak_trial_mle([-1.0, 5.0], trial_duration=10.0)


# ---------------------------------------------------------------------------
# Recovery of a known low-high-low trial (property check)
# ---------------------------------------------------------------------------
#
# Church, Meck, & Gibbon (1994) report individual-trial start and stop
# times; the text of the article was not retrieved, so no value of it is
# checked. The trial below has 1 resp/s on [0, 20) and [40, 60] and
# 5 resp/s on [20, 40), placed evenly within each 1-s bin.


def _low_high_low() -> list[float]:
    times: list[float] = []
    for second in range(60):
        if 20 <= second < 40:
            times += [second + 0.1 + 0.2 * k for k in range(5)]
        else:
            times.append(second + 0.5)
    return times


@pytest.mark.unit
def test_binned_analysis_recovers_known_states() -> None:
    m = analyze_peak_trial_binned(_low_high_low(), 60.0, bin_width=1.0)
    assert m is not None
    assert m.peak_rate == pytest.approx(5.0)
    assert m.start_time == pytest.approx(20.0)
    assert m.stop_time == pytest.approx(40.0)
    assert m.middle_time == pytest.approx(30.0)
    assert m.spread == pytest.approx(20.0)


@pytest.mark.unit
def test_mle_recovers_known_states_within_one_irt() -> None:
    m = analyze_peak_trial_mle(_low_high_low(), 60.0)
    assert m is not None
    assert 19.5 <= m.start_time <= 20.1
    assert 39.9 <= m.stop_time <= 40.5
    assert m.high_rate == pytest.approx(5.0, rel=0.05)
    assert m.low_rate == pytest.approx(1.0, rel=0.05)


# ---------------------------------------------------------------------------
# Peak time and peak rate of a rate function (Roberts, 1981)
# ---------------------------------------------------------------------------
#
# Sixteen 5-s bins over 0-80 s with 60 s spent in each bin, so that a count
# is a rate in responses per minute. The bins centered at 17.5 and 22.5 s
# have 20 and 30 responses per minute, as in the worked example of the
# article (peak time 19.5 s, peak rate 24 per minute). The remaining rates
# are made up so that the median settles at 19.5 s:
#   first median over 0-80:   total 610, half 305 = 14 * 15 + 20 * 4.75
#                             -> 15 + 4.75 = 19.75
#   then over 0-39.5: 19.625, over 0-39.25: 19.5625, over 0-39.125: 19.53125
# Each step halves the distance to 19.5; the last one is within 0.05 s.

_ROBERTS_COUNTS = [14, 14, 14, 20, 30, 10, 10, 10] + [0] * 8
_MINUTE_PER_BIN = [60.0] * 16


@pytest.mark.unit
@pytest.mark.reference(
    module="peak",
    verdict="definition",
    source="Roberts (1981)",
)
def test_rate_function_gives_the_peak_rate_of_the_roberts_1981_example() -> None:
    m = analyze_peak_rate_function(
        _ROBERTS_COUNTS, _MINUTE_PER_BIN, recording_range=80.0, tolerance=1e-9
    )
    assert isinstance(m, PeakRateFunctionMetrics)
    assert m.bin_width == pytest.approx(5.0)
    assert m.peak_time == pytest.approx(19.5)
    assert m.peak_rate * 60.0 == pytest.approx(24.0)


@pytest.mark.unit
def test_rate_function_stops_when_two_medians_are_within_the_tolerance() -> None:
    m = analyze_peak_rate_function(_ROBERTS_COUNTS, _MINUTE_PER_BIN, recording_range=80.0)
    assert m is not None
    assert m.n_medians == 4
    assert m.peak_time == pytest.approx(19.53125)
    assert (m.interval_start, m.interval_end) == pytest.approx((0.0, 39.125))


@pytest.mark.unit
@pytest.mark.parametrize(
    ("first_median", "interval"),
    [(30.0, (0.0, 60.0)), (50.0, (20.0, 80.0))],
)
def test_rate_function_centers_the_interval_on_the_first_median(
    first_median: float, interval: tuple[float, float]
) -> None:
    # Equal counts in the two 5-s bins on both sides of the first median.
    counts = [0] * 16
    left = int(first_median // 5) - 1
    counts[left] = counts[left + 1] = 10
    # A tolerance as wide as the range stops at the second median.
    m = analyze_peak_rate_function(
        counts, [1.0] * 16, recording_range=80.0, tolerance=80.0
    )
    assert m is not None
    assert m.n_medians == 2
    assert m.peak_time == pytest.approx(first_median)
    assert (m.interval_start, m.interval_end) == pytest.approx(interval)


@pytest.mark.unit
def test_rate_function_scales_with_the_recording_range() -> None:
    short = analyze_peak_rate_function(
        _ROBERTS_COUNTS, _MINUTE_PER_BIN, recording_range=80.0, tolerance=0.05
    )
    long = analyze_peak_rate_function(
        _ROBERTS_COUNTS, _MINUTE_PER_BIN, recording_range=240.0, tolerance=0.15
    )
    assert short is not None and long is not None
    assert long.peak_time == pytest.approx(3.0 * short.peak_time)
    assert long.peak_rate == pytest.approx(short.peak_rate)


@pytest.mark.unit
def test_rate_function_mirrored_in_time_mirrors_the_peak_time() -> None:
    m = analyze_peak_rate_function(
        _ROBERTS_COUNTS[::-1], _MINUTE_PER_BIN, recording_range=80.0, tolerance=1e-9
    )
    assert m is not None
    assert m.peak_time == pytest.approx(80.0 - 19.5)
    assert m.peak_rate * 60.0 == pytest.approx(24.0)


@pytest.mark.unit
def test_rate_function_divides_counts_by_the_time_spent_in_each_bin() -> None:
    # Doubling both the count and the time of a bin leaves its rate unchanged.
    counts = [2.0 * c if i < 4 else float(c) for i, c in enumerate(_ROBERTS_COUNTS)]
    times = [120.0 if i < 4 else 60.0 for i in range(16)]
    m = analyze_peak_rate_function(counts, times, recording_range=80.0, tolerance=1e-9)
    assert m is not None
    assert m.peak_time == pytest.approx(19.5)
    assert m.peak_rate * 60.0 == pytest.approx(24.0)


@pytest.mark.unit
def test_rate_function_median_inside_an_empty_stretch_is_its_midpoint() -> None:
    m = analyze_peak_rate_function([0, 5, 0, 5, 0], [1.0] * 5, recording_range=50.0)
    assert m is not None
    assert m.peak_time == pytest.approx(25.0)
    assert m.peak_rate == pytest.approx(0.0)


@pytest.mark.unit
def test_rate_function_peak_before_the_first_bin_center_uses_that_bin() -> None:
    m = analyze_peak_rate_function([8, 0, 0, 0], [2.0] * 4, recording_range=40.0)
    assert m is not None
    assert m.peak_time <= 5.0
    assert m.peak_rate == pytest.approx(4.0)


@pytest.mark.unit
def test_rate_function_stops_at_a_difference_equal_to_the_tolerance() -> None:
    # Bins of 2.5 s. First median 12 (half of 26 = 5 + 10 * 0.8); over 0-24 the
    # total is 25.6, half 12.8, median 10 + 2.5 * 0.78 = 11.95.
    counts = [0, 1, 0, 4, 10, 0, 10, 0, 0, 1, 0, 0, 0, 0, 0, 0]
    m = analyze_peak_rate_function(counts, [60.0] * 16, recording_range=40.0)
    assert m is not None
    assert m.n_medians == 2
    assert m.peak_time == pytest.approx(11.95)


@pytest.mark.unit
def test_rate_function_returns_none_without_responses() -> None:
    assert analyze_peak_rate_function([0, 0], [1.0, 1.0], recording_range=10.0) is None


@pytest.mark.unit
@pytest.mark.parametrize(
    ("counts", "times", "kwargs", "match"),
    [
        ([1, 2, 3], [1.0, 1.0], {"recording_range": 10.0}, "same length"),
        ([1], [1.0], {"recording_range": 10.0}, "two bins"),
        ([1, -1], [1.0, 1.0], {"recording_range": 10.0}, "counts"),
        ([1, math.nan], [1.0, 1.0], {"recording_range": 10.0}, "counts"),
        ([1, 2], [1.0, 0.0], {"recording_range": 10.0}, "time_in_bin"),
        ([1, 2], [1.0, 1.0], {"recording_range": 0.0}, "recording_range"),
        ([1, 2], [1.0, 1.0], {"recording_range": 10.0, "tolerance": 0.0}, "tolerance"),
    ],
)
def test_rate_function_rejects_invalid_input(
    counts: list[float], times: list[float], kwargs: dict[str, float], match: str
) -> None:
    with pytest.raises(ValueError, match=match):
        analyze_peak_rate_function(counts, times, **kwargs)


# ---------------------------------------------------------------------------
# Start and stop of one trial by the summed areas (Balcı & Freestone, 2020)
# ---------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.reference(
    module="peak",
    verdict="definition",
    source="Balcı & Freestone (2020)",
)
def test_lhl_maximizes_the_summed_areas_by_hand() -> None:
    # r = 7 / 10. With start 4 and stop 6: r1 = 2/4, r2 = 4/2, r3 = 1/4, and
    # 4 (0.7 - 0.5) + 2 (2 - 0.7) + 4 (0.7 - 0.25) = 0.8 + 2.6 + 1.8 = 5.2.
    # The next best pairs, 1-6 and 4-9, give 3.0.
    m = analyze_peak_trial_lhl([1.0, 4.0, 4.5, 5.0, 5.5, 6.0, 9.0], 10.0)
    assert isinstance(m, PeakTrialLHLMetrics)
    assert (m.start_time, m.stop_time) == (4.0, 6.0)
    assert m.area == pytest.approx(5.2)
    assert m.first_low_rate == pytest.approx(0.5)
    assert m.high_rate == pytest.approx(2.0)
    assert m.second_low_rate == pytest.approx(0.25)
    assert m.spread == pytest.approx(2.0)
    assert m.middle_time == pytest.approx(5.0)
    assert m.n_responses == 7


@pytest.mark.unit
def test_lhl_equals_an_exhaustive_search_of_the_formula() -> None:
    rng = np.random.default_rng(20)
    for _ in range(20):
        times = np.sort(
            np.concatenate(
                [rng.uniform(0.0, 90.0, 5), rng.normal(30.0, 6.0, 25).clip(1.0, 89.0)]
            )
        )
        r = times.size / 90.0
        best = max(
            (
                a * (r - np.sum(times <= a) / a)
                + (b - a) * (np.sum((times > a) & (times <= b)) / (b - a) - r)
                + (90.0 - b) * (r - np.sum(times > b) / (90.0 - b)),
                a,
                b,
            )
            for a in times[:-1]
            for b in times[1:]
            if a < b
        )
        m = analyze_peak_trial_lhl(times.tolist(), 90.0)
        assert m is not None
        assert m.area == pytest.approx(best[0])
        assert (m.start_time, m.stop_time) == (best[1], best[2])


@pytest.mark.unit
@pytest.mark.reference(
    module="peak",
    verdict="not-retrieved",
    source="Church, Meck & Gibbon (1994)",
)
def test_lhl_recovers_known_states_within_one_irt() -> None:
    m = analyze_peak_trial_lhl(_low_high_low(), 60.0)
    assert m is not None
    assert 19.5 <= m.start_time <= 20.1
    assert 39.9 <= m.stop_time <= 40.5
    assert m.high_rate == pytest.approx(5.0, rel=0.05)
    assert m.first_low_rate == pytest.approx(1.0, rel=0.05)
    assert m.second_low_rate == pytest.approx(1.0, rel=0.05)


@pytest.mark.unit
def test_lhl_response_at_zero_counts_against_a_start_at_zero() -> None:
    # Start 0, stop 1: -1 + 1 (2 - 0.4) + 9 (0.4 - 1/9) = -1 + 1.6 + 2.6 = 3.2.
    m = analyze_peak_trial_lhl([0.0, 0.5, 1.0, 8.0], 10.0)
    assert m is not None
    assert (m.start_time, m.stop_time) == (0.0, 1.0)
    assert m.area == pytest.approx(3.2)
    assert math.isnan(m.first_low_rate)


@pytest.mark.unit
def test_lhl_does_not_jump_when_a_response_moves_from_zero() -> None:
    rest = [1.0, 4.5, 9.25, 9.5]
    at_zero = analyze_peak_trial_lhl([0.0, *rest], 10.0)
    after_zero = analyze_peak_trial_lhl([1e-6, *rest], 10.0)
    assert at_zero is not None and after_zero is not None
    assert (at_zero.start_time, at_zero.stop_time) == (9.25, 9.5)
    assert (after_zero.start_time, after_zero.stop_time) == (9.25, 9.5)
    assert at_zero.area == pytest.approx(1.75)


@pytest.mark.unit
def test_lhl_stop_at_the_end_of_the_trial_has_no_second_low_rate() -> None:
    m = analyze_peak_trial_lhl([5.0, 9.0, 9.5, 10.0], 10.0)
    assert m is not None
    assert m.stop_time == 10.0
    assert math.isnan(m.second_low_rate)


@pytest.mark.unit
def test_lhl_ties_go_to_the_earliest_stop_then_the_earliest_start() -> None:
    # Evenly spaced responses: every pair has area 0.
    m = analyze_peak_trial_lhl([0.2, 0.4, 0.6, 0.8], 0.8)
    assert m is not None
    assert m.area == pytest.approx(0.0, abs=1e-12)
    assert (m.start_time, m.stop_time) == (0.2, 0.4)


@pytest.mark.unit
def test_lhl_returns_none_without_two_distinct_response_times() -> None:
    assert analyze_peak_trial_lhl([], 60.0) is None
    assert analyze_peak_trial_lhl([15.0], 60.0) is None
    assert analyze_peak_trial_lhl([15.0, 15.0], 60.0) is None


@pytest.mark.unit
def test_lhl_rejects_out_of_range_response() -> None:
    with pytest.raises(ValueError, match="within"):
        analyze_peak_trial_lhl([1.0, 11.0], 10.0)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("times", "duration"), [([1.0, math.nan, 3.0], 10.0), ([1.0, 3.0], math.inf)]
)
def test_lhl_rejects_non_finite_input(times: list[float], duration: float) -> None:
    with pytest.raises(ValueError, match="finite"):
        analyze_peak_trial_lhl(times, duration)
