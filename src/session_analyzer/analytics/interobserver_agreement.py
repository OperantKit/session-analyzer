"""Interobserver agreement (IOA) between two records of the same intervals.

Two observers watch the same session, divided into the same intervals. Each
hands in one value per interval: a count of responses, or occurrence /
nonoccurrence.

From counts (Reed & Azulay, 2011):

- **Total count**: the smaller session total divided by the larger. The two
  totals can be equal although the observers recorded different responses.
- **Exact count per interval**: the proportion of intervals with the same
  count, 0 and 0 included.

From occurrence / nonoccurrence, with the intervals sorted into *both* scored
an occurrence, *neither* did, or only one did (*disagree*):

- **Interval-by-interval**: ``(both + neither) / all``.
- **Occurrence** (scored-interval): ``both / (both + disagree)``.
- **Nonoccurrence** (unscored-interval): ``neither / (neither + disagree)``.
- **Kappa**: ``(p_o - p_c) / (1 - p_c)``, where ``p_o`` is the
  interval-by-interval agreement and ``p_c`` the agreement expected if the two
  records were unrelated, given how often each observer scored an occurrence.

When both observers score few intervals, interval-by-interval agreement is high
even if they never score the same one, because most intervals are empty for
both; occurrence agreement leaves those intervals out. Nonoccurrence agreement does
the same for behavior that fills most intervals (Hawkins & Dotson, 1973).

Agreement is returned as a proportion from 0 to 1 (multiply by 100 for the
usual percentage), kappa on its own scale from -1 to 1. An index whose
denominator is 0 is not defined for those records and raises ``ValueError``;
it is not reported as 0 or 1. Records are compared by position: the first value
of one with the first value of the other.

The formula of kappa is taken from Hartmann (1977), who attributes it to Cohen
(1960).

References
----------
Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational
    and Psychological Measurement, 20*(1), 37-46.
Hartmann, D. P. (1977). Considerations in the choice of interobserver
    reliability estimates. *Journal of Applied Behavior Analysis, 10*(1),
    103-116. https://doi.org/10.1901/jaba.1977.10-103
Hawkins, R. P., & Dotson, V. A. (1973). *Reliability scores that delude: An
    Alice in Wonderland trip through the misleading characteristics of
    inter-observer agreement scores in interval recording* (ERIC ED094277).
    https://files.eric.ed.gov/fulltext/ED094277.pdf
Reed, D. D., & Azulay, R. L. (2011). A Microsoft Excel 2010 based tool for
    calculating interobserver agreement. *Behavior Analysis in Practice, 4*(2),
    45-52. https://doi.org/10.1007/BF03391783
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Set
from typing import NamedTuple, TypeVar

_V = TypeVar("_V")


class _Cells(NamedTuple):
    """The two-by-two table of two occurrence records."""

    both: int
    neither: int
    only_a: int
    only_b: int


def total_count_agreement(a: Iterable[int], b: Iterable[int]) -> float:
    """Smaller total count divided by the larger.

    Parameters
    ----------
    a, b : iterable of int
        Responses counted by each observer in each interval. For totals of the
        whole session, pass one-element records.

    Raises
    ------
    ValueError
        If the records differ in length or are empty, if a value is not a
        whole number of 0 or more, or if both totals are 0.

    Examples
    --------
    >>> total_count_agreement([3, 0, 2], [3, 1, 0])
    0.8
    """
    counts_a, counts_b = _counts(a, b)
    smaller, larger = sorted((sum(counts_a), sum(counts_b)))
    if larger == 0:
        raise ValueError("total count agreement is undefined: neither observer counted a response")
    return smaller / larger


def exact_count_agreement(a: Iterable[int], b: Iterable[int]) -> float:
    """Proportion of intervals in which both observers have the same count.

    Intervals that both observers left at 0 are agreements.

    Parameters
    ----------
    a, b : iterable of int
        Responses counted by each observer in each interval.

    Raises
    ------
    ValueError
        If the records differ in length or are empty, or if a value is not a
        whole number of 0 or more.

    Examples
    --------
    >>> exact_count_agreement([3, 0, 2, 0], [3, 1, 0, 0])
    0.5
    """
    counts_a, counts_b = _counts(a, b)
    return sum(x == y for x, y in zip(counts_a, counts_b, strict=True)) / len(counts_a)


def interval_agreement(a: Iterable[int], b: Iterable[int]) -> float:
    """Proportion of intervals that both observers scored the same way.

    Parameters
    ----------
    a, b : iterable of bool
        Occurrence (``True`` or 1) or nonoccurrence (``False`` or 0) in each
        interval.

    Raises
    ------
    ValueError
        If the records differ in length or are empty, or if a value is neither
        occurrence nor nonoccurrence.

    Examples
    --------
    >>> interval_agreement([1, 1, 0, 0], [1, 1, 1, 0])
    0.75
    """
    cells = _cells(a, b)
    return (cells.both + cells.neither) / sum(cells)


def occurrence_agreement(a: Iterable[int], b: Iterable[int]) -> float:
    """Agreement over the intervals that at least one observer scored.

    Also called scored-interval agreement.

    Parameters
    ----------
    a, b : iterable of bool
        As in :func:`interval_agreement`.

    Raises
    ------
    ValueError
        As in :func:`interval_agreement`, and if neither observer scored an
        occurrence in any interval.

    Examples
    --------
    >>> occurrence_agreement([1, 0, 0, 0], [1, 1, 0, 0])
    0.5
    """
    cells = _cells(a, b)
    scored = cells.both + cells.only_a + cells.only_b
    if scored == 0:
        raise ValueError(
            "occurrence agreement is undefined: neither observer scored an occurrence"
        )
    return cells.both / scored


def nonoccurrence_agreement(a: Iterable[int], b: Iterable[int]) -> float:
    """Agreement over the intervals that at least one observer left unscored.

    Also called unscored-interval agreement.

    Parameters
    ----------
    a, b : iterable of bool
        As in :func:`interval_agreement`.

    Raises
    ------
    ValueError
        As in :func:`interval_agreement`, and if neither observer scored a
        nonoccurrence in any interval.

    Examples
    --------
    >>> nonoccurrence_agreement([1, 1, 1, 0], [1, 1, 0, 0])
    0.5
    """
    cells = _cells(a, b)
    unscored = cells.neither + cells.only_a + cells.only_b
    if unscored == 0:
        raise ValueError(
            "nonoccurrence agreement is undefined: neither observer scored a nonoccurrence"
        )
    return cells.neither / unscored


def cohens_kappa(a: Iterable[int], b: Iterable[int]) -> float:
    """Interval-by-interval agreement corrected for agreement by chance.

    1 is complete agreement, 0 the agreement expected of unrelated records,
    and a negative value less than that.

    Parameters
    ----------
    a, b : iterable of bool
        As in :func:`interval_agreement`.

    Raises
    ------
    ValueError
        As in :func:`interval_agreement`, and if both observers scored every
        interval an occurrence, or every interval a nonoccurrence: the
        agreement expected by chance is then 1.

    Examples
    --------
    >>> cohens_kappa([1, 1, 0, 0], [1, 1, 1, 0])
    0.5
    """
    cells = _cells(a, b)
    n = sum(cells)
    scored_a = cells.both + cells.only_a
    scored_b = cells.both + cells.only_b
    # p_o and p_c, both multiplied by n * n to stay in whole numbers.
    observed = n * (cells.both + cells.neither)
    chance = scored_a * scored_b + (n - scored_a) * (n - scored_b)
    if chance == n * n:
        raise ValueError(
            "kappa is undefined: both observers scored every interval an occurrence, or "
            "every interval a nonoccurrence, so the agreement expected by chance is 1"
        )
    return (observed - chance) / (n * n - chance)


def _cells(a: Iterable[int], b: Iterable[int]) -> _Cells:
    pairs = list(zip(*_same_intervals(_occurrences(a), _occurrences(b)), strict=True))
    return _Cells(
        both=pairs.count((True, True)),
        neither=pairs.count((False, False)),
        only_a=pairs.count((True, False)),
        only_b=pairs.count((False, True)),
    )


def _counts(a: Iterable[int], b: Iterable[int]) -> tuple[list[int], list[int]]:
    return _same_intervals(_whole_numbers(a), _whole_numbers(b))


def _same_intervals(a: list[_V], b: list[_V]) -> tuple[list[_V], list[_V]]:
    if len(a) != len(b):
        raise ValueError(
            f"both observers must score the same intervals, got {len(a)} and {len(b)}"
        )
    if not a:
        raise ValueError("the records must contain at least one interval")
    return a, b


def _in_order(record: Iterable[int]) -> Iterable[int]:
    """Reject containers whose iteration does not yield the values in order."""
    if isinstance(record, (Mapping, Set)) or getattr(record, "ndim", 1) != 1:
        raise ValueError(
            f"a record must hold one value per interval, in order, got {type(record).__name__}"
        )
    return record


def _occurrences(record: Iterable[int]) -> list[bool]:
    scores: list[bool] = []
    for k, value in enumerate(_in_order(record)):
        try:
            valid = value in (0, 1)
        except Exception:  # missing values raise errors of their own library
            valid = False
        if not valid:
            raise ValueError(
                f"interval {k}: expected occurrence (True) or nonoccurrence (False), got {value!r}"
            )
        scores.append(bool(value))
    return scores


def _whole_numbers(record: Iterable[int]) -> list[int]:
    counts: list[int] = []
    for k, value in enumerate(_in_order(record)):
        try:
            count = int(value)
        except Exception:  # missing values raise errors of their own library
            count = -1
        if count < 0 or count != value:
            raise ValueError(f"interval {k}: expected a count of 0 or more, got {value!r}")
        counts.append(count)
    return counts
