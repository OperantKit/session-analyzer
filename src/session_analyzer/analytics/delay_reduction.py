"""Delay-reduction prediction of concurrent-chains choice (Fantino, 1969).

In concurrent chains, responses during the initial links produce entry into
one of two terminal links, and responses there produce the reinforcer. The
*delay-reduction hypothesis* states that the initial-link responses divide as
the two terminal links divide the reduction in expected time to
reinforcement that their onset signals. With ``t_L`` and ``t_R`` the expected
times from the onset of each terminal link and ``T`` the one from the onset of
the initial links (Fantino, 1969, Equation 2),

    P(left) = (T - t_L) / ((T - t_L) + (T - t_R))    when t_L < T and t_R < T
            = 1                                      when t_L < T and t_R > T
            = 0                                      when t_L > T and t_R < T

At ``t_L = T`` or ``t_R = T``, which the article does not cover, the first line
gives the same value as the other two.

``T`` is the expected time in the initial links plus that in the terminal
links, each weighted by its share of the entries. For initial links with mean
intervals ``i_L`` and ``i_R`` (Squires & Fantino, 1971),

    T = 1 / (1 / i_L + 1 / i_R) + p * t_L + (1 - p) * t_R,
    p = i_R / (i_L + i_R)

What the prediction leaves out:

- ``T`` is computed from the programmed intervals. It assumes that the subject
  responds on both keys often enough to produce the entries about when they
  are set up, and it does not include the duration of the reinforcer.
- Equal terminal links predict 0.5 whatever the initial links are. Squires and
  Fantino (1971) weight each term by the rate of primary reinforcement on its
  key for that reason; **their Equation 3 is not implemented here.**

:mod:`~session_analyzer.analytics.concurrent_chains` gives the prediction of
the hyperbolic-decay model for the same procedure.

References
----------
Fantino, E. (1969). Choice and rate of reinforcement. *Journal of the
    Experimental Analysis of Behavior*, *12*(5), 723-730.
    https://doi.org/10.1901/jeab.1969.12-723

Squires, N., & Fantino, E. (1971). A model for choice in simple concurrent
    and concurrent-chains schedules. *Journal of the Experimental Analysis of
    Behavior*, *15*(1), 27-38. https://doi.org/10.1901/jeab.1971.15-27
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class DelayReductionPrediction:
    """Observed initial-link choice next to the delay-reduction prediction.

    Attributes
    ----------
    time_to_reinforcement : float
        ``T``, the expected time to reinforcement from the onset of the
        initial links.
    reduction_left, reduction_right : float
        ``T - t_L`` and ``T - t_R``. Negative when the onset of that terminal
        link signals a longer time to reinforcement than the initial links do.
    predicted_proportion_left : float
        Equation 2 of Fantino (1969).
    observed_proportion_left : float or None
        Proportion of the initial-link responses made on the left; ``None``
        when there are no responses.
    deviation : float or None
        ``observed - predicted``; ``None`` when there are no responses.
    """

    time_to_reinforcement: float
    reduction_left: float
    reduction_right: float
    predicted_proportion_left: float
    observed_proportion_left: float | None
    deviation: float | None


def expected_time_to_reinforcement(
    *,
    left_initial: float,
    right_initial: float,
    left_terminal: float,
    right_terminal: float,
) -> float:
    """Expected time to reinforcement from the onset of the initial links (``T``).

    Parameters
    ----------
    left_initial, right_initial : float
        Mean interval of each initial link (finite, positive).
    left_terminal, right_terminal : float
        Expected time from the onset of each terminal link to the reinforcer
        (finite, non-negative), in the same unit: the mean interval when the
        link is a VI schedule.

    Raises
    ------
    ValueError
        If an argument is outside its range.
    """
    for name, value in (("left_initial", left_initial), ("right_initial", right_initial)):
        if not (math.isfinite(value) and value > 0.0):
            raise ValueError(f"{name} must be finite and positive, got {value}")
    for name, value in (("left_terminal", left_terminal), ("right_terminal", right_terminal)):
        if not (math.isfinite(value) and value >= 0.0):
            raise ValueError(f"{name} must be finite and non-negative, got {value}")

    p_left = right_initial / (left_initial + right_initial)
    initial = left_initial * p_left  # = 1 / (1 / left_initial + 1 / right_initial)
    return initial + p_left * left_terminal + (1.0 - p_left) * right_terminal


def predict_delay_reduction_choice(
    *,
    left_initial: float,
    right_initial: float,
    left_terminal: float,
    right_terminal: float,
    left_responses: int,
    right_responses: int,
) -> DelayReductionPrediction:
    """Compare initial-link choice with the delay-reduction prediction.

    Parameters
    ----------
    left_initial, right_initial, left_terminal, right_terminal : float
        As in :func:`expected_time_to_reinforcement`.
    left_responses, right_responses : int
        Responses on each key during the initial links, including the ones that
        produce an entry. Responses during the terminal links do not count.

    Raises
    ------
    ValueError
        If a time is outside its range, a response count is negative, or the
        initial links are too short next to the terminal links for ``T`` to
        differ from them in floating point.
    """
    if left_responses < 0 or right_responses < 0:
        raise ValueError("response counts must be non-negative")
    time = expected_time_to_reinforcement(
        left_initial=left_initial,
        right_initial=right_initial,
        left_terminal=left_terminal,
        right_terminal=right_terminal,
    )
    reduction_left = time - left_terminal
    reduction_right = time - right_terminal
    # The three cases of Equation 2 in one. T exceeds the shorter terminal
    # link, so at least one of the two terms is positive.
    gain_left = max(reduction_left, 0.0)
    gain_right = max(reduction_right, 0.0)
    if gain_left == 0.0 and gain_right == 0.0:
        raise ValueError("the initial links are too short next to the terminal links")
    predicted = gain_left / (gain_left + gain_right)

    total = left_responses + right_responses
    observed = left_responses / total if total > 0 else None
    return DelayReductionPrediction(
        time_to_reinforcement=time,
        reduction_left=reduction_left,
        reduction_right=reduction_right,
        predicted_proportion_left=predicted,
        observed_proportion_left=observed,
        deviation=None if observed is None else observed - predicted,
    )
