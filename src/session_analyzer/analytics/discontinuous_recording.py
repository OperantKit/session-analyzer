"""Discontinuous recording: partial-interval, whole-interval, momentary time sampling.

Observers who cannot time every occurrence of a behavior divide the
observation into equal intervals and score each one as occurrence or
nonoccurrence. This module scores the same stream of behavior by three such
rules and compares each estimate with the continuous record.

Rules (Wirth, Slaven & Taylor, 2014), for the interval from ``a`` to ``b``:

- **Partial-interval recording (PIR)**: the behavior occurs in any portion of
  the interval.
- **Whole-interval recording (WIR)**: the behavior occurs throughout the
  interval.
- **Momentary time sampling (MTS)**: the behavior is occurring at the moment
  the interval ends.

The proportion of scored intervals estimates the proportion of the
observation occupied by the behavior. ``error`` is the estimate minus the true
proportion, so a positive error is an overestimate; ``relative_error`` divides
it by the true proportion (Wirth et al., 2014).

By definition PIR never underestimates the proportion and WIR never
overestimates it; an interval scored by WIR is scored by MTS, and one scored
by MTS is scored by PIR.

Edges, where the sources leave a choice or state it only as a formula:

- An event from ``s`` to ``e`` scores PIR when ``s < b`` and ``e > a``: an
  event that ends exactly when an interval begins is not in that interval.
- MTS scores ``s < b <= e``, so behavior that lasts to the end of the
  observation is present at the last sample.
- Events that touch are one stretch of behavior for WIR, and still separate
  events in ``event_count``.
- An instantaneous response (``s == e``) scores PIR in the interval it falls
  in (``a <= s < b``; at the very end of the observation, the last interval),
  never WIR or MTS. It adds nothing to the duration and one to the count.
- An event that runs past the end of the observation is cut there, as in the
  continuous recording of ARPobservation (Pustejovsky, 2026). One that only
  begins at the end is cut to an instantaneous response.
- Times within a relative 1e-9 of an interval edge count as on it, so binary
  floating point does not move an event into the neighboring interval.

Intervals are contiguous; a pause between intervals for writing down the score
is not modeled.

References
----------
Brereton, J. E., Tuke, J., & Fernandez, E. J. (2022). A simulated comparison
    of behavioural observation sampling methods. *Scientific Reports, 12*(1),
    Article 3096. https://doi.org/10.1038/s41598-022-07169-5
Pustejovsky, J. E. (2026). *Direct observation recording: Algorithms used in
    ARPobservation* [Software vignette].
    https://CRAN.R-project.org/package=ARPobservation
Wirth, O., Slaven, J., & Taylor, M. A. (2014). Interval sampling methods and
    measurement error: A computer simulation. *Journal of Applied Behavior
    Analysis, 47*(1), 83-100. https://doi.org/10.1002/jaba.93
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

RecordingMethod = Literal["partial", "whole", "momentary"]

_METHODS: tuple[str, ...] = ("partial", "whole", "momentary")
_REL_TOL = 1e-9

_Span = tuple[float, float]


@dataclass(frozen=True)
class IntervalRecord:
    """One observation scored by three interval methods, with the true values.

    Attributes
    ----------
    partial, whole, momentary : tuple[bool, ...]
        Occurrence in each interval, in order, by partial-interval recording,
        whole-interval recording and momentary time sampling.
    interval_length : float
        Length of one interval in seconds.
    observation_time : float
        Length of the observation in seconds.
    event_count : int
        Number of events that began during the observation (the frequency in
        the continuous record).
    true_proportion : float
        Total duration of the behavior divided by ``observation_time``.
    """

    partial: tuple[bool, ...]
    whole: tuple[bool, ...]
    momentary: tuple[bool, ...]
    interval_length: float
    observation_time: float
    event_count: int
    true_proportion: float

    @property
    def partial_proportion(self) -> float:
        """Proportion of intervals scored by partial-interval recording."""
        return sum(self.partial) / len(self.partial)

    @property
    def whole_proportion(self) -> float:
        """Proportion of intervals scored by whole-interval recording."""
        return sum(self.whole) / len(self.whole)

    @property
    def momentary_proportion(self) -> float:
        """Proportion of intervals scored by momentary time sampling."""
        return sum(self.momentary) / len(self.momentary)

    def error(self, method: RecordingMethod) -> float:
        """Estimated minus true proportion; positive is an overestimate."""
        scores = self._scores(method)
        return sum(scores) / len(scores) - self.true_proportion

    def relative_error(self, method: RecordingMethod) -> float | None:
        """``error`` divided by the true proportion; ``None`` when that is 0."""
        error = self.error(method)
        return None if self.true_proportion == 0 else error / self.true_proportion

    def count_error(self, method: RecordingMethod) -> int:
        """Scored intervals minus ``event_count``.

        The error made by reading each scored interval as one event.
        """
        return sum(self._scores(method)) - self.event_count

    def _scores(self, method: RecordingMethod) -> tuple[bool, ...]:
        if method == "partial":
            return self.partial
        if method == "whole":
            return self.whole
        if method == "momentary":
            return self.momentary
        raise ValueError(f"method must be one of {_METHODS}, got {method!r}")


def record_intervals(
    events: Iterable[tuple[float, float]],
    observation_time: float,
    interval_length: float,
) -> IntervalRecord:
    """Score a stream of behavior by PIR, WIR and MTS.

    Parameters
    ----------
    events : iterable of (float, float)
        Onset and offset of each event, in seconds from the start of the
        observation, in any order. Equal onset and offset is an instantaneous
        response. Events may touch but not overlap.
    observation_time : float
        Length of the observation in seconds; a whole number of intervals.
    interval_length : float
        Length of one interval in seconds.

    Returns
    -------
    IntervalRecord

    Raises
    ------
    ValueError
        If a time is not finite, an offset precedes its onset, an onset lies
        outside the observation, two events overlap, a duration is not
        positive, or ``observation_time`` is not a whole number of intervals.

    Examples
    --------
    >>> r = record_intervals([(5, 25), (38, 50)], 50, 10)
    >>> r.whole
    (False, True, False, False, True)
    >>> r.true_proportion, r.partial_proportion, r.whole_proportion
    (0.64, 1.0, 0.4)
    """
    n = _interval_count(observation_time, interval_length)
    spans = _to_interval_units(events, n, interval_length)
    instants = [s for s, e in spans if s == e]
    bouts = _join_touching([(s, e) for s, e in spans if s < e])

    # In units of intervals, interval k runs from k to k + 1.
    partial = {min(math.floor(s), n - 1) for s in instants}
    whole: set[int] = set()
    momentary: set[int] = set()
    for s, e in bouts:
        partial.update(range(math.floor(s), math.ceil(e)))
        whole.update(range(math.ceil(s), math.floor(e)))
        momentary.update(range(math.floor(s), math.floor(e)))

    return IntervalRecord(
        partial=tuple(k in partial for k in range(n)),
        whole=tuple(k in whole for k in range(n)),
        momentary=tuple(k in momentary for k in range(n)),
        interval_length=float(interval_length),
        observation_time=float(observation_time),
        event_count=len(spans),
        true_proportion=math.fsum(e - s for s, e in bouts) / n,
    )


def _interval_count(observation_time: float, interval_length: float) -> int:
    for name, value in (
        ("observation_time", observation_time),
        ("interval_length", interval_length),
    ):
        if not (math.isfinite(value) and value > 0):
            raise ValueError(f"{name} must be positive and finite, got {value}")
    count = _snap(observation_time / interval_length)
    if count < 1 or count != math.floor(count):
        raise ValueError(
            f"observation_time ({observation_time}) must be a whole number of "
            f"intervals of {interval_length}"
        )
    return int(count)


def _to_interval_units(
    events: Iterable[tuple[float, float]], n: int, interval_length: float
) -> list[_Span]:
    """Validate the events and return them sorted, in intervals, cut at ``n``."""
    spans: list[_Span] = []
    for onset, offset in events:
        if not (math.isfinite(onset) and math.isfinite(offset)):
            raise ValueError(f"event times must be finite, got ({onset}, {offset})")
        if offset < onset:
            raise ValueError(f"offset {offset} precedes its onset {onset}")
        start = _snap(onset / interval_length)
        if not 0 <= start <= n:
            raise ValueError(f"onset {onset} lies outside the observation")
        spans.append((start, _snap(offset / interval_length)))
    spans.sort()
    _check_no_overlap(spans, interval_length)
    return [(start, min(end, float(n))) for start, end in spans]


def _check_no_overlap(spans: Sequence[_Span], interval_length: float) -> None:
    """Raise if two of the sorted spans share more than an edge."""
    if not spans:
        return
    last_start, last_end = spans[0]
    for start, end in spans[1:]:
        after = start >= last_end or _close(start, last_end)
        instant_at_onset = _close(end, last_start)
        if not (after or instant_at_onset):
            raise ValueError(
                f"events overlap: one ends at {last_end * interval_length:g}, "
                f"the next begins at {start * interval_length:g}"
            )
        if end > last_end:
            last_start, last_end = start, end


def _join_touching(bouts: Sequence[_Span]) -> list[_Span]:
    joined: list[_Span] = []
    for start, end in bouts:
        if joined and _close(start, joined[-1][1]):
            joined[-1] = (joined[-1][0], end)
        else:
            joined.append((start, end))
    return joined


def _snap(x: float) -> float:
    """Return the nearest whole number when ``x`` equals it up to rounding error."""
    nearest = float(round(x))
    return nearest if _close(x, nearest) else x


def _close(x: float, y: float) -> bool:
    return abs(x - y) <= _REL_TOL * max(1.0, abs(x), abs(y))
