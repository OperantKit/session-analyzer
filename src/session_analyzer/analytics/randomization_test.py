"""Randomization test for single-case phase designs (AB, ABA, ABAB, ...).

In a randomized phase design the sessions at which the condition changes are
drawn at random from a set of admissible assignments. The test keeps the
observed values in their order, computes the test statistic for every
admissible assignment, and reports the proportion of assignments whose
statistic is at least as large as the observed one (Bulté & Onghena, 2008;
Heyvaert & Onghena, 2014; Michiels & Onghena, 2019)::

    p = #{assignments with statistic >= observed} / #{assignments}

The observed assignment is one of them, so ``p`` is never 0.

The p value rests on the random draw and on nothing else. When the change was
not drawn at random (for example, the intervention began once the baseline
looked stable), the same proportion has no probabilistic basis and can only be
read as a description of where the observed change stands among the other
assignments (Bulté & Onghena, 2009). This module cannot see from the data
whether a draw took place, so ``randomized`` is a required argument, and
``p_value`` is ``None`` when it is ``False``.

Assignments
-----------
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

The set must be the one that the start was drawn from, so it has no default.

Statistic
---------
``"phase_means"`` (default)
    Mean of the B phase means minus mean of the A phase means. The statistic
    of the articles for ABAB, the difference between the *sums* of the phase
    means, is twice this value and gives the same p value.
``"pooled_means"``
    Mean of all B sessions minus mean of all A sessions. It equals
    ``"phase_means"`` for AB. In longer designs it weights phases by their
    length and can give another p value.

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
import operator
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import combinations, groupby
from typing import Any, Literal

import numpy as np
import numpy.typing as npt

from .single_case import SingleCaseSeries, _resolve_labels

PhaseStatistic = Literal["phase_means", "pooled_means"]

_STATISTICS: tuple[str, ...] = ("phase_means", "pooled_means")

_Ints = npt.NDArray[np.int64]
_Floats = npt.NDArray[np.float64]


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
        ``"start_points"``.
    statistic : str
        ``"phase_means"`` or ``"pooled_means"``.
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
    if not isinstance(randomized, (bool, np.bool_)):
        raise ValueError(f"randomized must be True or False, got {randomized!r}")
    if not isinstance(two_sided, (bool, np.bool_)):
        raise ValueError(f"two_sided must be True or False, got {two_sided!r}")
    if statistic not in _STATISTICS:
        raise ValueError(f"statistic must be one of {_STATISTICS!r}, got {statistic!r}")
    if (min_phase_length is None) == (start_points is None):
        raise ValueError("give exactly one of min_phase_length or start_points")
    max_exhaustive = _as_int(max_exhaustive, "max_exhaustive", 1)
    n_samples = _as_int(n_samples, "n_samples", 2)
    seed = _as_int(seed, "seed", 0)

    changes = _observed_changes(series, a, b)
    n = len(series.values)
    scheme: _MinLength | _StartPoints
    if start_points is not None:
        scheme = _StartPoints.checked(start_points, changes, n)
    else:
        scheme = _MinLength.checked(min_phase_length, changes, n)

    exhaustive = scheme.size <= max_exhaustive
    if exhaustive:
        reference = scheme.all()
    else:
        drawn = scheme.draw(n_samples - 1, np.random.default_rng(seed))
        reference = np.vstack([np.array([changes], dtype=np.int64), drawn])

    observed, proportion = _compare(series, changes, reference, statistic, bool(two_sided))
    return RandomizationTest(
        observed=observed,
        reference_proportion=proportion,
        p_value=proportion if randomized else None,
        n_assignments=scheme.size,
        n_evaluated=len(reference),
        exhaustive=exhaustive,
        seed=None if exhaustive else seed,
        scheme=scheme.name,
        statistic=statistic,
        two_sided=bool(two_sided),
        randomized=bool(randomized),
    )


# --------------------------------------------------------------------------
# Sets of assignments. An assignment is the tuple of the 0-based indices at
# which a new phase begins; a set is an array with one assignment per row.
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class _MinLength:
    """Every phase has at least ``shortest`` sessions.

    The assignments correspond one to one to the ways of choosing
    ``n_changes`` out of ``slots`` positions: taking ``shortest - 1`` sessions
    out of every phase leaves phases of at least one session.
    """

    n_changes: int
    shortest: int
    slots: int
    name: str = "min_phase_length"

    @classmethod
    def checked(cls, min_phase_length: Any, changes: tuple[int, ...], n: int) -> _MinLength:
        shortest = _as_int(min_phase_length, "min_phase_length", 1)
        lengths = [j - i for i, j in zip((0, *changes), (*changes, n), strict=True)]
        if min(lengths) < shortest:
            raise ValueError(
                f"the observed phases have {lengths} sessions; one is shorter than "
                f"min_phase_length={shortest}, so the design was not drawn from this set"
            )
        phases = len(lengths)
        return cls(len(changes), shortest, n - phases * shortest + phases - 1)

    @property
    def size(self) -> int:
        return math.comb(self.slots, self.n_changes)

    def _changes(self, chosen: _Ints) -> _Ints:
        order = np.arange(self.n_changes, dtype=np.int64)
        return chosen - order + (order + 1) * self.shortest

    def all(self) -> _Ints:
        chosen = np.array(list(combinations(range(self.slots), self.n_changes)), dtype=np.int64)
        return self._changes(chosen)

    def draw(self, k: int, rng: np.random.Generator) -> _Ints:
        chosen = np.array(
            [rng.choice(self.slots, self.n_changes, replace=False) for _ in range(k)],
            dtype=np.int64,
        )
        return self._changes(np.sort(chosen, axis=1))


@dataclass(frozen=True)
class _StartPoints:
    """B begins at one of the listed sessions."""

    starts: tuple[int, ...]
    name: str = "start_points"

    @classmethod
    def checked(
        cls, start_points: Sequence[int], changes: tuple[int, ...], n: int
    ) -> _StartPoints:
        if len(changes) != 1:
            raise ValueError(
                f"start_points needs a design with two phases (AB), got {len(changes) + 1} phases"
            )
        if not isinstance(start_points, Iterable):
            raise ValueError(f"start_points must be a list of sessions, got {start_points!r}")
        points = tuple(_as_int(s, "start_points", 2) for s in start_points)
        if not points or len(set(points)) != len(points) or max(points) > n:
            raise ValueError(f"start_points must be distinct sessions from 2 to {n}")
        if changes[0] + 1 not in points:
            raise ValueError(
                f"B began at session {changes[0] + 1}, which is not one of start_points"
            )
        return cls(tuple(s - 1 for s in points))

    @property
    def size(self) -> int:
        return len(self.starts)

    def all(self) -> _Ints:
        return np.array(self.starts, dtype=np.int64)[:, None]

    def draw(self, k: int, rng: np.random.Generator) -> _Ints:
        return rng.choice(np.array(self.starts, dtype=np.int64), size=k)[:, None]


def _observed_changes(
    series: SingleCaseSeries,
    a: str | Sequence[str] | None,
    b: str | Sequence[str] | None,
) -> tuple[int, ...]:
    """0-based indices at which the condition changes; checks that A comes first."""
    a_labels, b_labels = _resolve_labels(series, a, b)
    others = sorted(set(series.phases) - set(a_labels) - set(b_labels))
    if others:
        raise ValueError(
            f"phases {others!r} are in neither a={a_labels!r} nor b={b_labels!r}; "
            "name the labels of both conditions"
        )
    runs = [
        (condition, len(list(group)))
        for condition, group in groupby(label in b_labels for label in series.phases)
    ]
    if len(runs) < 2:
        raise ValueError("the series needs sessions under both conditions")
    if runs[0][0]:
        raise ValueError("the first phase must be a phase of condition a")
    ends = np.cumsum([length for _, length in runs])
    return tuple(int(e) for e in ends[:-1])


# --------------------------------------------------------------------------
# Statistic
# --------------------------------------------------------------------------


def _compare(
    series: SingleCaseSeries,
    changes: tuple[int, ...],
    reference: _Ints,
    statistic: str,
    two_sided: bool,
) -> tuple[float, float]:
    """(observed statistic, proportion of ``reference`` that is at least as large).

    Statistics that are equal in exact arithmetic can differ in the last
    digits, so values within the rounding error of the observed one count as
    ties. That error comes from storing the values and from the running sum
    of ``n`` distances, each at most ``n`` times the largest one. Distances
    from the first value are averaged instead of the values: the statistic is
    the same, and a large common level costs no precision.
    """
    with np.errstate(over="ignore", invalid="ignore"):
        values = np.array(series.values, dtype=np.float64)
        distances = values - values[0]
        if series.improvement == "decrease":
            distances = -distances
        row = np.array([changes], dtype=np.int64)
        observed = _statistics(distances, row, statistic)
        others = _statistics(distances, reference, statistic)
    n = len(values)
    largest = float(np.abs(values).max()) + n * n * float(np.abs(distances).max())
    if not (math.isfinite(largest) and np.isfinite(observed).all() and np.isfinite(others).all()):
        raise ValueError("values are too large to average")
    tolerance = 4 * float(np.finfo(np.float64).eps) * largest
    if two_sided:
        observed, others = np.abs(observed), np.abs(others)
    count = int(np.count_nonzero(others >= observed[0] - tolerance))
    return float(observed[0]), count / len(reference)


def _statistics(values: _Floats, changes: _Ints, statistic: str) -> _Floats:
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


def _as_int(value: Any, name: str, smallest: int) -> int:
    try:
        number = operator.index(value)
    except TypeError:
        number = None
    if number is None or isinstance(value, (bool, np.bool_)) or number < smallest:
        raise ValueError(f"{name} must be an integer of at least {smallest}, got {value!r}")
    return number
