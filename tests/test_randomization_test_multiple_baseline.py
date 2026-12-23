"""Tests for the randomization test of multiple-baseline designs."""

from __future__ import annotations

import math
from collections import Counter
from fractions import Fraction
from itertools import permutations, product
from typing import Any

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from session_analyzer.analytics import (
    RandomizationTest,
    SingleCaseSeries,
    multiple_baseline_randomization_test,
)
from session_analyzer.analytics.randomization_test import _Tiers


def _cases(
    data: list[list[float]], starts: tuple[int, ...], improvement: str = "increase"
) -> list[SingleCaseSeries]:
    """One AB series per row; B begins at the given session, counted from 1."""
    return [
        SingleCaseSeries(
            tuple(row),
            ("A",) * (start - 1) + ("B",) * (len(row) - start + 1),
            improvement=improvement,  # type: ignore[arg-type]
        )
        for row, start in zip(data, starts, strict=True)
    ]


def _test(cases: list[SingleCaseSeries], scheme: Any, **kwargs: Any) -> RandomizationTest:
    options: dict[str, Any] = {"randomized": True, **kwargs}
    return multiple_baseline_randomization_test(cases, scheme=scheme, **options)


ZIEGLER = _cases(
    [
        [4, 3, 3, 3, 3, 3, 4, 4, 5, 6, 7, 7, 8, 7, 8, 8, 9, 9, 9, 10, 10, 10, 10, 10],
        [4, 3, 4, 3, 3, 4, 4, 4, 4, 5, 5, 7, 8, 8, 8, 8, 8, 8, 8, 9, 8, 9, 9, 9],
        [3, 3, 4, 5, 4, 5, 5, 5, 5, 5, 6, 7, 7, 7, 8, 9, 8, 9, 9, 10, 10, 10, 10, 10],
        [4, 4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 6, 7, 7, 8, 8, 9, 9, 9, 10, 10, 10, 10],
    ],
    (7, 9, 11, 13),
)
ZIEGLER_STARTS = (range(3, 8), range(5, 10), range(7, 12), range(9, 14))
WAMPOLD = _cases(
    [
        [8, 7, 6, 7, 4, 5, 6, 5, 4, 4, 5, 2, 4, 3, 4, 5, 4, 3, 2, 2],
        [6, 7, 8, 7, 5, 7, 6, 8, 6, 5, 4, 4, 4, 3, 2, 5, 3, 4, 3, 6],
        [5, 5, 4, 6, 4, 5, 6, 7, 4, 5, 6, 5, 2, 3, 2, 4, 1, 0, 2, 3],
        [8, 6, 7, 7, 8, 5, 7, 8, 7, 6, 7, 8, 5, 6, 8, 8, 6, 4, 4, 5],
    ],
    (5, 9, 13, 17),
    improvement="decrease",
)


# Published examples --------------------------------------------------------


@pytest.mark.unit
@pytest.mark.reference(
    module="randomization_test",
    verdict="published",
    source="Bulté & Onghena (2009), data of Ziegler (1994): 15,000 assignments, sampled p = .006",
)
def test_koehler_levin_size_equals_the_bulte_onghena_example() -> None:
    result = _test(ZIEGLER, "koehler_levin", start_points=ZIEGLER_STARTS)
    assert result.n_assignments == result.n_evaluated == 15_000
    assert result.exhaustive
    # The article prints a p from 1,000 random assignments, not the exhaustive one:
    # .006 lies within two standard errors of the value computed here.
    p = result.reference_proportion
    assert p == 69 / 15_000
    assert abs(0.006 - p) < 2 * math.sqrt(p * (1 - p) / 1_000)


@pytest.mark.unit
@pytest.mark.reference(
    module="randomization_test",
    verdict="published",
    source="Yamada (1999), data of Wampold & Worsham (1986): 11.02, 24 and 28,561 assignments",
)
def test_sizes_and_statistic_equal_the_yamada_example() -> None:
    # The p values printed there (5/24 and 630/28561) do not follow from the
    # printed data; see REFERENCE_SOURCES.md.
    fixed = _test(WAMPOLD, "wampold_worsham")
    # The article adds the four differences instead of averaging them.
    assert round(4 * fixed.observed, 2) == 11.02
    assert fixed.n_assignments == 24
    independent = _test(WAMPOLD, "marascuilo_busk", start_points=[range(5, 18)] * 4)
    assert independent.n_assignments == 28_561
    assert independent.observed == fixed.observed


