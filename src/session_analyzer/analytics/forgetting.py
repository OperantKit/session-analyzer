"""Forgetting functions of delayed matching to sample.

In delayed matching to sample the sample is removed, a retention interval
``t`` passes, and the comparison stimuli appear. The forgetting function
relates the accuracy of the choice to ``t``.

- **Discriminability** (White, 1985, Eq. 1), from the correct (``c``) and
  error (``e``) choices after each of the two samples::

      log d = 0.5 * log10[(c1 / e1) * (c2 / e2)]

- **Forgetting function** (White, 1985, Eq. 3)::

      log d = log d0 * exp(-b * t)

``log d0`` is the discriminability at a retention interval of zero and ``b``
the rate of forgetting. The function is fitted to log d and not to the
proportion correct: the proportion is bounded at 1, depends on response bias,
and with two comparisons does not fall below about 0.5 (White, 2001).

When the sample of each trial is not known, ``log10(c / e)`` over all trials is
used. It equals log d only if there is no response bias (White, 2001).

log d does not exist when a count is zero. Harper and White (1997) and White
(2001) then added 0.5 to every count at every retention interval; ``correction``
does that. By default nothing is added and such data raise ``ValueError``.

References
----------
Harper, D. N., & White, K. G. (1997). Retroactive interference and rate of
    forgetting in delayed matching-to-sample performance. *Animal Learning &
    Behavior*, *25*(2), 158-164. https://doi.org/10.3758/BF03199053

White, K. G. (1985). Characteristics of forgetting functions in delayed
    matching to sample. *Journal of the Experimental Analysis of Behavior*,
    *44*(1), 15-34. https://doi.org/10.1901/jeab.1985.44-15

White, K. G. (2001). Forgetting functions. *Animal Learning & Behavior*,
    *29*(3), 193-207. https://doi.org/10.3758/BF03192887
"""

from __future__ import annotations

import math
from collections.abc import Hashable, Sequence
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize_scalar


@dataclass(frozen=True)
class RetentionIntervalPoint:
    """Accuracy at one retention interval.

    Attributes
    ----------
    retention_interval : float
        Time from the offset of the sample to the onset of the comparisons.
    n_trials : int
        Trials at this retention interval.
    n_correct : int
        Correct choices among them.
    proportion_correct : float
        ``n_correct / n_trials``, without any correction.
    log_d : float
        Discriminability, after the correction if one was given.
    """

    retention_interval: float
    n_trials: int
    n_correct: int
    proportion_correct: float
    log_d: float


@dataclass(frozen=True)
class ForgettingFit:
    """Least-squares fit of ``log d = log d0 * exp(-b * t)``.

    Attributes
    ----------
    log_d0 : float
        Discriminability at a retention interval of zero; an extrapolation
        unless that interval was tested.
    b : float
        Rate of forgetting, per unit of the retention interval. Negative when
        discriminability grows with the retention interval.
    r_squared : float
        Proportion of variance accounted for. ``nan`` when log d is the same at
        every retention interval; 1 by construction with two of them.
    rss : float
        Residual sum of squares.
    n : int
        Number of points fitted.
    """

    log_d0: float
    b: float
    r_squared: float
    rss: float
    n: int


@dataclass(frozen=True)
class ForgettingFunction:
    """Accuracy per retention interval and the function fitted to it.

    Attributes
    ----------
    points : tuple of RetentionIntervalPoint
        One per retention interval, in increasing order.
    fit : ForgettingFit
        Fit to ``log_d`` of the points, each with the same weight.
    """

    points: tuple[RetentionIntervalPoint, ...]
    fit: ForgettingFit


def _check_one_dimensional(name: str, values: np.ndarray) -> None:
    if values.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional, got shape {values.shape}")


def _check_intervals(t: np.ndarray) -> None:
    if not np.all(np.isfinite(t)):
        raise ValueError("retention intervals must be finite")
    if np.any(t < 0.0):
        raise ValueError("retention intervals must be non-negative")
    if len(np.unique(t)) < 2:
        raise ValueError(
            "a forgetting function requires at least 2 different retention "
            f"intervals, got {len(np.unique(t))}"
        )


