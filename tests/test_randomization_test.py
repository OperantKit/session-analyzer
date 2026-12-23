"""Tests for the randomization test of AB, ABA and ABAB single-case designs."""

from __future__ import annotations

import math
from collections import Counter
from fractions import Fraction
from itertools import combinations
from typing import Any

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from session_analyzer.analytics import (
    RandomizationTest,
    SingleCaseSeries,
    phase_randomization_test,
)
from session_analyzer.analytics.randomization_test import _MinLength


def _series(*phases: tuple[float, ...], improvement: str = "increase") -> SingleCaseSeries:
    """Phases in order, labelled A, B, A, B, ..."""
    labels = [("A", "B")[i % 2] for i, phase in enumerate(phases) for _ in phase]
    values = tuple(v for phase in phases for v in phase)
    return SingleCaseSeries(values, tuple(labels), improvement=improvement)  # type: ignore[arg-type]


MICHIELS = _series(
    (0, 2, 2, 3, 1, 3, 3, 2, 2, 2, 2, 2), (6, 7, 5, 8, 5, 6, 5, 7, 4, 6, 8, 5, 6, 7)
)
ONGHENA = _series(
    (6, 2, 5, 3, 4, 4),
    (1, 2, 3, 1, 3, 2),
    (2, 3, 4, 2, 4, 3),
    (0, 1, 2, 0, 2, 1),
    improvement="decrease",
)
LORIMER = _series(
    (4, 6, 3, 4, 5, 4, 7),
    (4, 2, 2, 2, 1, 2, 1),
    (3, 7, 7),
    (3, 2, 2, 1, 0, 1, 0),
    improvement="decrease",
)


# Published examples --------------------------------------------------------


@pytest.mark.unit
@pytest.mark.reference(
    module="randomization_test",
    verdict="published",
    source="Michiels & Onghena (2019), worked example: 21 assignments, 4.07, p = 1/21",
)
def test_ab_equals_the_michiels_onghena_example() -> None:
    result = phase_randomization_test(
        MICHIELS, randomized=True, min_phase_length=3, two_sided=True
    )
    assert result.n_assignments == result.n_evaluated == 21
    assert round(result.observed, 2) == 4.07
    assert result.p_value == 1 / 21
    assert result.exhaustive


@pytest.mark.unit
@pytest.mark.reference(
    module="randomization_test",
    verdict="published",
    source="Bulté & Onghena (2008), example of Onghena (1992): 165 assignments, p = .0242",
)
def test_abab_equals_the_bulte_onghena_example() -> None:
    result = phase_randomization_test(ONGHENA, randomized=True, min_phase_length=4)
    assert result.n_assignments == 165
    # The article prints the difference of the sums of phase means, 4: twice this one.
    assert 2 * result.observed == pytest.approx(4)
    assert result.p_value == 4 / 165
    assert round(4 / 165, 4) == 0.0242


@pytest.mark.unit
@pytest.mark.reference(
    module="randomization_test",
    verdict="published",
    source="Heyvaert & Onghena (2014), data of Lorimer et al. (2002): 455, 7.095238, .01318681",
)
def test_abab_equals_the_heyvaert_onghena_example() -> None:
    result = phase_randomization_test(LORIMER, randomized=True, min_phase_length=3)
    assert result.n_assignments == 455
    assert 2 * result.observed == pytest.approx(7.095238, abs=5e-7)
    assert result.p_value == pytest.approx(0.01318681, abs=5e-9)


@pytest.mark.unit
def test_pooled_means_give_another_p_when_phase_lengths_differ() -> None:
    result = phase_randomization_test(
        ONGHENA, randomized=True, min_phase_length=4, statistic="pooled_means"
    )
    assert result.p_value == 5 / 165


