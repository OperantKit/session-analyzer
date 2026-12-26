"""Progressive-ratio (PR) breakpoint detection.

The **breakpoint** is the highest ratio a subject completes before
abandoning responding. Hodos and Kalman (1963) ended the session once
the subject had gone 15 min without a response and took the last
completed (reinforced) ratio as the breakpoint. Later studies keep the
same idea with a shorter period; Rickard et al. (2009), for example,
used 5 min. There is no agreed length, so the criterion is a parameter.
Four operationalizations are supported here:

1. **No-response criterion**, via :func:`detect_pause_breakpoint`: the
   first gap between responses (or from session start to the first
   response, or from the last response to the session end) that reaches
   the criterion ends the session. The breakpoint is the last ratio
   completed before that gap. Needs the response times, and finds a
   pause anywhere in the record, including one that the session went
   on after.
2. **Terminal-pause criterion**, via :func:`detect_breakpoint`: only the
   time from the last reinforcement to the session end is compared with
   the criterion. Needs only the completions and ``session_end_time``.
   Because responses are not looked at, a session that stops on a time
   limit partway through a long ratio run is reported as a break even
   when the subject was still responding.
3. **Final completed ratio at scheduled session end**: if the session
   ended on time (not by pause), the breakpoint is simply the highest
   completed ratio — i.e. the subject did not "break." Reported via the
   ``method = "session_ended"`` outcome of :func:`detect_breakpoint`.
4. **IRT-within-current-step criterion**, via
   :func:`estimate_irt_breakpoint`: the break point is declared when an
   inter-response time inside the *current* (not yet completed) ratio
   step exceeds a configurable threshold. Works on an ongoing session
   without knowing ``session_end_time`` and is the preferred live
   indicator on a dashboard.

References
----------
Hodos, W. (1961). Progressive ratio as a measure of reward strength.
    *Science*, *134*(3483), 943-944.
    https://doi.org/10.1126/science.134.3483.943

Hodos, W., & Kalman, G. (1963). Effects of increment size and
    reinforcer volume on progressive ratio performance. *Journal of the
    Experimental Analysis of Behavior*, *6*(3), 387-392.
    https://doi.org/10.1901/jeab.1963.6-387

Rickard, J. F., Body, S., Zhang, Z., Bradshaw, C. M., & Szabadi, E.
    (2009). Effect of reinforcer magnitude on performance maintained by
    progressive-ratio schedules. *Journal of the Experimental Analysis
    of Behavior*, *91*(1), 75-87. https://doi.org/10.1901/jeab.2009.91-75

Roane, H. S. (2008). On the applied use of progressive-ratio schedules
    of reinforcement. *Journal of Applied Behavior Analysis*, *41*(2),
    155-161. https://doi.org/10.1901/jaba.2008.41-155
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from .pr_schedule import extract_step_ratios

# 5 min, the no-response period of Rickard et al. (2009); Hodos & Kalman
# (1963) used 15 min.
_DEFAULT_PAUSE_THRESHOLD_SEC: float = 300.0
# A module default, not a value taken from a cited study.
_DEFAULT_IRT_THRESHOLD_SEC: float = 60.0
_APPROACHING_FACTOR: float = 0.5  # IRT >= this * threshold ⇒ "approaching"


@dataclass(frozen=True)
class BreakpointResult:
    """Progressive-ratio breakpoint detection result.

    Attributes
    ----------
    breakpoint_ratio : int or None
        The ratio value of the last completed ratio when a breakpoint is
        detected by the pause criterion. ``None`` if the session ended
        before the pause threshold (no break inferred) or if no ratios
        were completed.
    n_ratios_completed : int
        Total number of ratios completed during the session.
    terminal_pause_sec : float
        Elapsed time between the last completion and session end.
    threshold_sec : float
        The pause threshold used for detection.
    method : str
        One of ``"pause_threshold"``, ``"session_ended"``,
        ``"no_completions"``.
    """

    breakpoint_ratio: int | None
    n_ratios_completed: int
    terminal_pause_sec: float
    threshold_sec: float
    method: str


def detect_breakpoint(
    completions: Sequence[tuple[int, float]],
    *,
    session_end_time: float,
    pause_threshold_sec: float = _DEFAULT_PAUSE_THRESHOLD_SEC,
) -> BreakpointResult:
    """Detect the breakpoint from the pause after the last completion.

    The pause tested is the time from the last reinforcement to
    ``session_end_time``; responses are not looked at. A session that
    ended on a time limit partway through a long ratio run is therefore
    reported as ``"pause_threshold"`` even if the subject kept
    responding, and a long pause earlier in the session is not found.
    Use :func:`detect_pause_breakpoint` to apply the no-response
    criterion to the response record.

    The breakpoint reported here is the last *completed* ratio. Some
    MED-PC programmes store the ratio in progress (not yet completed) in
    their breakpoint variable, so their value is one step above this one.

    Parameters
    ----------
    completions : sequence of (int, float)
        Ordered sequence of ``(ratio_value, completion_time_sec)`` pairs,
        one per completed ratio, sorted ascending by completion time.
    session_end_time : float
        Session end time (seconds since session start). Must be greater
        than or equal to the last completion time.
    pause_threshold_sec : float
        Pause duration that qualifies as a breakpoint. Default 300 s,
        the 5-min no-response period of Rickard et al. (2009); Hodos and
        Kalman (1963) used 15 min (900 s).

    Returns
    -------
    BreakpointResult

    Raises
    ------
    ValueError
        If completion times are not sorted ascending, or if
        ``session_end_time`` is before the last completion.
    """
    if pause_threshold_sec <= 0.0:
        raise ValueError(
            f"pause_threshold_sec must be positive, got {pause_threshold_sec}"
        )

    if not completions:
        return BreakpointResult(
            breakpoint_ratio=None,
            n_ratios_completed=0,
            terminal_pause_sec=session_end_time,
            threshold_sec=pause_threshold_sec,
            method="no_completions",
        )

    times = [t for _, t in completions]
    if any(times[i] > times[i + 1] for i in range(len(times) - 1)):
        raise ValueError("completion times must be sorted ascending")

    last_ratio, last_time = completions[-1]
    if session_end_time < last_time:
        raise ValueError(
            "session_end_time must be >= the last completion time "
            f"({session_end_time} < {last_time})"
        )

    terminal_pause = session_end_time - last_time
    if terminal_pause >= pause_threshold_sec:
        return BreakpointResult(
            breakpoint_ratio=int(last_ratio),
            n_ratios_completed=len(completions),
            terminal_pause_sec=terminal_pause,
            threshold_sec=pause_threshold_sec,
            method="pause_threshold",
        )

    return BreakpointResult(
        breakpoint_ratio=None,
        n_ratios_completed=len(completions),
        terminal_pause_sec=terminal_pause,
        threshold_sec=pause_threshold_sec,
        method="session_ended",
    )


PauseBreakpointMethod = Literal["pause_criterion", "no_pause", "no_completions"]


@dataclass(frozen=True)
class PauseBreakpointResult:
    """Breakpoint under the no-response criterion.

    Attributes
    ----------
    breakpoint_ratio : int or None
        Response count of the last ratio completed before the first
        qualifying pause. ``None`` when no pause reaches the criterion or
        when no ratio was completed before it.
    n_ratios_completed : int
        Ratios completed before the pause (all ratios when there is no
        pause).
    last_completed_ratio : int or None
        Response count of the last ratio counted in
        ``n_ratios_completed``; ``None`` when that count is zero. Equals
        ``breakpoint_ratio`` when a pause was found.
    pause_start_sec : float or None
        Time of the response that the pause follows (``0.0`` when the
        pause runs from session start). ``None`` without a pause.
    pause_sec : float or None
        Length of the qualifying pause. ``None`` without a pause.
    criterion_sec : float
        The no-response criterion used.
    method : "pause_criterion" | "no_pause" | "no_completions"
        ``"no_completions"`` means a pause qualified before any ratio
        was completed.
    """

    breakpoint_ratio: int | None
    n_ratios_completed: int
    last_completed_ratio: int | None
    pause_start_sec: float | None
    pause_sec: float | None
    criterion_sec: float
    method: PauseBreakpointMethod


def _is_sorted(values: Sequence[float]) -> bool:
    return all(values[i] <= values[i + 1] for i in range(len(values) - 1))


def detect_pause_breakpoint(
    response_times: Sequence[float],
    reinforcement_times: Sequence[float],
    *,
    pause_criterion_sec: float,
    session_end_time: float | None = None,
) -> PauseBreakpointResult:
    """Detect the breakpoint as the last ratio completed before a long pause.

    Follows the rule of Hodos and Kalman (1963): the session ends when
    the subject has not responded for a fixed period, and the breakpoint
    is the response count of the last completed (reinforced) ratio.
    Responses after that period are not part of the measure, even if
    they would have completed another ratio.

    The gaps examined are, in order: session start (time 0) to the first
    response, each gap between consecutive responses, and — when
    ``session_end_time`` is given — the last response to the session end.
    The first gap at least ``pause_criterion_sec`` long is the pause.
    Ratios count when their reinforcer is delivered before the response
    that ends the pause, so a reinforcer delivered shortly after its
    completing response still counts. Step ratios are counted as in
    :func:`session_analyzer.analytics.pr_schedule.extract_step_ratios`.

    The criterion has no default because studies differ: Hodos and
    Kalman (1963) used 15 min (900 s) and Rickard et al. (2009) 5 min
    (300 s).

    Parameters
    ----------
    response_times : sequence of float
        Response timestamps (seconds since session start), sorted
        ascending.
    reinforcement_times : sequence of float
        Reinforcement-delivery timestamps (seconds), sorted ascending.
    pause_criterion_sec : float
        Length of the no-response period that ends the session.
    session_end_time : float, optional
        Session end time. When given, the time from the last response to
        the end is examined as well. Must be >= the last response.

    Returns
    -------
    PauseBreakpointResult

    Raises
    ------
    ValueError
        If the criterion is not positive, an input is not sorted, or
        ``session_end_time`` is before the last response.
    """
    if pause_criterion_sec <= 0.0:
        raise ValueError(
            f"pause_criterion_sec must be positive, got {pause_criterion_sec}"
        )
    if not _is_sorted(response_times):
        raise ValueError("response_times must be sorted ascending")
    if not _is_sorted(reinforcement_times):
        raise ValueError("reinforcement_times must be sorted ascending")
    last_response = response_times[-1] if response_times else 0.0
    if session_end_time is not None and session_end_time < last_response:
        raise ValueError(
            "session_end_time must be >= the last response time "
            f"({session_end_time} < {last_response})"
        )

    marks = [0.0, *response_times]
    if session_end_time is not None:
        marks.append(session_end_time)

    pause_index: int | None = None
    for i in range(len(marks) - 1):
        if marks[i + 1] - marks[i] >= pause_criterion_sec:
            pause_index = i
            break

    if pause_index is None:
        ratios = extract_step_ratios(response_times, reinforcement_times)
        return PauseBreakpointResult(
            breakpoint_ratio=None,
            n_ratios_completed=len(ratios),
            last_completed_ratio=ratios[-1] if ratios else None,
            pause_start_sec=None,
            pause_sec=None,
            criterion_sec=pause_criterion_sec,
            method="no_pause",
        )

    pause_start = marks[pause_index]
    pause_end = marks[pause_index + 1]
    kept_responses = list(response_times[:pause_index])
    kept_reinforcers = [t for t in reinforcement_times if t < pause_end]
    ratios = extract_step_ratios(kept_responses, kept_reinforcers)
    last = ratios[-1] if ratios else None
    return PauseBreakpointResult(
        breakpoint_ratio=last,
        n_ratios_completed=len(ratios),
        last_completed_ratio=last,
        pause_start_sec=pause_start,
        pause_sec=pause_end - pause_start,
        criterion_sec=pause_criterion_sec,
        method="pause_criterion" if ratios else "no_completions",
    )


# ---------------------------------------------------------------------------
# IRT-within-current-step (live) breakpoint estimate
# ---------------------------------------------------------------------------


IRTBreakpointStatus = Literal["active", "approaching", "reached", "insufficient_data"]


@dataclass(frozen=True)
class IRTBreakpointResult:
    """Live break-point estimate using the IRT-within-current-step criterion.

    Complementary to :class:`BreakpointResult` (terminal-pause): this
    method works on an ongoing session without knowing the session end
    time, and reports a four-level status suitable for a live
    dashboard indicator.

    Attributes
    ----------
    breakpoint_reached : bool
        True when any IRT inside the current (incomplete) ratio step
        exceeds ``irt_threshold_sec``.
    last_irt_sec : float | None
        Most recent IRT (s) within the current step, or ``None`` when
        fewer than two responses have occurred since the last
        reinforcer.
    irt_threshold_sec : float
        IRT threshold used to declare the behavioural break point.
    last_completed_ratio : int
        Ratio requirement of the last completed step (BP-2).
    current_requirement : int
        Estimated ratio requirement for the current step. Pass ``0``
        if unknown.
    n_completed : int
        Total reinforcers delivered in this session so far.
    status : "active" | "approaching" | "reached" | "insufficient_data"
        Coarse-grained dashboard label.
    """

    breakpoint_reached: bool
    last_irt_sec: float | None
    irt_threshold_sec: float
    last_completed_ratio: int
    current_requirement: int
    n_completed: int
    status: IRTBreakpointStatus


def estimate_irt_breakpoint(
    response_times: Sequence[float],
    reinforcement_times: Sequence[float],
    *,
    irt_threshold_sec: float = _DEFAULT_IRT_THRESHOLD_SEC,
    last_completed_ratio: int = 0,
    current_requirement: int = 0,
) -> IRTBreakpointResult:
    """Estimate live break-point status from IRTs in the current ratio step.

    Inspects responses that occurred *after* the most recent
    reinforcement (or all responses, if no reinforcement has been
    delivered yet) and computes their IRTs. Declares
    ``breakpoint_reached`` when any of those IRTs is at least
    ``irt_threshold_sec``.

    Both ``response_times`` and ``reinforcement_times`` MUST be sorted
    ascending.

    Parameters
    ----------
    response_times : sequence of float
        Response timestamps (seconds), sorted ascending.
    reinforcement_times : sequence of float
        Reinforcement-delivery timestamps (seconds), sorted ascending.
    irt_threshold_sec : float, default 60.0
        IRT threshold (s) used to declare the break point. The 60 s
        default is a module choice with no cited source; set it to the
        criterion of the procedure being analysed (for example 300 s for
        Rickard et al., 2009, or 900 s for Hodos & Kalman, 1963).
    last_completed_ratio : int, default 0
        Ratio requirement of the last completed step. Reported in the
        result for dashboard display; not used in the calculation.
    current_requirement : int, default 0
        Expected response requirement of the current step, e.g. from
        :func:`session_analyzer.analytics.pr_schedule.classify_pr_schedule`.
        Reported in the result; not used in the calculation.

    Returns
    -------
    IRTBreakpointResult

    Raises
    ------
    ValueError
        If ``irt_threshold_sec`` is not positive.
    """
    if irt_threshold_sec <= 0.0:
        raise ValueError(
            f"irt_threshold_sec must be positive, got {irt_threshold_sec}"
        )

    n_completed = len(reinforcement_times)
    last_rf = reinforcement_times[-1] if reinforcement_times else None
    if last_rf is not None:
        current = [t for t in response_times if t > last_rf]
    else:
        current = list(response_times)

    if len(current) < 2:
        return IRTBreakpointResult(
            breakpoint_reached=False,
            last_irt_sec=None,
            irt_threshold_sec=irt_threshold_sec,
            last_completed_ratio=last_completed_ratio,
            current_requirement=current_requirement,
            n_completed=n_completed,
            status="insufficient_data",
        )

    irts = [b - a for a, b in zip(current, current[1:], strict=False) if b > a]
    if not irts:
        return IRTBreakpointResult(
            breakpoint_reached=False,
            last_irt_sec=None,
            irt_threshold_sec=irt_threshold_sec,
            last_completed_ratio=last_completed_ratio,
            current_requirement=current_requirement,
            n_completed=n_completed,
            status="insufficient_data",
        )

    last_irt = irts[-1]
    breakpoint_reached = any(irt >= irt_threshold_sec for irt in irts)
    if breakpoint_reached:
        status: IRTBreakpointStatus = "reached"
    elif last_irt >= irt_threshold_sec * _APPROACHING_FACTOR:
        status = "approaching"
    else:
        status = "active"

    return IRTBreakpointResult(
        breakpoint_reached=breakpoint_reached,
        last_irt_sec=last_irt,
        irt_threshold_sec=irt_threshold_sec,
        last_completed_ratio=last_completed_ratio,
        current_requirement=current_requirement,
        n_completed=n_completed,
        status=status,
    )