def _profile(t: np.ndarray, y: np.ndarray, b: float) -> tuple[float, float]:
    """Best ``log d0`` for a given ``b``, and its residual sum of squares."""
    # Scaling by the largest term keeps exp() in range for either sign of b.
    origin = float(t.min() if b >= 0.0 else t.max())
    e = np.exp(-b * (t - origin))
    scale = float(np.dot(e, y) / np.dot(e, e))
    rss = float(np.sum((y - scale * e) ** 2))
    exponent = b * origin
    log_d0 = scale * math.exp(exponent) if exponent < 700.0 else math.inf
    return log_d0, rss


def fit_forgetting_function(
    retention_intervals: Sequence[float] | np.ndarray,
    log_d: Sequence[float] | np.ndarray,
) -> ForgettingFit:
    """Fit ``log d = log d0 * exp(-b * t)`` by least squares.

    For values of log d that are already computed, for example group means or
    values read from an article. :func:`analyze_forgetting` starts from trials.

    Parameters
    ----------
    retention_intervals : sequence of float
        Retention interval of each point (non-negative).
    log_d : sequence of float
        Discriminability of each point.

    Returns
    -------
    ForgettingFit

    Raises
    ------
    ValueError
        If fewer than two different retention intervals are given, a value is
        not finite, or the points do not determine the parameters: log d is
        zero everywhere, or differs from zero in effect only at the shortest
        (or only at the longest) retention interval, so that ``b`` has no
        finite best value. Also if log d0 is too large to represent.
    """
    t = np.asarray(retention_intervals, dtype=np.float64)
    y = np.asarray(log_d, dtype=np.float64)
    _check_one_dimensional("retention_intervals", t)
    _check_one_dimensional("log_d", y)
    if t.shape != y.shape:
        raise ValueError(
            f"retention_intervals and log_d must have the same length (got {t.size} and {y.size})"
        )
    _check_intervals(t)
    if not np.all(np.isfinite(y)):
        raise ValueError("log_d must be finite")

    # The sum of squares can have several minima in b, so scan b over the range
    # in which the function changes at all, then refine around the best value.
    levels = np.unique(t)
    span = float(levels[-1] - levels[0])
    fastest = 40.0 / float(levels[1] - levels[0])
    slowest = -40.0 / float(levels[-1] - levels[-2])
    grid = np.concatenate(
        [
            -np.geomspace(-slowest, 1e-6 / span, 400),
            [0.0],
            np.geomspace(1e-6 / span, fastest, 400),
        ]
    )
    best = int(np.argmin([_profile(t, y, float(b))[1] for b in grid]))
    lower, upper = grid[max(best - 1, 0)], grid[min(best + 1, len(grid) - 1)]
    refined = minimize_scalar(
        lambda b: _profile(t, y, float(b))[1],
        bounds=(float(lower), float(upper)),
        method="bounded",
        options={"xatol": 1e-10 * float(upper - lower)},
    )
    b = min((float(grid[best]), float(refined.x)), key=lambda v: _profile(t, y, v)[1])
    log_d0, rss = _profile(t, y, b)

    # As b goes to +inf (-inf) the function keeps only the shortest (longest)
    # retention interval. If no finite b does better, b is not determined.
    total = float(np.sum(y**2))
    limits = []
    for level in (levels[0], levels[-1]):
        at_level = y[t == level]
        limits.append(
            float(np.sum(y[t != level] ** 2)) + float(np.sum((at_level - at_level.mean()) ** 2))
        )
    if rss >= min(limits) - 1e-13 * total:  # the margin covers rounding only
        raise ValueError(
            "the rate of forgetting is not determined: log d is zero, or is not "
            "described by the function, beyond a single retention interval"
        )
    if not math.isfinite(log_d0):
        raise ValueError(
            "log d0 is too large to represent: the shortest retention interval "
            f"({levels[0]}) is too far from zero for a rate of forgetting of {b}"
        )

    ss_tot = float(np.sum((y - y.mean()) ** 2))
    return ForgettingFit(
        log_d0=log_d0,
        b=b,
        r_squared=1.0 - rss / ss_tot if ss_tot > 1e-24 * total else math.nan,
        rss=rss,
        n=len(y),
    )