# Counted by hand -----------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize(
    ("phases", "observed", "at_least"),
    [
        # B starting at 2, 3, 4, 5 gives B - A = 3, 4, 6, 4.5.
        (((0, 0, 0), (6, 6)), 6.0, 1),
        (((0, 0), (0, 6, 6)), 4.0, 3),
        (((0,), (0, 0, 6, 6)), 3.0, 4),
    ],
)
def test_ab_counted_by_hand(
    phases: tuple[tuple[float, ...], ...], observed: float, at_least: int
) -> None:
    result = phase_randomization_test(_series(*phases), randomized=True, min_phase_length=1)
    assert result.observed == pytest.approx(observed)
    assert (result.n_assignments, result.p_value) == (4, at_least / 4)


@pytest.mark.unit
def test_abab_counted_by_hand() -> None:
    # Lengths 1112, 1121, 1211, 2111 give 6, 4.5, 1.5, -1.5.
    result = phase_randomization_test(
        _series((0,), (6,), (0,), (6, 6)), randomized=True, min_phase_length=1
    )
    assert (result.observed, result.n_assignments, result.p_value) == (6.0, 4, 1 / 4)


@pytest.mark.unit
def test_aba_counted_by_hand() -> None:
    # Lengths 121, 112, 211 give 6, 4.5, 4.5.
    result = phase_randomization_test(
        _series((0,), (6, 6), (0,)), randomized=True, min_phase_length=1
    )
    assert (result.observed, result.n_assignments, result.p_value) == (6.0, 3, 1 / 3)


@pytest.mark.unit
def test_start_points_are_the_only_assignments() -> None:
    series = _series((0, 0, 0), (6, 6))
    result = phase_randomization_test(series, randomized=True, start_points=(5, 4))
    assert (result.n_assignments, result.p_value) == (2, 1 / 2)
    assert result.scheme == "start_points"


@pytest.mark.unit
def test_two_sided_counts_changes_in_both_directions() -> None:
    # B starting at 2, 3, 4 gives B - A = 4, 0, -4.
    series = _series((0,), (6, 6, 0))
    one = phase_randomization_test(series, randomized=True, min_phase_length=1)
    two = phase_randomization_test(series, randomized=True, min_phase_length=1, two_sided=True)
    assert one.observed == two.observed == 4.0
    assert (one.p_value, two.p_value) == (1 / 3, 2 / 3)
    falling = _series((6,), (0, 0, 6))  # -4, 0, 4
    down = phase_randomization_test(falling, randomized=True, min_phase_length=1)
    assert down.observed == -4.0
    assert down.p_value == 1.0
    assert (
        phase_randomization_test(
            falling, randomized=True, min_phase_length=1, two_sided=True
        ).observed
        == 4.0
    )


@pytest.mark.unit
def test_direction_of_improvement_sets_the_sign() -> None:
    up = phase_randomization_test(
        _series((0, 1, 0), (5, 6)), randomized=True, min_phase_length=1
    )
    down = phase_randomization_test(
        _series((0, -1, 0), (-5, -6), improvement="decrease"),
        randomized=True,
        min_phase_length=1,
    )
    assert up == down


@pytest.mark.unit
def test_constant_data_give_one() -> None:
    result = phase_randomization_test(
        _series((3, 3, 3), (3, 3, 3)), randomized=True, min_phase_length=1
    )
    assert (result.observed, result.p_value) == (0.0, 1.0)


# Against a second computation in exact fractions ---------------------------


def _by_fractions(
    values: list[int], cuts: tuple[int, ...], shortest: int, pooled: bool, two_sided: bool
) -> tuple[Fraction, int, int]:
    """(observed, assignments at least as large, all assignments); B minus A."""
    n = len(values)

    def statistic(at: tuple[int, ...]) -> Fraction:
        edges = (0, *at, n)
        phases = [values[i:j] for i, j in zip(edges, edges[1:], strict=False)]
        if pooled:
            groups = [[v for p in phases[k::2] for v in p] for k in (0, 1)]
            a, b = (Fraction(sum(g), len(g)) for g in groups)
            return abs(b - a) if two_sided else b - a
        means = [Fraction(sum(p), len(p)) for p in phases]
        a_means, b_means = means[::2], means[1::2]
        change = sum(b_means) / len(b_means) - sum(a_means) / len(a_means)
        return abs(change) if two_sided else change

    allowed = [
        at
        for at in combinations(range(1, n), len(cuts))
        if all(j - i >= shortest for i, j in zip((0, *at), (*at, n), strict=True))
    ]
    observed = statistic(cuts)
    return observed, sum(statistic(at) >= observed for at in allowed), len(allowed)


