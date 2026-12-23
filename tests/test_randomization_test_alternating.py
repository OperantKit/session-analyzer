"""Tests for the randomization test of alternating (alternation) designs."""

from __future__ import annotations

import math
from collections import Counter
from fractions import Fraction
from itertools import groupby, product
from typing import Any

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from session_analyzer.analytics import (
    RandomizationTest,
    SingleCaseSeries,
    alternating_randomization_test,
)
from session_analyzer.analytics.randomization_test import _Restricted


def _series(
    order: str, values: tuple[float, ...], improvement: str = "increase"
) -> SingleCaseSeries:
    return SingleCaseSeries(values, tuple(order), improvement=improvement)  # type: ignore[arg-type]


def _test(series: SingleCaseSeries, scheme: Any, **kwargs: Any) -> RandomizationTest:
    options: dict[str, Any] = {"randomized": True, "a": "A", "b": "B", **kwargs}
    return alternating_randomization_test(series, scheme=scheme, **options)


VAN_LAARHOVEN = _series("BAABBABABA", (80, 55, 55, 90, 90, 85, 90, 85, 100, 100))
EDGINGTON = _series(
    "ABBABAABABAB", (17, 14, 14, 17, 14, 19, 21, 16, 20, 16, 20, 18), improvement="decrease"
)


# Published examples --------------------------------------------------------


@pytest.mark.unit
@pytest.mark.reference(
    module="randomization_test",
    verdict="published",
    source="Heyvaert & Onghena (2014), data of Van Laarhoven et al. (2010): 84, 14, .04761905",
)
def test_restricted_equals_the_heyvaert_onghena_example() -> None:
    result = _test(VAN_LAARHOVEN, "restricted", max_consecutive=2)
    assert result.n_assignments == result.n_evaluated == 84
    assert result.observed == pytest.approx(14)
    assert result.p_value == 4 / 84
    assert round(4 / 84, 8) == 0.04761905
    assert (result.scheme, result.exhaustive) == ("restricted", True)


@pytest.mark.unit
@pytest.mark.reference(
    module="randomization_test",
    verdict="published",
    source="Yamada (1999), data of Edgington (1967): 924 assignments, p = 5/924",
)
def test_complete_equals_the_edgington_example() -> None:
    # A is the condition expected to be larger, hence improvement="decrease".
    result = _test(EDGINGTON, "complete")
    assert result.n_assignments == 924
    assert result.p_value == 5 / 924


@pytest.mark.unit
def test_blocks_equal_the_scrt_output() -> None:
    # Output of SCRT 1.3.1 for the same data.
    result = _test(EDGINGTON, "blocks")
    assert (result.n_assignments, result.p_value) == (64, 1 / 64)


@pytest.mark.unit
@pytest.mark.reference(
    module="randomization_test",
    verdict="published",
    source="Heyvaert & Onghena (2014), 3 + 3 sessions: 20, 8 and 14 sequences",
)
def test_number_of_sequences_of_three_and_three_sessions() -> None:
    series = _series("ABABAB", (1, 2, 3, 4, 5, 6))
    assert _test(series, "complete").n_assignments == 20
    assert _test(series, "blocks").n_assignments == 8
    assert _test(series, "restricted", max_consecutive=2).n_assignments == 14


# Counted by hand -----------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize(
    ("scheme", "limit", "total", "at_least"),
    [
        # Sum under B: AABB 6, ABAB 5, BAAB 4, ABBA 3, BABA 2, BBAA 1.
        ("complete", None, 6, 2),
        ("blocks", None, 4, 1),
        ("restricted", 1, 2, 1),
        ("restricted", 2, 6, 2),
    ],
)
def test_four_sessions_counted_by_hand(
    scheme: str, limit: int | None, total: int, at_least: int
) -> None:
    result = _test(_series("ABAB", (0, 1, 2, 4)), scheme, max_consecutive=limit)
    assert result.observed == 1.5
    assert (result.n_assignments, result.p_value) == (total, at_least / total)


@pytest.mark.unit
def test_two_sided_counts_both_directions() -> None:
    # Absolute differences: AABB 2.5, ABAB 1.5, BAAB .5 and their mirror images.
    result = _test(_series("ABAB", (0, 1, 2, 4)), "complete", two_sided=True)
    assert result.p_value == 4 / 6