@pytest.mark.unit
def test_p_values_equal_the_output_of_scrt_and_scan() -> None:
    # SCRT 1.3.1: 1/24 and 6/384. scan::rand_test 0.68.1: 6/28561.
    assert _test(WAMPOLD, "wampold_worsham").p_value == 1 / 24
    pairs = ((5, 6), (9, 10), (13, 14), (17, 18))
    both = _test(WAMPOLD, "koehler_levin", start_points=pairs)
    assert (both.n_assignments, both.p_value) == (384, 6 / 384)
    independent = _test(WAMPOLD, "marascuilo_busk", start_points=[range(5, 18)] * 4)
    assert independent.p_value == 6 / 28_561


# Counted by hand -----------------------------------------------------------

# B - A for a start at session 2, 3, 4: first case 6, 3, 2; second case 4, 6, 4.
SMALL = [[0, 6, 6, 6], [0, 0, 6, 6]]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("scheme", "starts", "points", "observed", "total", "at_least"),
    [
        # (2, 3) 6, (3, 2) 3.5
        ("wampold_worsham", (2, 3), None, 6.0, 2, 1),
        # (2, 2) 5, (2, 3) 6, (3, 2) 3.5, (3, 3) 4.5
        ("marascuilo_busk", (2, 2), ((2, 3), (2, 3)), 5.0, 4, 2),
        # (2, 3) 6, (2, 4) 5, (3, 2) 3.5, (4, 2) 3
        ("koehler_levin", (2, 4), ((2,), (3, 4)), 5.0, 4, 2),
        ("koehler_levin", (3, 2), ((3, 4), (2,)), 3.5, 4, 3),
        # Shared session 3, so (3, 3) is drawn in two ways: (2, 3) 6, (2, 4) 5,
        # (3, 3) 4.5 twice, (4, 3) 4, (3, 4) 3.5, (3, 2) 3.5, (4, 2) 3
        ("koehler_levin", (3, 3), ((2, 3), (3, 4)), 4.5, 8, 4),
    ],
)
def test_two_cases_counted_by_hand(
    scheme: str,
    starts: tuple[int, int],
    points: tuple[tuple[int, ...], ...] | None,
    observed: float,
    total: int,
    at_least: int,
) -> None:
    result = _test(_cases(SMALL, starts), scheme, start_points=points)  # type: ignore[arg-type]
    assert result.observed == pytest.approx(observed)
    assert (result.n_assignments, result.p_value) == (total, at_least / total)
    assert result.scheme == scheme


@pytest.mark.unit
def test_two_sided_takes_the_absolute_value_of_the_mean() -> None:
    # The two cases change by 6 and -6, so the mean is 0.
    cases = _cases([[0, 6, 6], [6, 6, 0]], (2, 3))
    result = _test(cases, "wampold_worsham", two_sided=True)
    assert (result.observed, result.p_value) == (0.0, 1.0)


# Against a second computation in exact fractions ---------------------------


def _mean_change(data: list[list[int]], starts: tuple[int, ...]) -> Fraction:
    changes = [
        Fraction(sum(row[s - 1 :]), len(row) - s + 1) - Fraction(sum(row[: s - 1]), s - 1)
        for row, s in zip(data, starts, strict=True)
    ]
    return sum(changes, Fraction(0)) / len(changes)