@st.composite
def _designs(draw: st.DrawFn) -> tuple[list[int], list[int], int]:
    shortest = draw(st.integers(1, 3))
    lengths = draw(st.lists(st.integers(shortest, shortest + 2), min_size=2, max_size=6))
    values = draw(st.lists(st.integers(0, 9), min_size=sum(lengths), max_size=sum(lengths)))
    return values, lengths, shortest


@pytest.mark.unit
@settings(max_examples=150, deadline=None)
@given(
    _designs(),
    st.sampled_from([1.0, 0.1, 1e-12, 1e9, -1.0, -0.1]),
    st.booleans(),
    st.booleans(),
)
def test_counts_equal_exact_fractions_at_any_scale(
    design: tuple[list[int], list[int], int], unit: float, pooled: bool, two_sided: bool
) -> None:
    # A negative unit turns the improvement into a decrease.
    values, lengths, shortest = design
    cuts = tuple(sum(lengths[: k + 1]) for k in range(len(lengths) - 1))
    scaled = [v * unit for v in values]
    edges = (0, *cuts, len(values))
    series = _series(
        *(tuple(scaled[i:j]) for i, j in zip(edges, edges[1:], strict=False)),
        improvement="increase" if unit > 0 else "decrease",
    )
    result = phase_randomization_test(
        series,
        randomized=True,
        min_phase_length=shortest,
        statistic="pooled_means" if pooled else "phase_means",
        two_sided=two_sided,
    )
    observed, at_least, total = _by_fractions(values, cuts, shortest, pooled, two_sided)
    assert result.observed == pytest.approx(float(observed) * abs(unit), abs=1e-12 * abs(unit))
    assert result.n_assignments == total
    assert result.p_value == at_least / total


@pytest.mark.unit
def test_a_large_constant_added_to_the_values_changes_nothing() -> None:
    shifted = SingleCaseSeries(
        tuple(v + 1e10 for v in ONGHENA.values), ONGHENA.phases, improvement="decrease"
    )
    result = phase_randomization_test(shifted, randomized=True, min_phase_length=4)
    assert result == phase_randomization_test(ONGHENA, randomized=True, min_phase_length=4)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("values", "lengths"),
    [
        ([0, 2, 19, 10, 10**7, 12, 8, 12, 11, 11, 11, 2, 14, 20], (3, 3, 3, 5)),
        ([0, 10**9, 16, 7, 8, 19, 15, 11, 20, 11, 6, 12, 8], (3, 4, 3, 3)),
    ],
)
def test_one_huge_value_does_not_turn_different_statistics_into_ties(
    values: list[int], lengths: tuple[int, ...]
) -> None:
    cuts = tuple(sum(lengths[: k + 1]) for k in range(len(lengths) - 1))
    edges = (0, *cuts, len(values))
    series = _series(*(tuple(values[i:j]) for i, j in zip(edges, edges[1:], strict=False)))
    result = phase_randomization_test(series, randomized=True, min_phase_length=3)
    _, at_least, total = _by_fractions(values, cuts, 3, False, False)
    assert result.p_value == at_least / total


@pytest.mark.unit
@pytest.mark.parametrize("alpha", [0.05, 0.1, 0.25, 0.5])
def test_rejection_rate_over_all_start_points_does_not_exceed_alpha(alpha: float) -> None:
    # Fixed data with a trend, so no effect of the start point: each of the 21
    # start points is equally likely, and the rate can be counted exactly.
    values = tuple(0.3 * i + (7 * i) % 5 for i in range(26))
    p_values = []
    for length in range(3, 24):
        series = _series(values[:length], values[length:])
        p = phase_randomization_test(series, randomized=True, min_phase_length=3).p_value
        assert p is not None
        p_values.append(p)
    assert len(p_values) == 21
    assert sum(p <= alpha for p in p_values) / 21 <= alpha


# Sampled assignments -------------------------------------------------------


