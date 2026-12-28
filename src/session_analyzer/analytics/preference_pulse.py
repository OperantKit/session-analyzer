"""Preference pulses: local preference after each reinforcer in
two-alternative concurrent schedules.

For every reinforcer (or any other origin event), the responses that
follow it -- up to the next reinforcer -- are classified as being on the
just-reinforced alternative (P) or on the other alternative (N). They are
counted by **response position** since the event (1st, 2nd, ... response)
or by **time since the event** in fixed bins, pooled over events, and each
position/bin is summarized as ``log10(P / N)``.

Processing constants follow the published procedures:

- response-indexed: a position with fewer than 40 responses in total is
  not given a value (Krägeloh, Davison, & Elliffe, 2005);
- time-indexed: 2-s bins, a bin with fewer than 20 responses is not
  given a value, and exclusive preference is recorded as +/-3.5
  (Boutros, Elliffe, & Davison, 2011).

The sources write "log" without a base; base 10 is used here because the
+/-3.5 placeholder is described as more extreme than any non-exclusive
value, which fits common logarithms of response counts.

Visit-structure artifact
------------------------
An organism that tends to stay on the same alternative for several
responses shows a pulse even when reinforcers have no local effect,
because the reinforced response was itself on P (McLean, Grace, Pitts, &
Hughes, 2014). A control is to compute the same pulse starting from
non-reinforced responses and subtract it (the residual pulse; Gomes-Ng,
Elliffe, & Cowie, 2017). :func:`compute_preference_pulse` accepts any
origin events and separate ``stop_times`` so the control can be computed
with the same function.

References
----------
Boutros, N., Elliffe, D., & Davison, M. (2011). Examining the
    discriminative and strengthening effects of reinforcers in concurrent
    schedules. *Journal of the Experimental Analysis of Behavior*,
    *96*(2), 227-241. https://doi.org/10.1901/jeab.2011.96-227

Davison, M., & Baum, W. M. (2006). Do conditional reinforcers count?
    *Journal of the Experimental Analysis of Behavior*, *86*(3), 269-283.
    https://doi.org/10.1901/jeab.2006.56-05

Gomes-Ng, S., Elliffe, D., & Cowie, S. (2017). How do reinforcers affect
    choice? Preference pulses after responses and reinforcers. *Journal of
    the Experimental Analysis of Behavior*, *108*(1), 17-38.
    https://doi.org/10.1002/jeab.260

Krägeloh, C. U., Davison, M., & Elliffe, D. M. (2005). Local preference
    in concurrent schedules: The effects of reinforcer sequences.
    *Journal of the Experimental Analysis of Behavior*, *84*(1), 37-64.
    https://doi.org/10.1901/jeab.2005.114-04

McLean, A. P., Grace, R. C., Pitts, R. C., & Hughes, C. E. (2014).
    Preference pulses without reinforcers. *Journal of the Experimental
    Analysis of Behavior*, *101*(3), 317-336.
    https://doi.org/10.1002/jeab.84
"""

from __future__ import annotations

import math
from collections.abc import Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

IndexKind = Literal["response", "time"]

RESPONSE_MIN_COUNT = 40
TIME_MIN_COUNT = 20
DEFAULT_BIN_SEC = 2.0
EXCLUSIVE_VALUE = 3.5


@dataclass(frozen=True)
class PulsePoint:
    """One response position (1-based) or one time bin (0-based).

    ``log_ratio`` is ``None`` when ``n_p + n_n`` is below the minimum
    count.
    """

    index: int
    n_p: int
    n_n: int
    log_ratio: float | None


@dataclass(frozen=True)
class PreferencePulse:
    """Pooled log10(P/N) by position or time since the origin events.

    Attributes
    ----------
    index_kind : "response" or "time"
    bin_sec : float or None
        Bin width for the time index; ``None`` for the response index.
    min_count : int
        Minimum responses in a position/bin for a value to be computed.
    n_events : int
        Number of origin events that were used.
    points : tuple of PulsePoint
        Positions 1..max (response) or bins 0..max (time), in order.
    """

    index_kind: IndexKind
    bin_sec: float | None
    min_count: int
    n_events: int
    points: tuple[PulsePoint, ...]