def analyze_forgetting(
    retention_intervals: Sequence[float] | np.ndarray,
    correct: Sequence[bool] | np.ndarray,
    *,
    samples: Sequence[Hashable] | None = None,
    correction: float = 0.0,
) -> ForgettingFunction:
    """Accuracy per retention interval, and the forgetting function.

    Parameters
    ----------
    retention_intervals : sequence of float
        Scheduled retention interval of each trial. Trials are grouped by equal
        values, so pass the scheduled and not a measured duration.
    correct : sequence of bool
        Whether the choice of each trial was correct. Leave out trials without
        a choice, and repetitions of a trial after an error.
    samples : sequence, optional
        Which of the two samples each trial presented (any two labels). Without
        it log d is computed from the pooled trials, which assumes that there
        is no response bias.
    correction : float
        Added to every correct and error count before log d is computed.
        Default 0; 0.5 is the value used by White (2001).

    Returns
    -------
    ForgettingFunction

    Raises
    ------
    ValueError
        If the trials do not determine the function: fewer than two retention
        intervals, every trial correct or every trial wrong, a count of zero
        without a correction, or any case of :func:`fit_forgetting_function`.
    """
    if len(retention_intervals) != len(correct):
        raise ValueError(
            "retention_intervals and correct must have the same length "
            f"(got {len(retention_intervals)} and {len(correct)})"
        )
    if samples is not None and len(samples) != len(correct):
        raise ValueError(
            "samples and correct must have the same length "
            f"(got {len(samples)} and {len(correct)})"
        )
    if len(correct) == 0:
        raise ValueError("no trials")
    if not (math.isfinite(correction) and correction >= 0.0):
        raise ValueError(f"correction must be finite and non-negative, got {correction}")
    _check_one_dimensional("retention_intervals", np.asarray(retention_intervals))
    _check_one_dimensional("correct", np.asarray(correct))
    if any(c not in (True, False) for c in correct):
        raise ValueError("correct must contain only True or False")

    t = np.asarray(retention_intervals, dtype=np.float64)
    hit = np.asarray(correct, dtype=bool)
    _check_intervals(t)
    if hit.all() or not hit.any():
        raise ValueError(
            f"every trial is {'correct' if hit.all() else 'wrong'}: "
            "accuracy does not change with the retention interval"
        )

    # One mask per sample; a single mask over all trials when samples is None.
    masks = [np.ones(len(hit), dtype=bool)]
    if samples is not None:
        labels = list(dict.fromkeys(samples))
        if len(labels) != 2:
            raise ValueError(f"samples must have exactly 2 different values, got {len(labels)}")
        masks = [np.array([s == label for s in samples], dtype=bool) for label in labels]

    points = []
    for level in np.unique(t):
        here = t == level
        log_ratios = []
        for mask in masks:
            n = int(np.sum(here & mask))
            if n == 0:
                raise ValueError(f"retention interval {level} needs trials with both samples")
            c = int(np.sum(here & mask & hit))
            if correction == 0.0 and c in (0, n):
                raise ValueError(
                    f"log d does not exist at retention interval {level}: "
                    f"{c} of {n} choices {'after one sample ' if samples is not None else ''}"
                    "were correct. Leave this retention interval out, or pass "
                    "correction=0.5 to add 0.5 to every count"
                )
            log_ratios.append(math.log10((c + correction) / (n - c + correction)))
        n_trials, n_correct = int(np.sum(here)), int(np.sum(here & hit))
        points.append(
            RetentionIntervalPoint(
                retention_interval=float(level),
                n_trials=n_trials,
                n_correct=n_correct,
                proportion_correct=n_correct / n_trials,
                log_d=sum(log_ratios) / len(log_ratios),
            )
        )

    fit = fit_forgetting_function(
        [p.retention_interval for p in points], [p.log_d for p in points]
    )
    return ForgettingFunction(points=tuple(points), fit=fit)