@pytest.mark.unit
def test_sampled_p_is_close_to_the_exhaustive_one_and_repeats_with_the_seed() -> None:
    def run(seed: int) -> RandomizationTest:
        return phase_randomization_test(
            ONGHENA,
            randomized=True,
            min_phase_length=4,
            max_exhaustive=164,
            n_samples=20_000,
            seed=seed,
        )

    first = run(1)
    assert not first.exhaustive
    assert (first.n_assignments, first.n_evaluated, first.seed) == (165, 20_000, 1)
    assert first == run(1)
    assert first.p_value != run(2).p_value
    exact = 4 / 165
    four_se = 4 * math.sqrt(exact * (1 - exact) / 20_000)
    assert first.p_value == pytest.approx(exact, abs=four_se)


@pytest.mark.unit
@pytest.mark.parametrize("length", range(1, 9))
def test_sampled_p_follows_the_exhaustive_p_for_every_start_point(length: int) -> None:
    values = tuple(float(2**i) for i in range(9))
    series = _series(values[:length], values[length:])
    exact = phase_randomization_test(series, randomized=True, min_phase_length=1).p_value
    sampled = phase_randomization_test(
        series, randomized=True, min_phase_length=1, max_exhaustive=1, n_samples=8_000
    ).p_value
    assert sampled == pytest.approx(exact, abs=4 * math.sqrt(0.25 / 8_000))


@pytest.mark.unit
@pytest.mark.parametrize("two_sided", [False, True])
@pytest.mark.parametrize("statistic", ["phase_means", "pooled_means"])
def test_sampled_p_is_close_to_the_exhaustive_one_in_a_longer_design(
    two_sided: bool, statistic: Any
) -> None:
    series = _series((3, 5, 4), (4, 6), (5, 3), (6, 4, 7), (2, 5), (5, 6))
    exact, sampled = (
        phase_randomization_test(
            series,
            randomized=True,
            min_phase_length=1,
            statistic=statistic,
            two_sided=two_sided,
            max_exhaustive=limit,
        )
        for limit in (50_000, 1)
    )
    assert (exact.exhaustive, sampled.exhaustive) == (True, False)
    assert exact.n_assignments == sampled.n_assignments == math.comb(13, 5)
    assert sampled.p_value == pytest.approx(exact.p_value, abs=4 * math.sqrt(0.25 / 10_000))


@pytest.mark.unit
def test_every_assignment_is_drawn_equally_often() -> None:
    scheme = _MinLength.checked(2, (3, 6), 12)
    drawn = Counter(map(tuple, scheme.draw(28_000, np.random.default_rng(0)).tolist()))
    assert set(drawn) == set(map(tuple, scheme.all().tolist()))
    assert len(drawn) == scheme.size == 28
    # Chi-square with 27 degrees of freedom: .001 critical value 55.5.
    assert sum((count - 1_000) ** 2 / 1_000 for count in drawn.values()) < 55.5


@pytest.mark.unit
def test_sampled_p_is_never_zero_because_the_observed_assignment_counts() -> None:
    result = phase_randomization_test(
        MICHIELS, randomized=True, min_phase_length=3, max_exhaustive=1, n_samples=2
    )
    assert result.p_value is not None
    assert result.p_value >= 1 / 2
    assert result.smallest_p == 1 / 2


@pytest.mark.unit
def test_start_points_can_be_sampled() -> None:
    result = phase_randomization_test(
        MICHIELS, randomized=True, start_points=range(4, 25), max_exhaustive=5, n_samples=5_000
    )
    assert (result.n_assignments, result.exhaustive) == (21, False)
    assert result.p_value == pytest.approx(1 / 21, abs=0.0121)


@pytest.mark.unit
def test_a_long_design_is_sampled_by_default() -> None:
    series = _series(*(tuple(float(k % 2) for _ in range(40)) for k in range(8)))
    result = phase_randomization_test(series, randomized=True, min_phase_length=5)
    assert result.n_assignments == math.comb(320 - 40 + 7, 7)
    assert (result.exhaustive, result.n_evaluated) == (False, 10_000)
    assert result.p_value == 1 / 10_000