def compute_preference_pulse(
    response_sides: Sequence[Hashable],
    response_times: Sequence[float],
    event_sides: Sequence[Hashable],
    event_times: Sequence[float],
    *,
    index: IndexKind = "response",
    max_index: int | None = None,
    bin_sec: float = DEFAULT_BIN_SEC,
    min_count: int | None = None,
    stop_times: Sequence[float] | None = None,
    reinforcer_side: Hashable | None = None,
) -> PreferencePulse:
    """Compute the preference pulse after each origin event.

    Parameters
    ----------
    response_sides, response_times
        Side label and time of every response, times non-decreasing.
        At most two distinct sides.
    event_sides, event_times
        Side and time of each origin event (normally the reinforcers;
        the side is the just-productive alternative P).
    index
        ``"response"``: k-th response after the event (k = 1, 2, ...).
        ``"time"``: bin ``floor((t - t_event) / bin_sec)``.
    max_index
        Largest position (response) or bin (time) to report. Default:
        the largest one that has any response.
    bin_sec
        Bin width for the time index.
    min_count
        Minimum responses for a value. Default 40 (response) / 20 (time).
    stop_times
        Times that close the counting window: a response is counted when
        ``t_event < t <= next stop time after t_event``. Default: the
        event times themselves (count up to and including the response
        that produced the next reinforcer). For the non-reinforced-
        response control, pass the reinforcer times here.
    reinforcer_side
        If given, only events on this side are used (left and right
        pulses separately).
    """
    r_times = _as_sorted("response_times", response_times)
    e_times = np.asarray(event_times, dtype=float)
    if len(response_sides) != len(r_times):
        raise ValueError("response_sides and response_times differ in length")
    if len(event_sides) != len(e_times):
        raise ValueError("event_sides and event_times differ in length")
    if index not in ("response", "time"):
        raise ValueError(f"index must be 'response' or 'time', got {index!r}")
    if index == "time" and not bin_sec > 0:
        raise ValueError("bin_sec must be positive")
    if len(set(response_sides)) > 2:
        raise ValueError("preference pulses need at most two alternatives")
    if min_count is None:
        min_count = RESPONSE_MIN_COUNT if index == "response" else TIME_MIN_COUNT

    stops = np.sort(
        e_times if stop_times is None else np.asarray(stop_times, dtype=float)
    )
    sides = np.asarray(response_sides, dtype=object)
    n_p: dict[int, int] = {}
    n_n: dict[int, int] = {}
    n_events = 0
    for side, t_ev in zip(event_sides, e_times, strict=True):
        if reinforcer_side is not None and side != reinforcer_side:
            continue
        n_events += 1
        lo = int(np.searchsorted(r_times, t_ev, side="right"))
        s_idx = int(np.searchsorted(stops, t_ev, side="right"))
        t_stop = stops[s_idx] if s_idx < len(stops) else math.inf
        hi = int(np.searchsorted(r_times, t_stop, side="right"))
        if index == "response":
            keys = np.arange(1, hi - lo + 1)
        else:
            keys = np.floor((r_times[lo:hi] - t_ev) / bin_sec).astype(int)
        on_p = sides[lo:hi] == side
        for key, p in zip(keys.tolist(), on_p.tolist(), strict=True):
            if max_index is not None and key > max_index:
                break
            target = n_p if p else n_n
            target[key] = target.get(key, 0) + 1

    first = 1 if index == "response" else 0
    seen = set(n_p) | set(n_n)
    last = max_index if max_index is not None else (max(seen) if seen else first - 1)
    points = tuple(
        _point(k, n_p.get(k, 0), n_n.get(k, 0), min_count)
        for k in range(first, last + 1)
    )
    return PreferencePulse(
        index_kind=index,
        bin_sec=bin_sec if index == "time" else None,
        min_count=min_count,
        n_events=n_events,
        points=points,
    )


def preference_pulse_from_records(
    records: Iterable[Mapping[str, Any]],
    **kwargs: Any,
) -> PreferencePulse:
    """Compute the pulse from flat OKL records.

    Uses ``response`` records and ``reinforcer_start`` records; the side
    of each is its ``operandum``. Keyword arguments are passed to
    :func:`compute_preference_pulse`.
    """
    r_sides: list[Hashable] = []
    r_times: list[float] = []
    e_sides: list[Hashable] = []
    e_times: list[float] = []
    for rec in records:
        kind = rec.get("type")
        if kind not in ("response", "reinforcer_start"):
            continue
        operandum = rec.get("operandum")
        if operandum is None:
            raise ValueError(
                f"{kind} record at {rec.get('timestamp')} has no operandum; "
                "preference pulses need a concurrent-schedule log"
            )
        if kind == "response":
            r_sides.append(operandum)
            r_times.append(float(rec["timestamp"]))
        else:
            e_sides.append(operandum)
            e_times.append(float(rec["timestamp"]))
    return compute_preference_pulse(r_sides, r_times, e_sides, e_times, **kwargs)


def _point(k: int, p: int, n: int, min_count: int) -> PulsePoint:
    if p + n < min_count or p + n == 0:
        value: float | None = None
    elif n == 0:
        value = EXCLUSIVE_VALUE
    elif p == 0:
        value = -EXCLUSIVE_VALUE
    else:
        value = math.log10(p / n)
    return PulsePoint(index=k, n_p=p, n_n=n, log_ratio=value)


def _as_sorted(name: str, values: Sequence[float]) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional")
    if arr.size > 1 and np.any(np.diff(arr) < 0):
        raise ValueError(f"{name} must be non-decreasing")
    return arr
