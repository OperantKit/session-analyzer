"""Peak-procedure analysis: rate functions over trials and single trials.

The **peak procedure** is an extension of fixed-interval (FI) schedules
in which occasional *peak trials* withhold reinforcement and extend the
trial well beyond the programmed interval. Response rate as a function
of time since trial onset typically shows a break-run-break pattern
peaking near the expected time of reinforcement.

Four analyses are provided. For a rate function pooled over trials:

- :func:`analyze_peak_rate_function` — peak time and peak rate as defined
  by Roberts (1981): the median of the rate function over an interval
  centered on the peak time, found by iteration.

For the response times of one trial:

- :func:`analyze_peak_trial_lhl` — start and stop that maximize the summed
  areas between the rates of the low, high and low segments and the
  overall rate, as given by Balcı and Freestone (2020), who attribute the
  method to Church, Meck, and Gibbon (1994). The text of the 1994 article
  has not been checked.
- :func:`analyze_peak_trial_mle` — start and stop that maximize a Poisson
  likelihood with one high and one low rate. Balcı and Freestone (2020)
  describe likelihood methods as a separate approach from the one above;
  the likelihood here is this module's own formulation.
- :func:`analyze_peak_trial_binned` — the bin with the highest rate and the
  outermost bins at half of it. This is not the peak time of Roberts
  (1981).

References
----------
Balcı, F., & Freestone, D. (2020). The peak interval procedure in
    rodents: A tool for studying the neurobiological basis of interval
    timing and its alterations in models of human disease.
    *Bio-protocol*, *10*(17), e3735.
    https://doi.org/10.21769/BioProtoc.3735

Church, R. M., Meck, W. H., & Gibbon, J. (1994). Application of scalar
    timing theory to individual trials. *Journal of Experimental
    Psychology: Animal Behavior Processes*, *20*(2), 135-155.
    https://doi.org/10.1037/0097-7403.20.2.135

Roberts, S. (1981). Isolation of an internal clock. *Journal of
    Experimental Psychology: Animal Behavior Processes*, *7*(3),
    242-268. https://doi.org/10.1037/0097-7403.7.3.242
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class PeakTrialBinnedMetrics:
    """Highest bin of a trial and the outermost bins at half of it.

    Attributes
    ----------
    peak_time : float
        Center of the bin with the highest response rate, in seconds from
        trial onset.
    peak_rate : float
        Maximum response rate, in responses/second.
    start_time : float
        Left edge of the first bin at or above half of ``peak_rate``.
    stop_time : float
        Right edge of the last bin at or above half of ``peak_rate``.
    spread : float
        ``stop_time - start_time``.
    middle_time : float
        ``(start_time + stop_time) / 2``.
    n_responses : int
        Total responses in the trial.
    bin_width : float
        Bin width used for rate estimation.
    """

    peak_time: float
    peak_rate: float
    start_time: float
    stop_time: float
    spread: float
    middle_time: float
    n_responses: int
    bin_width: float


@dataclass(frozen=True)
class PeakTrialMLEMetrics:
    """Start and stop of a trial from a low-high-low Poisson likelihood.

    Attributes
    ----------
    start_time : float
        Estimated time of transition from low to high rate (``s1``).
    stop_time : float
        Estimated time of transition from high to low rate (``s2``).
    high_rate : float
        MLE response rate during the high-rate (middle) period.
    low_rate : float
        MLE response rate during the two low-rate flanking periods.
    middle_time : float
        ``(start_time + stop_time) / 2``.
    spread : float
        ``stop_time - start_time``.
    n_responses : int
        Total responses in the trial.
    log_likelihood : float
        Maximised log-likelihood of the three-state model.
    """

    start_time: float
    stop_time: float
    high_rate: float
    low_rate: float
    middle_time: float
    spread: float
    n_responses: int
    log_likelihood: float


@dataclass(frozen=True)
class PeakRateFunctionMetrics:
    """Peak time and peak rate of a rate function (Roberts, 1981).

    Attributes
    ----------
    peak_time : float
        Median of the rate function over ``[interval_start, interval_end]``,
        in seconds from trial onset.
    peak_rate : float
        Response rate at ``peak_time``, in responses/second, interpolated
        linearly between the centers of the two nearest bins.
    interval_start, interval_end : float
        Interval over which the last median was computed.
    n_medians : int
        Number of medians computed, the first one over the whole range
        included.
    bin_width : float
        Bin width, in seconds.
    """

    peak_time: float
    peak_rate: float
    interval_start: float
    interval_end: float
    n_medians: int
    bin_width: float


@dataclass(frozen=True)
class PeakTrialLHLMetrics:
    """Start and stop of a trial from the summed areas of three segments.

    Attributes
    ----------
    start_time : float
        End of the first low-rate segment.
    stop_time : float
        End of the high-rate segment.
    high_rate : float
        Response rate after ``start_time`` up to and including
        ``stop_time``.
    first_low_rate : float
        Response rate up to and including ``start_time``; NaN if
        ``start_time`` is 0.
    second_low_rate : float
        Response rate after ``stop_time``; NaN if ``stop_time`` is the end
        of the trial.
    middle_time : float
        ``(start_time + stop_time) / 2``.
    spread : float
        ``stop_time - start_time``.
    n_responses : int
        Total responses in the trial.
    area : float
        The maximized sum, in responses.
    """

    start_time: float
    stop_time: float
    high_rate: float
    first_low_rate: float
    second_low_rate: float
    middle_time: float
    spread: float
    n_responses: int
    area: float


def _validate_trial(response_times: Sequence[float], trial_duration: float) -> np.ndarray:
    if trial_duration <= 0.0:
        raise ValueError(f"trial_duration must be positive, got {trial_duration}")
    arr = np.array(sorted(response_times), dtype=np.float64)
    if arr.size and (arr[0] < 0.0 or arr[-1] > trial_duration):
        raise ValueError(
            "all response times must lie within [0, trial_duration]"
        )
    return arr


def analyze_peak_trial_binned(
    response_times: Sequence[float],
    trial_duration: float,
    *,
    bin_width: float = 1.0,
) -> PeakTrialBinnedMetrics | None:
    """Highest bin of a trial and the outermost bins at half of it.

    Bins response counts with the given ``bin_width``, locates the bin
    with maximum rate, and returns the outer edges of the first and last
    bin at or above half the peak as start and stop times.

    The peak time is the center of the highest bin, not the iterated
    median that Roberts (1981) defines; for that, see
    :func:`analyze_peak_rate_function`.

    Parameters
    ----------
    response_times : sequence of float
        Response times within the trial, in seconds since trial onset.
    trial_duration : float
        Total trial duration, in seconds (strictly positive).
    bin_width : float
        Bin width for rate estimation (default 1 s).

    Returns
    -------
    PeakTrialBinnedMetrics or None
        ``None`` if no responses occurred in the trial.
    """
    if bin_width <= 0.0:
        raise ValueError(f"bin_width must be positive, got {bin_width}")

    times = _validate_trial(response_times, trial_duration)
    if times.size == 0:
        return None

    n_bins = max(int(math.ceil(trial_duration / bin_width)), 1)
    edges = np.arange(n_bins + 1, dtype=np.float64) * bin_width
    counts, _ = np.histogram(times, bins=edges)
    rates = counts / bin_width

    peak_idx = int(np.argmax(rates))
    peak_rate = float(rates[peak_idx])
    peak_time = float(edges[peak_idx] + bin_width / 2.0)

    half = peak_rate / 2.0
    above = np.where(rates >= half)[0]
    if above.size == 0:
        start_time = peak_time
        stop_time = peak_time
    else:
        start_time = float(edges[above[0]])
        stop_time = float(edges[above[-1] + 1])

    return PeakTrialBinnedMetrics(
        peak_time=peak_time,
        peak_rate=peak_rate,
        start_time=start_time,
        stop_time=stop_time,
        spread=stop_time - start_time,
        middle_time=(start_time + stop_time) / 2.0,
        n_responses=int(times.size),
        bin_width=bin_width,
    )


def analyze_peak_trial_mle(
    response_times: Sequence[float],
    trial_duration: float,
) -> PeakTrialMLEMetrics | None:
    """Start and stop that maximize a low-high-low Poisson likelihood.

    Assumes a piecewise-constant Poisson intensity with rate ``lambda_lo``
    on ``[0, s1) U (s2, T]`` and rate ``lambda_hi`` on ``[s1, s2]``.
    Estimates ``(s1, s2)`` by maximizing the profile log-likelihood;
    optimal break points necessarily fall at response times (or trial
    boundaries), so we search that O(n^2) discrete set.

    This is a different criterion from the summed areas of
    :func:`analyze_peak_trial_lhl`, and the two can give different times
    for the same trial.

    Parameters
    ----------
    response_times : sequence of float
        Response times within the trial, in seconds since trial onset.
    trial_duration : float
        Total trial duration, in seconds (strictly positive).

    Returns
    -------
    PeakTrialMLEMetrics or None
        ``None`` if fewer than 2 responses occurred (the model is
        under-identified below that).
    """
    times = _validate_trial(response_times, trial_duration)
    n = times.size
    if n < 2:
        return None

    # Candidate breakpoints: the trial start, each response time, the
    # trial end. Under a Poisson piecewise-constant model, the MLE
    # places s1 and s2 at event boundaries.
    anchors = np.concatenate(([0.0], times, [trial_duration]))
    anchors = np.unique(anchors)

    # Precompute cumulative response count F(t) = #{r_i <= t}.
    sorted_times = times

    def count_in(lo: float, hi: float) -> int:
        # Inclusive on lo, inclusive on hi (events are a measure-zero
        # set; boundary handling does not affect the MLE).
        left = int(np.searchsorted(sorted_times, lo, side="left"))
        right = int(np.searchsorted(sorted_times, hi, side="right"))
        return right - left

    best_ll = -math.inf
    best: tuple[float, float, float, float] | None = None

    for i in range(anchors.size):
        for j in range(i + 1, anchors.size):
            s1, s2 = float(anchors[i]), float(anchors[j])
            mid = s2 - s1
            flank = trial_duration - mid
            if mid <= 0.0 or flank <= 0.0:
                continue
            n_mid = count_in(s1, s2)
            n_flank = n - n_mid
            if n_mid == 0 and n_flank == 0:
                continue
            lam_hi = n_mid / mid if n_mid > 0 else 1e-12
            lam_lo = n_flank / flank if n_flank > 0 else 1e-12
            # Profile log-likelihood dropping constants:
            ll = 0.0
            if n_mid > 0:
                ll += n_mid * math.log(lam_hi) - lam_hi * mid
            else:
                ll -= lam_hi * mid
            if n_flank > 0:
                ll += n_flank * math.log(lam_lo) - lam_lo * flank
            else:
                ll -= lam_lo * flank
            if ll > best_ll:
                best_ll = ll
                best = (s1, s2, lam_hi, lam_lo)

    if best is None:
        return None

    s1, s2, lam_hi, lam_lo = best
    return PeakTrialMLEMetrics(
        start_time=s1,
        stop_time=s2,
        high_rate=lam_hi,
        low_rate=lam_lo,
        middle_time=(s1 + s2) / 2.0,
        spread=s2 - s1,
        n_responses=int(n),
        log_likelihood=float(best_ll),
    )


def _median_time(
    rates: np.ndarray, edges: np.ndarray, low: float, high: float
) -> float:
    """Time that halves the area of a stepwise rate function on [low, high]."""
    area = np.concatenate(([0.0], np.cumsum(rates * np.diff(edges))))
    half = float(np.interp(low, edges, area) + np.interp(high, edges, area)) / 2.0
    # Empty bins make the area flat; a median inside such a stretch is not
    # unique, and the middle of the stretch is taken.
    slack = 1e-12 * float(area[-1])
    first = int(np.searchsorted(area, half - slack, side="left"))
    last = int(np.searchsorted(area, half + slack, side="right")) - 1
    if first <= last:
        return float(edges[first] + edges[last]) / 2.0
    return float(edges[last] + (half - area[last]) / rates[last])


def analyze_peak_rate_function(
    counts: Sequence[float],
    time_in_bin: Sequence[float],
    recording_range: float,
    *,
    tolerance: float = 0.05,
) -> PeakRateFunctionMetrics | None:
    """Peak time and peak rate of a rate function (Roberts, 1981).

    The rate in each bin is the number of responses divided by the time
    spent in the bin. The peak time is the median of this function over an
    interval centered on the peak time, assuming a constant rate within
    each bin. The centering is iterative: the first median ``x`` is taken
    over the whole recording range ``[0, T]``; the next one over
    ``[0, 2x]`` if ``x < T / 2`` and over ``[2x - T, T]`` otherwise; and so
    on until two successive medians differ by at most ``tolerance``. The
    peak rate is interpolated linearly between the centers of the two bins
    nearest to the peak time.

    This is the usual procedure of Roberts (1981) in Experiments 2-5, with
    ``T = 80`` s in 5-s bins and a tolerance of 0.05 s. Three points are
    not in the article: other values of ``T``; the middle of a stretch of
    empty bins as the median when the median falls in the stretch; and the
    rate of the first or last bin as the peak rate when the peak time lies
    outside the bin centers.

    Not covered are the fixed intervals of Experiment 1 and the shift
    trials of Experiment 5, whose range does not begin at 0. For individual
    trials in Experiment 4 the article used the mode instead, because with
    few responses the median can fall in a bin without any; use this
    function on rates pooled over trials.

    Parameters
    ----------
    counts : sequence of float
        Responses in each bin, summed over trials. The bins have equal
        width and cover ``[0, recording_range]``.
    time_in_bin : sequence of float
        Time spent in each bin, in seconds, summed over trials.
    recording_range : float
        End of the recorded part of the trial (``T``), in seconds.
    tolerance : float
        Largest difference between two successive medians at which the
        iteration stops, in seconds (default 0.05).

    Returns
    -------
    PeakRateFunctionMetrics or None
        ``None`` if there are no responses.
    """
    n = np.asarray(counts, dtype=np.float64)
    spent = np.asarray(time_in_bin, dtype=np.float64)
    if n.ndim != 1 or n.shape != spent.shape:
        raise ValueError("counts and time_in_bin must have the same length")
    if n.size < 2:
        raise ValueError("at least two bins are required")
    if not np.all(np.isfinite(n)) or np.any(n < 0.0):
        raise ValueError("counts must be finite and non-negative")
    if not np.all(np.isfinite(spent)) or np.any(spent <= 0.0):
        raise ValueError("time_in_bin must be finite and positive")
    if not math.isfinite(recording_range) or recording_range <= 0.0:
        raise ValueError(f"recording_range must be positive, got {recording_range}")
    if not math.isfinite(tolerance) or tolerance <= 0.0:
        raise ValueError(f"tolerance must be positive, got {tolerance}")
    if not np.any(n):
        return None

    rates = n / spent
    edges = np.linspace(0.0, recording_range, n.size + 1)
    low, high = 0.0, recording_range
    median = _median_time(rates, edges, low, high)
    n_medians = 1
    # Successive medians move in one direction, so steps larger than the
    # tolerance can occur at most range / tolerance times.
    for _ in range(math.ceil(recording_range / tolerance) + 1):
        if median < recording_range / 2.0:
            low, high = 0.0, 2.0 * median
        else:
            low, high = 2.0 * median - recording_range, recording_range
        previous, median = median, _median_time(rates, edges, low, high)
        n_medians += 1
        # The margin keeps a difference equal to the tolerance from being
        # rounded above it.
        if abs(median - previous) <= tolerance * (1.0 + 1e-9):
            break

    centers = (edges[:-1] + edges[1:]) / 2.0
    return PeakRateFunctionMetrics(
        peak_time=median,
        peak_rate=float(np.interp(median, centers, rates)),
        interval_start=low,
        interval_end=high,
        n_medians=n_medians,
        bin_width=recording_range / n.size,
    )


def analyze_peak_trial_lhl(
    response_times: Sequence[float],
    trial_duration: float,
) -> PeakTrialLHLMetrics | None:
    """Start and stop that maximize the summed areas of three segments.

    With overall rate ``r`` and segments low, high, low of durations
    ``t1, t2, t3`` and rates ``r1, r2, r3``, finds the start and stop that
    maximize::

        t1 (r - r1) + t2 (r2 - r) + t3 (r - r3)

    The formula is the one printed by Balcı and Freestone (2020), who
    attribute the method to Church, Meck, and Gibbon (1994). It has not
    been checked against the text of the 1994 article.

    The article does not say which times are tried. As in the R code
    archived at https://doi.org/10.5281/zenodo.5766212, candidate starts
    are all response times but the last, candidate stops all but the first,
    with start before stop, and a response at a boundary belongs to the
    segment that ends there. Two rules are this module's own: a segment of
    zero length contributes the limit of its term, minus the number of its
    responses, and among equal sums the earliest stop is taken, then the
    earliest start.

    A start and stop are returned for any trial, also for one without a
    break-run-break pattern; excluding such trials is left to the caller.

    Parameters
    ----------
    response_times : sequence of float
        Response times within the trial, in seconds since trial onset.
    trial_duration : float
        Total trial duration, in seconds (strictly positive).

    Returns
    -------
    PeakTrialLHLMetrics or None
        ``None`` if there are fewer than two distinct response times.
    """
    times = _validate_trial(response_times, trial_duration)
    if not math.isfinite(trial_duration) or not np.all(np.isfinite(times)):
        raise ValueError("response times and trial_duration must be finite")
    candidates = np.unique(times)
    if candidates.size < 2:
        return None

    n = int(times.size)
    rate = n / trial_duration
    up_to = np.searchsorted(times, candidates, side="right")

    # t * (r - n_segment / t) = t * r - n_segment for each segment.
    first = candidates * rate - up_to
    third = (trial_duration - candidates) * rate - (n - up_to)
    # Rows are stops and columns starts, so that the first maximum has the
    # earliest stop and then the earliest start.
    second = (up_to[:, None] - up_to) - (candidates[:, None] - candidates) * rate
    areas = np.where(
        candidates < candidates[:, None], first + second + third[:, None], -np.inf
    )
    best = float(areas.max())
    # Sums that are equal on paper can differ by rounding.
    row, column = np.unravel_index(int(np.argmax(areas >= best - 1e-9 * n)), areas.shape)

    start, stop = float(candidates[column]), float(candidates[row])
    n_first, n_until_stop = int(up_to[column]), int(up_to[row])
    rest = trial_duration - stop
    return PeakTrialLHLMetrics(
        start_time=start,
        stop_time=stop,
        high_rate=(n_until_stop - n_first) / (stop - start),
        first_low_rate=n_first / start if start > 0.0 else math.nan,
        second_low_rate=(n - n_until_stop) / rest if rest > 0.0 else math.nan,
        middle_time=(start + stop) / 2.0,
        spread=stop - start,
        n_responses=n,
        area=best,
    )
