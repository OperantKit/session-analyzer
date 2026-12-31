"""Tests for the drift between the apparatus clock and session time."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from session_analyzer.analytics.clock_drift import (
    ClockDriftResult,
    analyze_clock_drift,
    clock_drift_from_okl,
)
from tests.conftest import write_okl_log


def _response(timestamp: float, device_time: float | None, rid: int = 1) -> dict[str, Any]:
    return {"type": "response", "timestamp": timestamp, "id": rid, "device_time": device_time}


def _drifting_log(path: Path, *, ppm: float, offset: float, start: float = 0.0) -> None:
    """Write 200 responses, 3 s apart, whose apparatus clock runs ``ppm`` fast."""
    session_times = [3.0 * i for i in range(200)]
    write_okl_log(
        path,
        [
            _response(start + t, offset + t * (1.0 + ppm * 1e-6), i)
            for i, t in enumerate(session_times)
        ],
        session_start=start,
    )


@pytest.mark.unit
def test_log_without_device_time_gives_an_empty_result(tmp_path: Path) -> None:
    log = tmp_path / "no_device_time.txt"
    write_okl_log(
        log,
        [{"type": "response", "timestamp": float(i), "id": i} for i in range(1, 6)],
    )

    result = clock_drift_from_okl(log)

    assert result == ClockDriftResult(
        n=0,
        n_missing=5,
        min_difference=None,
        max_difference=None,
        median_difference=None,
        drift_ppm=None,
        intercept=None,
    )


@pytest.mark.unit
def test_recovers_a_100_ppm_drift(tmp_path: Path) -> None:
    log = tmp_path / "drift.txt"
    _drifting_log(log, ppm=100.0, offset=0.25)

    result = clock_drift_from_okl(log)

    assert result.n == 200
    assert result.n_missing == 0
    assert result.drift_ppm == pytest.approx(100.0, abs=1.0)
    assert result.intercept == pytest.approx(0.25, abs=1e-6)


@pytest.mark.unit
def test_a_slow_apparatus_clock_has_a_negative_drift(tmp_path: Path) -> None:
    log = tmp_path / "slow.txt"
    _drifting_log(log, ppm=-100.0, offset=0.0)

    assert clock_drift_from_okl(log).drift_ppm == pytest.approx(-100.0, abs=1.0)


@pytest.mark.unit
def test_large_clock_origin_keeps_the_drift_and_gives_the_intercept_at_session_start(
    tmp_path: Path,
) -> None:
    log = tmp_path / "monotonic.txt"
    start = 720_484.0
    _drifting_log(log, ppm=100.0, offset=0.25, start=start)

    result = clock_drift_from_okl(log)

    assert result.drift_ppm == pytest.approx(100.0, abs=1.0)
    # Extrapolated to timestamp 0 the line would be off by start * 1e-4 = 72 s.
    assert result.intercept == pytest.approx(0.25 - start, abs=1e-6)


@pytest.mark.unit
def test_difference_summary_and_missing_count_by_hand(tmp_path: Path) -> None:
    log = tmp_path / "mixed.txt"
    write_okl_log(
        log,
        [
            _response(1.0, 1.5, 1),
            _response(2.0, None, 2),
            _response(3.0, 3.25, 3),
            _response(4.0, 5.0, 4),
            _response(5.0, None, 5),
        ],
    )

    result = clock_drift_from_okl(log)

    assert (result.n, result.n_missing) == (3, 2)
    assert result.min_difference == pytest.approx(0.25)
    assert result.max_difference == pytest.approx(1.0)
    assert result.median_difference == pytest.approx(0.5)


@pytest.mark.unit
def test_only_response_lines_are_used(tmp_path: Path) -> None:
    log = tmp_path / "other_types.txt"
    write_okl_log(
        log,
        [
            _response(1.0, 1.0, 1),
            {"type": "apparatus_disconnected", "timestamp": 2.0, "device_time": 99.0},
            _response(3.0, 3.0, 2),
        ],
    )

    result = clock_drift_from_okl(log)

    assert (result.n, result.n_missing) == (2, 0)
    assert result.drift_ppm == pytest.approx(0.0)


@pytest.mark.unit
def test_empty_file_gives_an_empty_result(tmp_path: Path) -> None:
    log = tmp_path / "empty.txt"
    log.write_text("", encoding="utf-8")

    result = clock_drift_from_okl(log)

    assert (result.n, result.n_missing, result.drift_ppm) == (0, 0, None)


@pytest.mark.unit
def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        clock_drift_from_okl(tmp_path / "absent.txt")


@pytest.mark.unit
@pytest.mark.parametrize(
    ("timestamps", "device_times"),
    [([5.0], [5.5]), ([5.0, 5.0], [5.5, 5.7])],
    ids=["one point", "no spread in session time"],
)
def test_no_line_is_fitted_without_two_distinct_times(
    timestamps: list[float], device_times: list[float]
) -> None:
    result = analyze_clock_drift(timestamps, device_times)

    assert result.n == len(timestamps)
    assert result.median_difference is not None
    assert result.drift_ppm is None
    assert result.intercept is None


@pytest.mark.unit
def test_mismatched_lengths_raise() -> None:
    with pytest.raises(ValueError, match="same length"):
        analyze_clock_drift([1.0, 2.0], [1.0])


@pytest.mark.unit
@pytest.mark.parametrize("bad", [math.nan, math.inf])
def test_non_finite_times_raise(bad: float) -> None:
    with pytest.raises(ValueError, match="finite"):
        analyze_clock_drift([1.0, 2.0], [1.0, bad])
    with pytest.raises(ValueError, match="finite"):
        analyze_clock_drift([bad, 2.0], [1.0, 2.0])
    with pytest.raises(ValueError, match="finite"):
        analyze_clock_drift([1.0, 2.0], [1.0, 2.0], origin=bad)


@pytest.mark.unit
@pytest.mark.reference(
    module="clock_drift",
    verdict="definition",
    source="Riley (2008), NIST SP 1065, section 5.18: least squares fit to phase data",
)
def test_slope_and_intercept_equal_the_least_squares_line() -> None:
    rng = np.random.default_rng(20)
    timestamps = np.sort(rng.uniform(0.0, 1800.0, size=300))
    noise = rng.normal(0.0, 0.002, size=300)
    device_times = timestamps * (1.0 + 35e-6) - 4.0 + noise

    result = analyze_clock_drift(timestamps.tolist(), device_times.tolist())

    # Normal equations of x(t) = a + b t.
    x = device_times - timestamps
    n = timestamps.size
    sum_t, sum_x = timestamps.sum(), x.sum()
    b = (n * (timestamps * x).sum() - sum_t * sum_x) / (n * (timestamps**2).sum() - sum_t**2)
    a = (sum_x - b * sum_t) / n
    assert result.drift_ppm == pytest.approx(b * 1e6, rel=1e-6)
    assert result.intercept == pytest.approx(a, abs=1e-9)


@pytest.mark.unit
def test_line_equals_the_handbook_example_fit() -> None:
    # NBS data set of Riley (2008), Tables 29 and 30: nine values at t = 1..9 with
    # printed linear slope -10.20000 and intercept 839.8889. The handbook fits them
    # as frequency data; here they only check the least squares arithmetic, in
    # milliseconds so that the clock they make never goes back.
    values = [892.0, 809.0, 823.0, 798.0, 671.0, 644.0, 883.0, 903.0, 677.0]
    timestamps = [float(i) for i in range(1, 10)]

    device_times = [t + v * 1e-3 for t, v in zip(timestamps, values, strict=True)]

    result = analyze_clock_drift(timestamps, device_times)

    assert result.drift_ppm == pytest.approx(-10.20000 * 1e3, rel=1e-6)
    assert result.intercept == pytest.approx(839.8889e-3, abs=5e-8)


def _restarted(*, ppm: float = -40.0) -> tuple[list[float], list[float]]:
    """Responses every second for 300 s; the apparatus clock restarts at 100 s and 200 s."""
    timestamps = [float(i) for i in range(300)]
    return timestamps, [0.5 + (i % 100) * (1.0 + ppm * 1e-6) for i in range(300)]


@pytest.mark.unit
def test_each_run_of_the_apparatus_clock_gets_its_own_line() -> None:
    timestamps, device_times = _restarted()

    result = analyze_clock_drift(timestamps, device_times)

    assert [s.n for s in result.segments] == [100, 100, 100]
    for segment in result.segments:
        assert segment.drift_ppm == pytest.approx(-40.0, abs=0.01)
        assert segment.segments == ()
    # One line over the restarts has no meaning, nor has one summary.
    assert result.n == 300
    assert result.drift_ppm is None
    assert result.intercept is None
    assert result.min_difference is None
    assert result.max_difference is None
    assert result.median_difference is None


@pytest.mark.unit
def test_a_log_whose_apparatus_restarted_is_split(tmp_path: Path) -> None:
    log = tmp_path / "restarted.txt"
    timestamps, device_times = _restarted()
    pairs = zip(timestamps, device_times, strict=True)
    events = [_response(t, d, i) for i, (t, d) in enumerate(pairs)]
    write_okl_log(log, [*events, _response(301.0, None, 300)])

    result = clock_drift_from_okl(log)

    assert (result.n, result.n_missing) == (300, 1)
    assert [s.n for s in result.segments] == [100, 100, 100]


@pytest.mark.unit
def test_a_clock_that_never_goes_back_has_no_segments() -> None:
    result = analyze_clock_drift([0.0, 1.0, 2.0], [5.0, 6.0, 7.0])

    assert result.segments == ()
    assert result.drift_ppm == pytest.approx(0.0, abs=1e-6)


@pytest.mark.unit
def test_responses_recorded_out_of_order_are_not_a_restart() -> None:
    # The third response was stamped 0.9 s before the second but recorded after it;
    # the clock passes 12.0 again 0.1 s of session time later, sooner than a clock
    # that had really gone back 0.9 s could.
    result = analyze_clock_drift([1.0, 2.0, 2.1, 2.2, 3.0], [11.0, 12.0, 11.1, 12.2, 13.0])

    assert result.segments == ()
    assert result.drift_ppm is not None


@pytest.mark.unit
def test_a_single_response_after_a_restart_has_no_line() -> None:
    result = analyze_clock_drift([0.0, 1.0, 2.0, 3.0], [600.0, 601.0, 602.0, 0.5])

    assert [s.n for s in result.segments] == [3, 1]
    assert result.segments[0].drift_ppm == pytest.approx(0.0, abs=1e-6)
    assert result.segments[1].drift_ppm is None
