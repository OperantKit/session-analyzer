"""Tests for the interobserver agreement indices.

The published values are the worked examples of Reed & Azulay (2011) and of
Hartmann (1977), Tables 2 and 3. The other inputs are made up and scored by
hand.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Sequence
from fractions import Fraction

import numpy as np
import pytest

from session_analyzer.analytics import (
    cohens_kappa,
    exact_count_agreement,
    interval_agreement,
    nonoccurrence_agreement,
    occurrence_agreement,
    record_intervals,
    total_count_agreement,
)

T, F = True, False

COUNT_INDICES = [total_count_agreement, exact_count_agreement]
OCCURRENCE_INDICES = [
    interval_agreement,
    occurrence_agreement,
    nonoccurrence_agreement,
    cohens_kappa,
]


def _from_table(both: int, neither: int, only_a: int, only_b: int) -> tuple[list[bool], list[bool]]:
    """Two records with the given cells of the two-by-two table."""
    a = [T] * both + [F] * neither + [T] * only_a + [F] * only_b
    b = [T] * both + [F] * neither + [F] * only_a + [T] * only_b
    return a, b


# --------------------------------------------------------------------------
# Published examples
# --------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.reference(
    module="interobserver_agreement",
    verdict="published",
    source="Reed & Azulay (2011), examples of event-based agreement in 15 one-minute intervals",
)
def test_count_indices_equal_the_reed_azulay_example() -> None:
    a = [1, 1, 1, 2] + [0] * 11
    b = [0, 0, 0, 1] + [0] * 10 + [4]
    assert total_count_agreement(a, b) == 1.0
    assert round(100 * exact_count_agreement(a, b), 1) == 66.7


@pytest.mark.unit
@pytest.mark.reference(
    module="interobserver_agreement",
    verdict="published",
    source="Reed & Azulay (2011), examples of interval-based agreement in 7 intervals",
)
@pytest.mark.parametrize(("first", "last"), itertools.product([T, F], repeat=2))
def test_interval_indices_equal_the_reed_azulay_example(first: bool, last: bool) -> None:
    # The text does not say which observer scored intervals 1 and 7; the
    # indices are the same either way.
    a = [first, F, F, F, T, T, last]
    b = [not first, F, F, F, T, T, not last]
    assert round(100 * interval_agreement(a, b), 1) == 71.4
    assert occurrence_agreement(a, b) == 0.5
    assert nonoccurrence_agreement(a, b) == 0.6


@pytest.mark.unit
@pytest.mark.reference(
    module="interobserver_agreement",
    verdict="published",
    source="Hartmann (1977), Table 2 and the values computed from it in the text",
)
def test_indices_equal_hartmann_table_2() -> None:
    a, b = _from_table(both=40, neither=30, only_a=10, only_b=20)
    assert interval_agreement(a, b) == 0.70
    assert round(100 * occurrence_agreement(a, b)) == 57
    assert nonoccurrence_agreement(a, b) == 0.50
    assert cohens_kappa(a, b) == 0.40


@pytest.mark.unit
@pytest.mark.reference(
    module="interobserver_agreement",
    verdict="published",
    source="Hartmann (1977), Table 3, panels A, B1, B2 and B3",
)
@pytest.mark.parametrize(
    ("both", "neither", "each_alone", "percentage", "occurrence", "kappa"),
    [
        (5, 85, 5, 90, 33, 0.44),
        (45, 45, 5, 90, 82, 0.80),
        (25, 25, 25, 50, 33, 0.00),
        (36, 36, 14, 72, 56, 0.44),
    ],
)
def test_indices_equal_hartmann_table_3(
    both: int, neither: int, each_alone: int, percentage: int, occurrence: int, kappa: float
) -> None:
    a, b = _from_table(both, neither, each_alone, each_alone)
    assert round(100 * interval_agreement(a, b)) == percentage
    assert round(100 * occurrence_agreement(a, b)) == occurrence
    assert round(cohens_kappa(a, b), 2) == kappa


# --------------------------------------------------------------------------
# Hand-scored examples
# --------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize(
    ("a", "b", "total", "exact"),
    [
        ([3, 0, 2], [3, 1, 0], 4 / 5, 1 / 3),
        ([2, 2], [1, 0], 1 / 4, 0.0),
        ([0, 0, 4], [0, 0, 0], 0.0, 2 / 3),
        ([1, 5], [1, 5], 1.0, 1.0),
    ],
)
def test_count_indices_by_hand(a: list[int], b: list[int], total: float, exact: float) -> None:
    assert total_count_agreement(a, b) == total
    assert exact_count_agreement(a, b) == exact


@pytest.mark.unit
@pytest.mark.parametrize(
    ("a", "b", "interval", "occurrence", "nonoccurrence", "kappa"),
    [
        # expected agreement (2*3 + 2*1) / 16 = 1/2, observed 3/4
        ([T, T, F, F], [T, T, T, F], 3 / 4, 2 / 3, 1 / 2, 1 / 2),
        # every interval disagrees: expected 1/2, observed 0
        ([T, F], [F, T], 0.0, 0.0, 0.0, -1.0),
        ([T, F, T], [T, F, T], 1.0, 1.0, 1.0, 1.0),
        # one observer scores every interval: observed = expected = 1/2
        ([T, T], [T, F], 1 / 2, 1 / 2, 0.0, 0.0),
    ],
)
def test_interval_indices_by_hand(
    a: list[bool],
    b: list[bool],
    interval: float,
    occurrence: float,
    nonoccurrence: float,
    kappa: float,
) -> None:
    assert interval_agreement(a, b) == interval
    assert occurrence_agreement(a, b) == occurrence
    assert nonoccurrence_agreement(a, b) == nonoccurrence
    assert cohens_kappa(a, b) == kappa


@pytest.mark.unit
def test_indices_equal_their_formulas_on_every_pair_of_four_intervals() -> None:
    n = 4
    for a, b in itertools.product(itertools.product([F, T], repeat=n), repeat=2):
        both = sum(x and y for x, y in zip(a, b, strict=True))
        either = sum(x or y for x, y in zip(a, b, strict=True))
        agree = both + n - either
        assert interval_agreement(a, b) == agree / n
        if either:
            assert occurrence_agreement(a, b) == both / either
        if both < n:
            assert nonoccurrence_agreement(a, b) == (n - either) / (n - both)
        p_a, p_b = Fraction(sum(a), n), Fraction(sum(b), n)
        chance = p_a * p_b + (1 - p_a) * (1 - p_b)
        if chance < 1:
            expected = (Fraction(agree, n) - chance) / (1 - chance)
            assert cohens_kappa(a, b) == pytest.approx(float(expected), abs=1e-15)


@pytest.mark.unit
def test_the_order_of_the_observers_does_not_matter() -> None:
    a, b = _from_table(both=4, neither=3, only_a=1, only_b=2)
    for occurrence_index in OCCURRENCE_INDICES:
        assert occurrence_index(a, b) == occurrence_index(b, a)
    for count_index in COUNT_INDICES:
        assert count_index([3, 0, 2], [3, 1, 0]) == count_index([3, 1, 0], [3, 0, 2])


@pytest.mark.unit
def test_swapping_occurrence_and_nonoccurrence_swaps_the_two_indices() -> None:
    a, b = _from_table(both=4, neither=3, only_a=1, only_b=2)
    not_a, not_b = [not x for x in a], [not x for x in b]
    assert nonoccurrence_agreement(a, b) == occurrence_agreement(not_a, not_b)
    assert cohens_kappa(a, b) == cohens_kappa(not_a, not_b)


# --------------------------------------------------------------------------
# Accepted input
# --------------------------------------------------------------------------


@pytest.mark.unit
def test_interval_records_zeros_and_ones_and_arrays_are_accepted() -> None:
    a = record_intervals([(0, 25)], 40, 10).partial  # T T T F
    b = record_intervals([(12, 25)], 40, 10).partial  # F T T F
    assert interval_agreement(a, b) == 0.75
    assert interval_agreement([1, 1, 1, 0], [0, 1, 1, 0]) == 0.75
    assert interval_agreement(np.array(a), np.array(b)) == 0.75
    assert total_count_agreement(np.array([3, 1]), np.array([1.0, 1.0])) == 0.5


# --------------------------------------------------------------------------
# Input for which an index is not defined
# --------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize("index", COUNT_INDICES + OCCURRENCE_INDICES)
def test_records_of_unequal_length_raise(index: Callable[..., float]) -> None:
    with pytest.raises(ValueError, match="same intervals"):
        index([1, 0, 1], [1, 0])


@pytest.mark.unit
@pytest.mark.parametrize("index", COUNT_INDICES + OCCURRENCE_INDICES)
def test_empty_records_raise(index: Callable[..., float]) -> None:
    with pytest.raises(ValueError, match="at least one interval"):
        index([], [])


@pytest.mark.unit
def test_total_count_without_any_count_raises() -> None:
    with pytest.raises(ValueError, match="neither observer counted"):
        total_count_agreement([0, 0], [0, 0])


@pytest.mark.unit
def test_occurrence_agreement_without_any_occurrence_raises() -> None:
    with pytest.raises(ValueError, match="neither observer scored an occurrence"):
        occurrence_agreement([F, F], [F, F])


@pytest.mark.unit
def test_nonoccurrence_agreement_without_any_nonoccurrence_raises() -> None:
    with pytest.raises(ValueError, match="neither observer scored a nonoccurrence"):
        nonoccurrence_agreement([T, T], [T, T])


@pytest.mark.unit
@pytest.mark.parametrize("score", [T, F])
def test_kappa_raises_when_chance_agreement_is_complete(score: bool) -> None:
    with pytest.raises(ValueError, match="expected by chance is 1"):
        cohens_kappa([score] * 3, [score] * 3)


@pytest.mark.unit
@pytest.mark.parametrize("index", OCCURRENCE_INDICES)
@pytest.mark.parametrize("bad", [2, -1, 0.5, float("nan"), None])
def test_scores_other_than_occurrence_or_nonoccurrence_raise(
    index: Callable[..., float], bad: object
) -> None:
    records: Sequence[Sequence[object]] = ([1, 0, bad], [1, 0, 1])
    with pytest.raises(ValueError, match="interval 2"):
        index(*records)
    with pytest.raises(ValueError, match="interval 2"):
        index(*reversed(records))


@pytest.mark.unit
@pytest.mark.parametrize("index", COUNT_INDICES)
@pytest.mark.parametrize("bad", [-1, 0.5, float("nan"), float("inf"), None])
def test_counts_that_are_not_whole_numbers_raise(index: Callable[..., float], bad: object) -> None:
    with pytest.raises(ValueError, match="interval 1"):
        index([1, bad], [1, 1])
    with pytest.raises(ValueError, match="interval 1"):
        index([1, 1], [1, bad])


@pytest.mark.unit
@pytest.mark.parametrize("index", COUNT_INDICES + OCCURRENCE_INDICES)
@pytest.mark.parametrize(
    ("a", "b"),
    [
        ({0: 1, 1: 0}, {0: 0, 1: 1}),
        ({0, 1}, {0, 1}),
        (np.array([[1, 0], [1, 0]]), np.array([[0, 1], [0, 1]])),
    ],
    ids=["mapping", "set", "two-dimensional"],
)
def test_containers_without_one_value_per_interval_raise(
    index: Callable[..., float], a: object, b: object
) -> None:
    # Iterating over these yields keys, unordered values or rows.
    with pytest.raises(ValueError, match="one value per interval, in order"):
        index(a, b)


class _Missing:
    """A missing value that refuses comparison, as ``pandas.NA`` does."""

    def __eq__(self, other: object) -> _Missing:  # type: ignore[override]
        return self

    def __bool__(self) -> bool:
        raise TypeError("boolean value of a missing value is ambiguous")


@pytest.mark.unit
@pytest.mark.parametrize("index", COUNT_INDICES + OCCURRENCE_INDICES)
@pytest.mark.parametrize(
    "record", [[1, _Missing()], np.ma.array([1, 1], mask=[False, True])], ids=["na", "masked"]
)
def test_missing_values_raise(index: Callable[..., float], record: object) -> None:
    with pytest.raises(ValueError, match="interval 1"):
        index(record, [1, 1])


@pytest.mark.unit
def test_kappa_is_zero_when_each_observer_gives_a_different_constant_score() -> None:
    assert cohens_kappa([T, T], [F, F]) == 0.0