@st.composite
def _designs(
    draw: st.DrawFn,
) -> tuple[list[list[int]], tuple[int, ...], str, list[tuple[int, ...]]]:
    scheme = draw(st.sampled_from(["wampold_worsham", "marascuilo_busk", "koehler_levin"]))
    tiers = draw(st.integers(2, 3))
    n = 7
    if scheme == "marascuilo_busk":
        lengths = draw(st.lists(st.integers(4, 8), min_size=tiers, max_size=tiers))
        points = [tuple(draw(st.sets(st.integers(2, k), min_size=1, max_size=3))) for k in lengths]
    else:
        lengths = [n] * tiers
        some = st.sets(st.integers(2, n), min_size=1, max_size=3)
        points = [tuple(draw(some)) for _ in range(tiers)]
    data = [draw(st.lists(st.integers(0, 9), min_size=k, max_size=k)) for k in lengths]
    return data, tuple(draw(st.sampled_from(p)) for p in points), scheme, points


@pytest.mark.unit
@settings(max_examples=200, deadline=None)
@given(_designs(), st.sampled_from([1.0, 0.1, 1e-12, 1e9, -0.1]), st.booleans())
def test_counts_equal_exact_fractions_at_any_scale(
    design: tuple[list[list[int]], tuple[int, ...], str, list[tuple[int, ...]]],
    unit: float,
    two_sided: bool,
) -> None:
    data, starts, scheme, points = design
    if scheme == "wampold_worsham":
        allowed = list(permutations(starts))
    elif scheme == "marascuilo_busk":
        allowed = list(product(*points))
    else:
        allowed = [s for tier in product(*points) for s in permutations(tier)]
    size = abs if two_sided else Fraction
    observed = size(_mean_change(data, starts))
    at_least = sum(size(_mean_change(data, s)) >= observed for s in allowed)
    result = _test(
        _cases(
            [[v * unit for v in row] for row in data],
            starts,
            "increase" if unit > 0 else "decrease",
        ),
        scheme,
        start_points=None if scheme == "wampold_worsham" else points,
        two_sided=two_sided,
    )
    assert result.observed == pytest.approx(float(observed) * abs(unit), abs=1e-12 * abs(unit))
    assert result.n_assignments == len(allowed)
    assert result.p_value == at_least / len(allowed)


# Sampled assignments -------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize(
    ("scheme", "points", "total"),
    [
        ("wampold_worsham", None, 24),
        ("marascuilo_busk", ZIEGLER_STARTS, 625),
        ("koehler_levin", ZIEGLER_STARTS, 15_000),
    ],
)
def test_sampled_p_is_close_to_the_exhaustive_one(scheme: str, points: Any, total: int) -> None:
    # Irregular data without an effect: the proportion is away from 0 and 1,
    # where drawing from a wrong set would show.
    data = [[float((7 * i + 5 * k * i * i) % 11) for i in range(24)] for k in range(1, 5)]
    cases = _cases(data, (7, 9, 11, 13))
    exact, sampled = (
        _test(cases, scheme, start_points=points, max_exhaustive=most)
        for most in (total, total - 1)
    )
    assert exact.n_assignments == sampled.n_assignments == total
    assert (exact.exhaustive, sampled.exhaustive) == (True, False)
    p = exact.reference_proportion
    assert 0.05 < p < 0.95
    assert sampled.p_value == pytest.approx(p, abs=4 * math.sqrt(p * (1 - p) / 10_000))


@pytest.mark.unit
@pytest.mark.parametrize(("shuffled", "size"), [(False, 6), (True, 36)])
def test_every_assignment_is_drawn_equally_often(shuffled: bool, size: int) -> None:
    tiers = _Tiers("x", ((1, 2), (3, 4, 5), (6,)), shuffled=shuffled)
    drawn = Counter(map(tuple, tiers.draw(1_000 * size, np.random.default_rng(0)).tolist()))
    assert set(drawn) == set(map(tuple, tiers.all().tolist()))
    assert len(drawn) == tiers.size == size
    # Chi-square, .001 critical value: 20.5 for 5 and 66.6 for 35 degrees of freedom.
    limit = 66.6 if shuffled else 20.5
    assert sum((count - 1_000) ** 2 / 1_000 for count in drawn.values()) < limit


# Not randomized, and input that defines no test ----------------------------