@pytest.mark.unit
def test_the_first_session_does_not_decide_which_condition_is_a() -> None:
    result = _test(_series("BAAB", (4, 0, 0, 4)), "complete")
    assert result.observed == 4.0
    with pytest.raises(TypeError, match="'a' and 'b'"):
        alternating_randomization_test(  # type: ignore[call-arg]
            VAN_LAARHOVEN, randomized=True, scheme="complete"
        )


@pytest.mark.unit
def test_unequal_numbers_of_sessions() -> None:
    result = _test(_series("ABAAB", (0, 3, 0, 0, 3)), "complete")
    assert (result.observed, result.n_assignments, result.p_value) == (3.0, 10, 1 / 10)


# Against a second computation in exact fractions ---------------------------


def _allowed(order: str, scheme: str, limit: int | None) -> list[str]:
    sequences = ("".join(s) for s in product("AB", repeat=len(order)))
    same = [s for s in sequences if s.count("B") == order.count("B")]
    if scheme == "blocks":
        return [s for s in same if all(s[i] != s[i + 1] for i in range(0, len(s), 2))]
    if limit is not None:
        return [s for s in same if max(len(list(g)) for _, g in groupby(s)) <= limit]
    return same


def _difference(order: str, values: list[int]) -> Fraction:
    a, b = ([v for v, c in zip(values, order, strict=True) if c == k] for k in "AB")
    return Fraction(sum(b), len(b)) - Fraction(sum(a), len(a))


@st.composite
def _designs(draw: st.DrawFn) -> tuple[str, list[int], str, int | None]:
    scheme = draw(st.sampled_from(["complete", "blocks", "restricted"]))
    if scheme == "blocks":
        order = "".join(draw(st.lists(st.sampled_from(["AB", "BA"]), min_size=1, max_size=5)))
    else:
        order = draw(st.text("AB", min_size=2, max_size=9).filter(lambda s: len(set(s)) == 2))
    longest = max(len(list(g)) for _, g in groupby(order))
    limit = longest + draw(st.integers(0, 2)) if scheme == "restricted" else None
    values = draw(st.lists(st.integers(0, 9), min_size=len(order), max_size=len(order)))
    return order, values, scheme, limit


@pytest.mark.unit
@settings(max_examples=200, deadline=None)
@given(_designs(), st.sampled_from([1.0, 0.1, 1e-12, 1e9, -0.1]), st.booleans())
def test_counts_equal_exact_fractions_at_any_scale(
    design: tuple[str, list[int], str, int | None], unit: float, two_sided: bool
) -> None:
    order, values, scheme, limit = design
    series = _series(order, tuple(v * unit for v in values), "increase" if unit > 0 else "decrease")
    result = _test(series, scheme, max_consecutive=limit, two_sided=two_sided)
    allowed = _allowed(order, scheme, limit)
    size = abs if two_sided else Fraction
    observed = size(_difference(order, values))
    at_least = sum(size(_difference(s, values)) >= observed for s in allowed)
    assert result.observed == pytest.approx(float(observed) * abs(unit), abs=1e-12 * abs(unit))
    assert result.n_assignments == len(allowed)
    assert result.p_value == at_least / len(allowed)


# Sampled assignments -------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize(
    ("scheme", "limit", "total"),
    [("complete", None, 252), ("restricted", 2, 84), ("restricted", 3, 194)],
)
@pytest.mark.parametrize("two_sided", [False, True])
def test_sampled_p_is_close_to_the_exhaustive_one(
    scheme: str, limit: int | None, total: int, two_sided: bool
) -> None:
    exact, sampled = (
        _test(
            VAN_LAARHOVEN,
            scheme,
            max_consecutive=limit,
            max_exhaustive=most,
            two_sided=two_sided,
        )
        for most in (total, total - 1)
    )
    assert exact.n_assignments == sampled.n_assignments == total
    assert (exact.exhaustive, sampled.exhaustive, sampled.n_evaluated) == (True, False, 10_000)
    p = exact.reference_proportion
    assert sampled.p_value == pytest.approx(p, abs=4 * math.sqrt(p * (1 - p) / 10_000))


