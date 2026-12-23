"""Randomization tests for single-case designs.

``phase_randomization_test``
    The sessions at which the condition changes were drawn (AB, ABA, ABAB, ...).
``alternating_randomization_test``
    The condition of each session was drawn.
``multiple_baseline_randomization_test``
    The start of B in each series, the order of the series, or both were drawn.

The assignment is drawn from a set of admissible ones. The test keeps the
observed values in their order, computes the test statistic for every
admissible assignment, and reports the proportion of assignments whose
statistic is at least as large as the observed one (Bulté & Onghena, 2008;
Heyvaert & Onghena, 2014; Michiels & Onghena, 2019)::

    p = #{assignments with statistic >= observed} / #{assignments}

The observed assignment is one of them, so ``p`` is never 0.

The p value rests on the random draw and on nothing else. When the assignment
was not drawn at random (for example, the intervention began once the baseline
looked stable), the same proportion has no probabilistic basis and can only be
read as a description of where the observed change stands among the other
assignments (Bulté & Onghena, 2009). This module cannot see from the data
whether a draw took place, so ``randomized`` is a required argument, and
``p_value`` is ``None`` when it is ``False``.

The set must be the one that the assignment was drawn from, so it has no
default.

Phase designs
-------------
``min_phase_length=n``
    All ways to place the ``p - 1`` changes among ``N`` sessions so that each
    of the ``p`` phases has at least ``n`` sessions. There are
    ``C(N - p*n + p - 1, p - 1)`` of them: ``N - 2n + 1`` for AB and
    ``C(N - 4n + 3, 3)`` for ABAB.
``start_points=(...)``
    The listed sessions at which B could have begun (AB only, counted from 1).
    Use it when the start was drawn from a list. A start drawn after the
    baseline became stable also belongs here, provided that this procedure was
    decided in advance and the start was then drawn at random from the
    remaining sessions (Heyvaert & Onghena, 2014).

The statistic is one of:

``"phase_means"`` (default)
    Mean of the B phase means minus mean of the A phase means. The statistic
    of the articles for ABAB, the difference between the *sums* of the phase
    means, is twice this value and gives the same p value.
``"pooled_means"``
    Mean of all B sessions minus mean of all A sessions. It equals
    ``"phase_means"`` for AB. In longer designs it weights phases by their
    length and can give another p value.

Alternating designs
-------------------
The numbers of A and B sessions are those observed (Heyvaert & Onghena, 2014).

``"complete"``
    Every order of the ``N_A`` A and ``N_B`` B sessions:
    ``C(N_A + N_B, N_A)`` sequences.
``"blocks"``
    Sessions 1-2, 3-4, ... are pairs with one session of each condition, and
    the order within each pair was drawn: ``2 ** (N / 2)`` sequences.
``"restricted"``
    The orders of ``"complete"`` with at most ``max_consecutive`` sessions of
    the same condition in a row.

The statistic is the mean of all B sessions minus the mean of all A sessions.

Multiple-baseline designs
-------------------------
Each of ``m`` series is an AB design (Bulté & Onghena, 2009, who describe the
procedures of the authors that name the schemes).

``"wampold_worsham"``
    The start points are fixed, one for each place in the staggered design,
    and the series were assigned to them at random: ``m!`` assignments.
``"marascuilo_busk"``
    The start of each series was drawn from its own list, independently of
    the others: the product of the lengths of the lists.
``"koehler_levin"``
    Both: a start was drawn from the list of each place, and the series were
    assigned to the places at random: ``m!`` times that product. If lists
    share a session, an assignment that can be drawn in several ways counts
    that many times, as in the example of Bulté and Onghena (2009).

The statistic is the mean over the series of (mean of B - mean of A).

All designs
-----------
With ``improvement="decrease"`` the sign is reversed, so a positive statistic
is always an improvement. ``two_sided=True`` uses the absolute value.

Large sets
----------
Up to ``max_exhaustive`` assignments are all evaluated. A larger set is
sampled: ``p`` is the proportion among the observed assignment and
``n_samples - 1`` randomly drawn ones, as in the example of Tanious and
Onghena (2019) with 999 drawn assignments. This module draws uniformly and
with replacement. ``exhaustive`` in the result says which was done.

References
----------
Bulté, I., & Onghena, P. (2008). An R package for single-case randomization
tests. *Behavior Research Methods, 40*(2), 467-478.
https://doi.org/10.3758/BRM.40.2.467

Bulté, I., & Onghena, P. (2009). Randomization tests for multiple-baseline
designs: An extension of the SCRT-R package. *Behavior Research Methods,
41*(2), 477-485. https://doi.org/10.3758/BRM.41.2.477

Heyvaert, M., & Onghena, P. (2014). Randomization tests for single-case
experiments: State of the art, state of the science, and state of the
application. *Journal of Contextual Behavioral Science, 3*(1), 51-64.
https://doi.org/10.1016/j.jcbs.2013.10.002

Michiels, B., & Onghena, P. (2019). Randomized single-case AB phase designs:
Prospects and pitfalls. *Behavior Research Methods, 51*(6), 2454-2476.
https://doi.org/10.3758/s13428-018-1084-x

Tanious, R., & Onghena, P. (2019). Randomized single-case experimental designs
in healthcare research: What, why, and how? *Healthcare, 7*(4), 143.
https://doi.org/10.3390/healthcare7040143
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
import numpy.typing as npt

from ._randomization_sets import (
    _as_int,
    _Blocks,
    _Complete,
    _MinLength,
    _Restricted,
    _Scheme,
    _StartPoints,
    _Tiers,
)
from .single_case import SingleCaseSeries, _resolve_labels

PhaseStatistic = Literal["phase_means", "pooled_means"]
AlternatingScheme = Literal["complete", "blocks", "restricted"]
MultipleBaselineScheme = Literal["wampold_worsham", "marascuilo_busk", "koehler_levin"]

_STATISTICS: tuple[str, ...] = ("phase_means", "pooled_means")
_ALTERNATING: tuple[str, ...] = ("complete", "blocks", "restricted")
_MULTIPLE_BASELINE: tuple[str, ...] = ("wampold_worsham", "marascuilo_busk", "koehler_levin")

_Ints = npt.NDArray[np.int64]
_Floats = npt.NDArray[np.float64]
_Bools = npt.NDArray[np.bool_]


@dataclass(frozen=True)
class RandomizationTest:
    """Result of a randomization test.

    Attributes
    ----------
    observed : float
        Statistic of the observed assignment. Positive is an improvement;
        with ``two_sided`` it is the absolute value.
    reference_proportion : float
        Proportion of the evaluated assignments whose statistic is at least
        ``observed``.
    p_value : float or None
        ``reference_proportion`` when the assignment was randomized,
        otherwise ``None``.
    n_assignments : int
        Number of admissible assignments, also when only a sample of them
        was evaluated.
    n_evaluated : int
        Number of assignments evaluated, including the observed one.
    exhaustive : bool
        True when every admissible assignment was evaluated, False when they
        were sampled.
    seed : int or None
        Seed of the sample; ``None`` when ``exhaustive``.
    scheme : str
        How the set of assignments was defined: ``"min_phase_length"`` or
        ``"start_points"`` for phase designs, otherwise the ``scheme`` given.
    statistic : str
        ``"phase_means"``, ``"pooled_means"`` or, for multiple baselines,
        ``"mean_of_series_differences"``.
    two_sided : bool
        Whether changes in both directions count.
    randomized : bool
        The caller's statement that the assignment was drawn at random.
    """

    observed: float
    reference_proportion: float
    p_value: float | None
    n_assignments: int
    n_evaluated: int
    exhaustive: bool
    seed: int | None
    scheme: str
    statistic: str
    two_sided: bool
    randomized: bool

    @property
    def smallest_p(self) -> float:
        """``1 / n_evaluated``: no data can give a smaller p value.

        A design with fewer than 20 assignments cannot reach .05.
        """
        return 1 / self.n_evaluated


def phase_randomization_test(
    series: SingleCaseSeries,
    *,
    randomized: bool,
    min_phase_length: int | None = None,
    start_points: Sequence[int] | None = None,
    a: str | Sequence[str] | None = None,
    b: str | Sequence[str] | None = None,
    statistic: PhaseStatistic = "phase_means",
    two_sided: bool = False,
    max_exhaustive: int = 50_000,
    n_samples: int = 10_000,
    seed: int = 0,
) -> RandomizationTest:
    """Randomization test of an AB, ABA, ABAB, ... design.

    Parameters
    ----------
    series : SingleCaseSeries
        One case. Its ``improvement`` sets the direction of the one-sided
        test. A phase is a run of sessions under the same condition.
    randomized : bool
        True only if the sessions at which the condition changed were drawn
        at random from the set given by ``min_phase_length`` or
        ``start_points``. With False no p value is returned, only
        ``reference_proportion``.
    min_phase_length, start_points
        The set the draw was made from; give exactly one (see the module
        docstring). ``start_points`` counts sessions from 1.
    a, b
        Labels of the two conditions, as in
        :func:`~session_analyzer.analytics.nonoverlap`. Numbered phases need
        both: ``a=("A1", "A2"), b=("B1", "B2")``. Every session must belong
        to one of the two. With ``a`` omitted, the first label of the series
        is A, whatever its name.
    statistic, two_sided, max_exhaustive, n_samples, seed
        See the module docstring.

    Raises
    ------
    ValueError
        If the observed assignment is not in the set (a phase is shorter than
        ``min_phase_length``, or B did not begin at one of ``start_points``),
        if the set is not given exactly once, or if an argument is not valid.
    """
    options = _Options.checked(randomized, two_sided, max_exhaustive, n_samples, seed)
    if statistic not in _STATISTICS:
        raise ValueError(f"statistic must be one of {_STATISTICS!r}, got {statistic!r}")
    if (min_phase_length is None) == (start_points is None):
        raise ValueError("give exactly one of min_phase_length or start_points")
    changes = _observed_changes(series, a, b)
    n = len(series.values)
    scheme: _Scheme
    if start_points is not None:
        scheme = _StartPoints.checked(start_points, changes, n)
    else:
        scheme = _MinLength.checked(min_phase_length, changes, n)
    distances, scale = _distances(series)
    return _evaluate(
        scheme,
        np.array(changes, dtype=np.int64),
        lambda rows: _phase_statistics(distances, rows, statistic),
        scale,
        statistic,
        options,
    )


def alternating_randomization_test(
    series: SingleCaseSeries,
    *,
    randomized: bool,
    scheme: AlternatingScheme,
    a: str | Sequence[str],
    b: str | Sequence[str],
    max_consecutive: int | None = None,
    two_sided: bool = False,
    max_exhaustive: int = 50_000,
    n_samples: int = 10_000,
    seed: int = 0,
) -> RandomizationTest:
    """Randomization test of a design whose condition was drawn for each session.

    Parameters
    ----------
    series : SingleCaseSeries
        One case. ``phases`` holds the condition of each session, and
        ``improvement`` sets the direction of the one-sided test.
    randomized : bool
        True only if the sequence of conditions was drawn at random from the
        set given by ``scheme``. With False no p value is returned, only
        ``reference_proportion``.
    scheme : ``"complete"``, ``"blocks"`` or ``"restricted"``
        The set the sequence was drawn from (see the module docstring).
    a, b
        Labels of the two conditions. They have no default: which condition
        comes first is a result of the draw, so it cannot tell which is A.
    max_consecutive : int, optional
        Largest number of sessions in a row under the same condition; needed
        for ``"restricted"`` and not accepted otherwise.
    two_sided, max_exhaustive, n_samples, seed
        See the module docstring.

    Raises
    ------
    ValueError
        If the observed sequence is not in the set, or if an argument is not
        valid.
    """
    if scheme not in _ALTERNATING:
        raise ValueError(f"scheme must be one of {_ALTERNATING!r}, got {scheme!r}")
    if (max_consecutive is None) == (scheme == "restricted"):
        raise ValueError('max_consecutive is needed for scheme="restricted" and only there')
    if a is None or b is None:
        raise ValueError("a and b must name the labels of the two conditions")
    options = _Options.checked(randomized, two_sided, max_exhaustive, n_samples, seed)
    is_b = _is_b(series, a, b)
    sequences: _Scheme
    if scheme == "complete":
        sequences = _Complete(tuple(is_b.tolist()))
    elif scheme == "blocks":
        sequences = _Blocks.checked(is_b)
    else:
        sequences = _Restricted.checked(max_consecutive, is_b)
    distances, scale = _distances(series)
    n_b = int(is_b.sum())
    n_a = len(is_b) - n_b

    def difference(rows: _Bools) -> _Floats:
        result: _Floats = rows @ distances / n_b - ~rows @ distances / n_a
        return result

    return _evaluate(sequences, is_b, difference, scale, "pooled_means", options)


def multiple_baseline_randomization_test(
    series: Sequence[SingleCaseSeries],
    *,
    randomized: bool,
    scheme: MultipleBaselineScheme,
    start_points: Sequence[Sequence[int]] | None = None,
    a: str | Sequence[str] | None = None,
    b: str | Sequence[str] | None = None,
    two_sided: bool = False,
    max_exhaustive: int = 50_000,
    n_samples: int = 10_000,
    seed: int = 0,
) -> RandomizationTest:
    """Randomization test of a multiple-baseline design.

    Parameters
    ----------
    series : sequence of SingleCaseSeries
        Two or more AB series (participants, behaviors or settings). Each is
        read in the direction of its own ``improvement``.
    randomized : bool
        True only if the assignment was drawn at random as ``scheme`` says.
        With False no p value is returned, only ``reference_proportion``.
    scheme : ``"wampold_worsham"``, ``"marascuilo_busk"`` or ``"koehler_levin"``
        What was drawn (see the module docstring). The first and the last
        move a start point from one series to another, so all series need the
        same number of sessions.
    start_points
        For each series, in the same order, the sessions at which B could have
        begun, counted from 1. With ``"koehler_levin"`` this is the list of
        the place that the series was assigned to. Not accepted for
        ``"wampold_worsham"``, whose start points are the observed ones.
    a, b
        Labels of the two conditions, the same for every series. If omitted,
        they are read from the first series as in
        :func:`phase_randomization_test`.
    two_sided, max_exhaustive, n_samples, seed
        See the module docstring. ``two_sided`` takes the absolute value of
        the mean over the series, not of each series, so changes in opposite
        directions cancel. (The statistic ``|A-B|`` of SCRT averages the
        absolute values and can differ.)

    Raises
    ------
    ValueError
        If a start is not in the list of its series, if a series is not an AB
        design, or if an argument is not valid.
    """
    if scheme not in _MULTIPLE_BASELINE:
        raise ValueError(f"scheme must be one of {_MULTIPLE_BASELINE!r}, got {scheme!r}")
    if (start_points is None) != (scheme == "wampold_worsham"):
        raise ValueError(
            'start_points is needed for "marascuilo_busk" and "koehler_levin", and is not '
            'accepted for "wampold_worsham"'
        )
    options = _Options.checked(randomized, two_sided, max_exhaustive, n_samples, seed)
    cases = tuple(series) if isinstance(series, Iterable) else ()
    if not cases or not all(isinstance(case, SingleCaseSeries) for case in cases):
        raise ValueError("series must be a list of SingleCaseSeries")
    if len(cases) < 2:
        raise ValueError("a multiple-baseline design needs at least two series")
    a_labels, b_labels = _resolve_labels(cases[0], a, b)
    changes = [_observed_changes(case, a_labels, b_labels) for case in cases]
    tiers = _Tiers.checked(scheme, start_points, changes, [len(c.values) for c in cases])

    scaled = [_distances(case) for case in cases]
    # Difference of each series for every start point, looked up by row.
    tables = [_differences_by_start(distances) for distances, _ in scaled]

    def mean_difference(rows: _Ints) -> _Floats:
        columns = [table[rows[:, k]] for k, table in enumerate(tables)]
        result: _Floats = np.mean(columns, axis=0)
        return result

    # The sum over the series adds one rounding error for each of them.
    scale = sum(size + len(cases) * float(np.abs(d).max()) for d, size in scaled) / len(cases)
    observed = np.array([at for (at,) in changes], dtype=np.int64)
    return _evaluate(tiers, observed, mean_difference, scale, "mean_of_series_differences", options)


def _is_b(
    series: SingleCaseSeries,
    a: str | Sequence[str] | None,
    b: str | Sequence[str] | None,
) -> _Bools:
    """Whether each session is under B; every session must be under A or B."""
    a_labels, b_labels = _resolve_labels(series, a, b)
    others = sorted(set(series.phases) - set(a_labels) - set(b_labels))
    if others:
        raise ValueError(
            f"phases {others!r} are in neither a={a_labels!r} nor b={b_labels!r}; "
            "name the labels of both conditions"
        )
    is_b = np.array([label in b_labels for label in series.phases], dtype=np.bool_)
    if is_b.all() or not is_b.any():
        raise ValueError("the series needs sessions under both conditions")
    return is_b


def _observed_changes(
    series: SingleCaseSeries,
    a: str | Sequence[str] | None,
    b: str | Sequence[str] | None,
) -> tuple[int, ...]:
    """0-based indices at which the condition changes; checks that A comes first."""
    is_b = _is_b(series, a, b)
    if is_b[0]:
        raise ValueError("the first phase must be a phase of condition a")
    return tuple(int(i) + 1 for i in np.flatnonzero(is_b[1:] != is_b[:-1]))


# --------------------------------------------------------------------------
# Statistic
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class _Options:
    """Arguments that every test takes."""

    randomized: bool
    two_sided: bool
    max_exhaustive: int
    n_samples: int
    seed: int

    @classmethod
    def checked(
        cls, randomized: Any, two_sided: Any, max_exhaustive: Any, n_samples: Any, seed: Any
    ) -> _Options:
        for name, value in (("randomized", randomized), ("two_sided", two_sided)):
            if not isinstance(value, (bool, np.bool_)):
                raise ValueError(f"{name} must be True or False, got {value!r}")
        return cls(
            bool(randomized),
            bool(two_sided),
            _as_int(max_exhaustive, "max_exhaustive", 1),
            _as_int(n_samples, "n_samples", 2),
            _as_int(seed, "seed", 0),
        )


def _evaluate(
    scheme: _Scheme,
    assignment: npt.NDArray[Any],
    statistics: Callable[[npt.NDArray[Any]], _Floats],
    scale: float,
    statistic: str,
    options: _Options,
) -> RandomizationTest:
    """Compare the observed assignment with all, or a sample, of ``scheme``.

    Statistics that are equal in exact arithmetic can differ in the last
    digits, so values within the rounding error of the observed one count as
    ties. ``scale`` bounds that error in units of the machine epsilon.
    """
    exhaustive = scheme.size <= options.max_exhaustive
    if exhaustive:
        reference = scheme.all()
    else:
        drawn = scheme.draw(options.n_samples - 1, np.random.default_rng(options.seed))
        reference = np.vstack([assignment[None, :], drawn])
    with np.errstate(over="ignore", invalid="ignore"):
        observed = statistics(assignment[None, :])
        others = statistics(reference)
    if not (math.isfinite(scale) and np.isfinite(observed).all() and np.isfinite(others).all()):
        raise ValueError("values are too large to average")
    tolerance = 4 * float(np.finfo(np.float64).eps) * scale
    if options.two_sided:
        observed, others = np.abs(observed), np.abs(others)
    count = int(np.count_nonzero(others >= observed[0] - tolerance))
    proportion = count / len(reference)
    return RandomizationTest(
        observed=float(observed[0]),
        reference_proportion=proportion,
        p_value=proportion if options.randomized else None,
        n_assignments=scheme.size,
        n_evaluated=len(reference),
        exhaustive=exhaustive,
        seed=None if exhaustive else options.seed,
        scheme=scheme.name,
        statistic=statistic,
        two_sided=options.two_sided,
        randomized=options.randomized,
    )


def _distances(series: SingleCaseSeries) -> tuple[_Floats, float]:
    """Distances from the first value (positive = improvement), and their error.

    Distances are averaged instead of the values: the statistic is the same,
    and a large common level costs no precision. The error comes from storing
    the values and from the sum of ``n`` distances, each partial sum being at
    most ``n`` times the largest distance.
    """
    with np.errstate(over="ignore", invalid="ignore"):
        values = np.array(series.values, dtype=np.float64)
        distances = values - values[0]
        if series.improvement == "decrease":
            distances = -distances
        n = len(values)
        scale = float(np.abs(values).max()) + n * n * float(np.abs(distances).max())
    return distances, scale


def _differences_by_start(distances: _Floats) -> _Floats:
    """B minus A of an AB series for each 0-based start of B; 0 is not a start."""
    starts = np.arange(1, len(distances), dtype=np.int64)[:, None]
    with np.errstate(over="ignore", invalid="ignore"):
        return np.concatenate([[np.nan], _phase_statistics(distances, starts, "phase_means")])


def _phase_statistics(values: _Floats, changes: _Ints, statistic: str) -> _Floats:
    """B minus A for each row of ``changes``."""
    rows = len(changes)
    first = np.zeros((rows, 1), dtype=np.int64)
    last = np.full((rows, 1), len(values), dtype=np.int64)
    edges = np.hstack([first, changes, last])
    totals = np.concatenate([[0.0], np.cumsum(values)])
    sums = np.diff(totals[edges], axis=1)
    lengths = np.diff(edges, axis=1)
    if statistic == "pooled_means":
        a_mean = sums[:, ::2].sum(axis=1) / lengths[:, ::2].sum(axis=1)
        b_mean = sums[:, 1::2].sum(axis=1) / lengths[:, 1::2].sum(axis=1)
    else:
        means = sums / lengths
        a_mean = means[:, ::2].mean(axis=1)
        b_mean = means[:, 1::2].mean(axis=1)
    result: _Floats = b_mean - a_mean
    return result
