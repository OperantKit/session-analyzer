"""Drift between the apparatus clock and session time.

An OKL v1 ``response`` line carries two times: the line's ``timestamp``
(session time, the clock the schedule runs on) and, when the apparatus has
a clock of its own, ``device_time`` (the time the apparatus stamped on the
same response). This module summarizes the difference
``device_time - timestamp`` and fits a straight line to it:

    difference(t) = a + b * (t - origin)

``b`` is the least squares linear fit to phase data of Riley (2008,
section 5.18); it is reported in parts per million (``b * 1e6``).

Riley (2008) calls ``b`` the *frequency offset* and reserves *frequency
drift* for a change in ``b`` over time. The name ``drift_ppm`` follows
recording software that calls the slope between two clocks the drift.

Limits:

- The difference contains every delay between the apparatus stamping a
  response and the host stamping it. In a short session a trend in that
  delay can be larger than the drift of the clocks.
- One line is fitted to the whole session. A reset of the apparatus clock
  within the session is not detected.

References
----------
Riley, W. J. (2008). *Handbook of frequency stability analysis* (NIST
    Special Publication 1065). National Institute of Standards and
    Technology. https://doi.org/10.6028/NIST.SP.1065
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from session_recorder import EVENT_TYPE_RESPONSE, read_log


@dataclass(frozen=True)
class ClockDriftResult:
    """Difference between the apparatus clock and session time.

    Attributes
    ----------
    n : int
        Number of responses with a ``device_time``.
    n_missing : int
        Number of responses without a ``device_time`` (not used).
    min_difference, max_difference, median_difference : float or None
        Summary of ``device_time - timestamp`` in seconds; ``None`` when
        ``n`` is 0.
    drift_ppm : float or None
        Slope of the difference against session time, in parts per million.
        Positive when the apparatus clock runs fast. ``None`` when there are
        fewer than two distinct timestamps.
    intercept : float or None
        Fitted difference in seconds at the origin (the session start for
        :func:`clock_drift_from_okl`). ``None`` when ``drift_ppm`` is.
    """

    n: int
    n_missing: int
    min_difference: float | None
    max_difference: float | None
    median_difference: float | None
    drift_ppm: float | None
    intercept: float | None


_EMPTY = ClockDriftResult(
    n=0,
    n_missing=0,
    min_difference=None,
    max_difference=None,
    median_difference=None,
    drift_ppm=None,
    intercept=None,
)


def analyze_clock_drift(
    timestamps: Sequence[float],
    device_times: Sequence[float],
    *,
    origin: float = 0.0,
) -> ClockDriftResult:
    """Summarize ``device_time - timestamp`` and fit its linear drift.

    Parameters
    ----------
    timestamps : sequence of float
        Session times of the responses, in seconds.
    device_times : sequence of float
        Times the apparatus stamped on the same responses, in seconds.
    origin : float, optional
        Session time at which ``intercept`` is given.

    Returns
    -------
    ClockDriftResult
        ``n_missing`` is 0. With no points every other field is ``None``.

    Raises
    ------
    ValueError
        If the two sequences differ in length or a time is not finite.
    """
    if len(timestamps) != len(device_times):
        raise ValueError("timestamps and device_times must have the same length")
    t = np.asarray(timestamps, dtype=np.float64)
    device = np.asarray(device_times, dtype=np.float64)
    if not (np.isfinite(t).all() and np.isfinite(device).all() and np.isfinite(origin)):
        raise ValueError("timestamps, device_times and origin must be finite")
    if t.size == 0:
        return _EMPTY

    difference = device - t
    summary = replace(
        _EMPTY,
        n=int(t.size),
        min_difference=float(difference.min()),
        max_difference=float(difference.max()),
        median_difference=float(np.median(difference)),
    )
    if t.min() == t.max():
        return summary

    # Centered, so that a large clock origin costs no precision in the slope.
    t_mean, difference_mean = float(t.mean()), float(difference.mean())
    centered = t - t_mean
    slope = float(centered @ (difference - difference_mean) / (centered @ centered))
    return replace(
        summary,
        drift_ppm=slope * 1e6,
        intercept=difference_mean + slope * (origin - t_mean),
    )


def clock_drift_from_okl(path: str | Path) -> ClockDriftResult:
    """Fit the clock drift of one OKL v1 session log.

    Uses the ``response`` lines that carry a ``device_time``; the others are
    counted in ``n_missing``. ``intercept`` is given at the header's
    ``session_start``.

    Raises
    ------
    FileNotFoundError
        If ``path`` does not exist.
    ValueError
        If a time in the log is not finite.
    """
    if not Path(path).exists():
        raise FileNotFoundError(path)
    log = read_log(path, on_unknown="warn")
    responses = [r for r in log.raw_records if r.type == EVENT_TYPE_RESPONSE]
    stamped = [r for r in responses if r.args.get("device_time") is not None]
    result = analyze_clock_drift(
        [float(r.timestamp) for r in stamped],
        [float(r.args["device_time"]) for r in stamped],
        origin=float(log.meta.timestamp),
    )
    return replace(result, n_missing=len(responses) - len(stamped))