@pytest.mark.unit
def test_blocks_can_be_sampled() -> None:
    sampled = _test(EDGINGTON, "blocks", max_exhaustive=63)
    assert (sampled.exhaustive, sampled.n_assignments, sampled.seed) == (False, 64, 0)
    assert sampled.p_value == pytest.approx(1 / 64, abs=4 * math.sqrt(1 / 64 / 10_000))


@pytest.mark.unit
def test_every_restricted_sequence_is_drawn_equally_often() -> None:
    # Unequal numbers of sessions, so runs of A and B are not interchangeable.
    order = np.array([c == "B" for c in "AABABA"])
    scheme = _Restricted.checked(2, order)
    drawn = Counter(map(tuple, scheme.draw(1_000 * scheme.size, np.random.default_rng(0))))
    expected = {tuple(c == "B" for c in s) for s in _allowed("AABABA", "restricted", 2)}
    assert set(drawn) == expected
    assert len(expected) == scheme.size == 6
    # Chi-square with 5 degrees of freedom: .001 critical value 20.5.
    assert sum((count - 1_000) ** 2 / 1_000 for count in drawn.values()) < 20.5


@pytest.mark.unit
def test_a_long_restricted_design_is_sampled_by_default() -> None:
    series = _series("AB" * 100, tuple(float(i % 2) for i in range(200)))
    result = _test(series, "restricted", max_consecutive=2)
    assert not result.exhaustive
    assert result.n_assignments > 2**64
    assert result.p_value == 1 / 10_000


@pytest.mark.unit
def test_more_sequences_than_a_float_can_hold() -> None:
    order = np.array([False, True] * 550)
    scheme = _Restricted.checked(8, order)
    assert scheme.size > 10**308
    rows = scheme.draw(200, np.random.default_rng(0))
    assert (rows.sum(axis=1) == 550).all()
    assert max(len(list(g)) for row in rows.tolist() for _, g in groupby(row)) <= 8
    # Each session is under B in half of the sequences.
    assert abs(rows[:, :20].mean() - 0.5) < 4 * math.sqrt(0.25 / 200)


# Not randomized, and input that defines no test ----------------------------


@pytest.mark.unit
def test_without_randomization_there_is_no_p_value() -> None:
    result = _test(VAN_LAARHOVEN, "restricted", max_consecutive=2, randomized=False)
    assert (result.p_value, result.reference_proportion) == (None, 4 / 84)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"scheme": "random"}, "scheme"),
        ({"scheme": "restricted"}, "max_consecutive"),
        ({"scheme": "restricted", "max_consecutive": 0}, "max_consecutive"),
        ({"scheme": "restricted", "max_consecutive": 1}, "2 sessions in a row"),
        ({"scheme": "complete", "max_consecutive": 2}, "max_consecutive"),
        ({"scheme": "blocks", "max_consecutive": 2}, "max_consecutive"),
        ({"scheme": "blocks"}, "sessions 3 and 4"),
        ({"scheme": "complete", "randomized": 1}, "randomized"),
        ({"scheme": "complete", "two_sided": 1}, "two_sided"),
        ({"scheme": "complete", "n_samples": 1}, "n_samples"),
        ({"scheme": "complete", "a": None}, "a and b"),
        ({"scheme": "complete", "b": None}, "a and b"),
        ({"scheme": "complete", "b": "C"}, "neither"),
        ({"scheme": "complete", "a": "C", "b": ("A", "B")}, "both conditions"),
    ],
)
def test_input_that_defines_no_test_is_an_error(kwargs: dict[str, Any], message: str) -> None:
    series = _series("ABBBAA", (1, 2, 3, 4, 5, 6))
    if kwargs.get("max_consecutive") == 1:
        series = _series("ABBA", (1, 2, 3, 4))
    with pytest.raises(ValueError, match=message):
        _test(series, **kwargs)


@pytest.mark.unit
def test_blocks_need_an_even_number_of_sessions() -> None:
    with pytest.raises(ValueError, match="even"):
        _test(_series("ABA", (1, 2, 3)), "blocks")


@pytest.mark.unit
def test_values_too_large_to_average_are_an_error() -> None:
    with pytest.raises(ValueError, match="too large"):
        _test(_series("ABAB", (1e308, -1e308, 1e308, 1e308)), "complete")