@pytest.mark.unit
def test_without_randomization_there_is_no_p_value() -> None:
    result = _test(WAMPOLD, "wampold_worsham", randomized=False)
    assert (result.p_value, result.reference_proportion) == (None, 1 / 24)


@pytest.mark.unit
def test_cases_of_different_lengths_need_independent_starts() -> None:
    cases = _cases([[0, 0, 1, 1], [0, 0, 0, 1, 1]], (3, 4))
    points = ((3, 4), (2, 5, 4))
    assert _test(cases, "marascuilo_busk", start_points=points).n_assignments == 6
    for scheme, given_points in (("wampold_worsham", None), ("koehler_levin", ((3,), (4,)))):
        with pytest.raises(ValueError, match="same number of sessions"):
            _test(cases, scheme, start_points=given_points)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"scheme": "random"}, "scheme"),
        ({"scheme": "koehler_levin"}, "start_points"),
        ({"scheme": "marascuilo_busk"}, "start_points"),
        ({"scheme": "wampold_worsham", "start_points": ((2,), (3,))}, "start_points"),
        ({"scheme": "marascuilo_busk", "start_points": ((2, 3),)}, "one list for each"),
        ({"scheme": "marascuilo_busk", "start_points": 3}, "one list for each"),
        ({"scheme": "marascuilo_busk", "start_points": (2, 3)}, "list of sessions"),
        ({"scheme": "marascuilo_busk", "start_points": ((2,), (2, 4))}, "session 3"),
        ({"scheme": "marascuilo_busk", "start_points": ((2,), (3, 5))}, "from 2 to 4"),
        ({"scheme": "wampold_worsham", "randomized": "yes"}, "randomized"),
        ({"scheme": "wampold_worsham", "two_sided": 1}, "two_sided"),
        ({"scheme": "wampold_worsham", "seed": -1}, "seed"),
    ],
)
def test_input_that_defines_no_test_is_an_error(kwargs: dict[str, Any], message: str) -> None:
    cases = _cases(SMALL, (2, 3))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match=message):
        _test(cases, **kwargs)


@pytest.mark.unit
def test_series_that_are_not_two_or_more_ab_designs_are_an_error() -> None:
    cases = _cases(SMALL, (2, 3))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="at least two series"):
        _test(cases[:1], "wampold_worsham")
    with pytest.raises(ValueError, match="SingleCaseSeries"):
        _test(cases[0], "wampold_worsham")  # type: ignore[arg-type]
    abab = SingleCaseSeries((0, 1, 0, 1), ("A", "B", "A", "B"))
    with pytest.raises(ValueError, match="two phases"):
        _test([cases[0], abab], "wampold_worsham")


@pytest.mark.unit
def test_every_series_uses_the_same_labels() -> None:
    first = SingleCaseSeries((0, 0, 1, 1), ("A", "A", "B", "B"))
    swapped = SingleCaseSeries((0, 0, 0, 1), ("B", "B", "B", "A"))
    with pytest.raises(ValueError, match="first phase"):
        _test([first, swapped], "wampold_worsham")
    renamed = SingleCaseSeries((0, 0, 0, 1), ("A", "A", "A", "C"))
    with pytest.raises(ValueError, match="neither"):
        _test([first, renamed], "wampold_worsham")
    assert _test([first, renamed], "wampold_worsham", b=("B", "C")).n_assignments == 2


@pytest.mark.unit
def test_series_can_be_any_iterable_but_start_points_need_an_order() -> None:
    cases = _cases(SMALL, (2, 3))  # type: ignore[arg-type]
    assert _test(iter(cases), "wampold_worsham") == _test(  # type: ignore[arg-type]
        cases, "wampold_worsham"
    )
    with pytest.raises(ValueError, match="SingleCaseSeries"):
        _test(None, "wampold_worsham")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="one list for each"):
        _test(cases, "marascuilo_busk", start_points={(2, 3), (3, 4)})


@pytest.mark.unit
def test_values_too_large_to_average_are_an_error() -> None:
    with pytest.raises(ValueError, match="too large"):
        _test(_cases([[1e308, -1e308, 1e308], [0, 0, 1]], (2, 3)), "wampold_worsham")