# Data whose start point was not randomized ---------------------------------


@pytest.mark.unit
def test_without_randomization_there_is_a_proportion_but_no_p_value() -> None:
    result = phase_randomization_test(MICHIELS, randomized=False, min_phase_length=3)
    assert result.p_value is None
    assert result.reference_proportion == 1 / 21
    assert not result.randomized


@pytest.mark.unit
def test_randomized_has_no_default() -> None:
    with pytest.raises(TypeError, match="randomized"):
        phase_randomization_test(MICHIELS, min_phase_length=3)  # type: ignore[call-arg]


@pytest.mark.unit
@pytest.mark.parametrize("value", ["no", 1, None])
def test_randomized_must_be_a_bool(value: object) -> None:
    with pytest.raises(ValueError, match="randomized"):
        phase_randomization_test(MICHIELS, randomized=value, min_phase_length=3)  # type: ignore[arg-type]


# Labels --------------------------------------------------------------------


@pytest.mark.unit
def test_numbered_phase_labels_are_selected_as_in_nonoverlap() -> None:
    numbered = SingleCaseSeries(
        ONGHENA.values,
        tuple(f"{p}{1 + i // 12}" for i, p in enumerate(ONGHENA.phases)),
        improvement="decrease",
    )
    result = phase_randomization_test(
        numbered, randomized=True, min_phase_length=4, a=("A1", "A2"), b=("B1", "B2")
    )
    assert result == phase_randomization_test(ONGHENA, randomized=True, min_phase_length=4)
    with pytest.raises(ValueError, match="neither"):
        phase_randomization_test(numbered, randomized=True, min_phase_length=4)


# Input that defines no test ------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({}, "min_phase_length or start_points"),
        ({"min_phase_length": 3, "start_points": (4, 13)}, "min_phase_length or start_points"),
        ({"min_phase_length": 13}, "shorter than min_phase_length"),
        ({"min_phase_length": 0}, "min_phase_length"),
        ({"min_phase_length": 2.5}, "min_phase_length"),
        ({"min_phase_length": True}, "min_phase_length"),
        ({"start_points": (4, 5)}, "13"),
        ({"start_points": ()}, "start_points"),
        ({"start_points": (13, 13)}, "start_points"),
        ({"start_points": (1, 13)}, "start_points"),
        ({"start_points": (13, 27)}, "start_points"),
        ({"start_points": 13}, "start_points"),
        ({"min_phase_length": 3, "two_sided": "no"}, "two_sided"),
        ({"min_phase_length": 3, "statistic": "median"}, "statistic"),
        ({"min_phase_length": 3, "n_samples": 1}, "n_samples"),
        ({"min_phase_length": 3, "max_exhaustive": 0}, "max_exhaustive"),
        ({"min_phase_length": 3, "seed": -1}, "seed"),
        ({"min_phase_length": 3, "a": "B", "b": "B"}, "overlap"),
        ({"min_phase_length": 3, "a": "A", "b": "C"}, "neither"),
    ],
)
def test_input_that_defines_no_test_is_an_error(kwargs: dict[str, object], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        phase_randomization_test(MICHIELS, randomized=True, **kwargs)  # type: ignore[arg-type]


@pytest.mark.unit
def test_start_points_need_two_phases() -> None:
    with pytest.raises(ValueError, match="two phases"):
        phase_randomization_test(ONGHENA, randomized=True, start_points=(7,))


@pytest.mark.unit
def test_one_condition_is_an_error() -> None:
    with pytest.raises(ValueError, match="two phase labels"):
        phase_randomization_test(
            SingleCaseSeries((1, 2, 3), ("A",) * 3), randomized=True, min_phase_length=1
        )


@pytest.mark.unit
@pytest.mark.parametrize("phases", [((1e308, -1e308), (1e308, 1e308)), ((0, 1e307), (0, 5e307))])
def test_values_too_large_to_average_are_an_error(phases: tuple[tuple[float, ...], ...]) -> None:
    with pytest.raises(ValueError, match="too large"):
        phase_randomization_test(_series(*phases), randomized=True, min_phase_length=1)
