"""Tests for delay-discounting model fitting."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from session_analyzer.analytics.discounting import (
    HyperbolicDiscountingParameters,
    HyperbolicProbabilityDiscountingParameters,
    HyperboloidDiscountingParameters,
    NonsystematicDiscountingCheck,
    check_nonsystematic_discounting,
    fit_hyperbolic_discounting,
    fit_hyperbolic_probability_discounting,
    fit_hyperboloid_discounting,
)


@pytest.mark.unit
def test_recovers_known_hyperbolic_k() -> None:
    amount = 100.0
    k_true = 0.05
    delays = [0.0, 1.0, 2.0, 7.0, 30.0, 90.0, 180.0, 365.0]
    values = [amount / (1.0 + k_true * d) for d in delays]

    result = fit_hyperbolic_discounting(delays, values, amount=amount)

    assert isinstance(result, HyperbolicDiscountingParameters)
    assert result.k == pytest.approx(k_true, abs=1e-6)
    assert result.r_squared == pytest.approx(1.0, abs=1e-6)
    assert result.n == len(delays)


@pytest.mark.unit
def test_hyperbolic_fit_robust_to_noise() -> None:
    rng = np.random.default_rng(42)
    amount = 100.0
    k_true = 0.02
    delays = np.array([0.0, 1.0, 7.0, 30.0, 90.0, 180.0, 365.0])
    clean = amount / (1.0 + k_true * delays)
    noisy = clean + rng.normal(scale=1.5, size=clean.shape)

    result = fit_hyperbolic_discounting(delays.tolist(), noisy.tolist(), amount=amount)
    assert result.k == pytest.approx(k_true, rel=0.3)
    assert result.r_squared > 0.9


@pytest.mark.unit
def test_hyperbolic_raises_on_length_mismatch() -> None:
    with pytest.raises(ValueError, match="same length"):
        fit_hyperbolic_discounting([0.0, 1.0], [100.0, 90.0, 80.0], amount=100.0)


@pytest.mark.unit
def test_hyperbolic_raises_on_insufficient_points() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        fit_hyperbolic_discounting([0.0], [100.0], amount=100.0)


@pytest.mark.unit
def test_hyperbolic_raises_on_non_positive_amount() -> None:
    with pytest.raises(ValueError, match="positive"):
        fit_hyperbolic_discounting([0.0, 1.0], [100.0, 90.0], amount=0.0)


@pytest.mark.unit
def test_recovers_known_hyperboloid_parameters() -> None:
    amount = 100.0
    k_true = 0.03
    s_true = 0.8
    delays = [0.1, 1.0, 7.0, 30.0, 90.0, 180.0, 365.0]
    values = [amount / (1.0 + k_true * d) ** s_true for d in delays]

    result = fit_hyperboloid_discounting(delays, values, amount=amount)

    assert isinstance(result, HyperboloidDiscountingParameters)
    assert result.k == pytest.approx(k_true, abs=1e-3)
    assert result.s == pytest.approx(s_true, abs=1e-3)
    assert result.r_squared == pytest.approx(1.0, abs=1e-6)


@pytest.mark.unit
def test_hyperboloid_reduces_to_hyperbolic_when_s_is_one() -> None:
    amount = 50.0
    k_true = 0.1
    delays = [0.0, 2.0, 10.0, 50.0, 100.0]
    values = [amount / (1.0 + k_true * d) for d in delays]

    hyper = fit_hyperbolic_discounting(delays, values, amount=amount)
    mazur = fit_hyperboloid_discounting(delays, values, amount=amount)

    assert mazur.s == pytest.approx(1.0, abs=1e-2)
    assert mazur.k == pytest.approx(hyper.k, rel=1e-2)


# --- Recovery on a wide delay grid -----------------------------------------
#
# Noise-free values of Mazur's (1987) hyperbola V = 1 / (1 + kD), so recovery
# must be exact. The delay grid (1 day to about 24 years) and the centre and
# spread of k (0.07 +/- 0.03) are the settings of the recovery demo of the
# discountingtools R package; that package is not run and none of its output
# is used.

_WIDE_DELAYS = [1.0, 30.0, 180.0, 540.0, 1080.0, 2160.0, 4320.0, 8640.0]


@pytest.mark.unit
@pytest.mark.parametrize("k_true", [0.04, 0.07, 0.10])
@pytest.mark.reference(
    module="discounting",
    verdict="properties",
    source="Myerson & Green (1995)",
)
def test_recovers_k_on_a_wide_delay_grid(k_true: float) -> None:
    values = [1.0 / (1.0 + k_true * d) for d in _WIDE_DELAYS]
    result = fit_hyperbolic_discounting(_WIDE_DELAYS, values, amount=1.0)
    assert result.k == pytest.approx(k_true, rel=1e-6)


@pytest.mark.unit
def test_hyperboloid_is_myerson_green_form_not_rachlin_form() -> None:
    """Definition check. The fitted hyperboloid is Myerson & Green (1995) /
    Green & Myerson (2004): V = A / (1 + kD)^s ("raising the denominator to a
    power", Myerson & Green 1995 abstract). Rachlin (2006) instead raises
    delay itself to a power, V = A / (1 + kD^s) (abstract: "kD^s"). Data
    from the Myerson-Green form are recovered exactly; data from the Rachlin
    form with s != 1 are not."""
    delays = [0.0, 1.0, 7.0, 30.0, 90.0, 180.0, 365.0, 730.0]
    mg = [100.0 / (1.0 + 0.02 * d) ** 0.6 for d in delays]
    fit_mg = fit_hyperboloid_discounting(delays, mg, amount=100.0)
    assert fit_mg.k == pytest.approx(0.02, rel=1e-4)
    assert fit_mg.s == pytest.approx(0.6, rel=1e-4)

    rachlin = [100.0 / (1.0 + 0.02 * d**0.6) for d in delays]
    fit_r = fit_hyperboloid_discounting(delays, rachlin, amount=100.0)
    assert fit_r.r_squared < 1.0 - 1e-6


@pytest.mark.unit
@pytest.mark.parametrize("fit", [fit_hyperbolic_discounting, fit_hyperboloid_discounting])
@pytest.mark.parametrize("delay", [10.0, 0.0])
def test_raises_when_delay_never_varies(fit, delay: float) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(
        ValueError,
        match=r"discounting fit requires at least 2 distinct delays "
        r"to fit a discounting curve; got 1$",
    ):
        fit([delay] * 3, [50.0, 60.0, 40.0], amount=100.0)


@pytest.mark.unit
def test_accepts_two_distinct_delays() -> None:
    delays = [5.0, 5.0, 40.0, 40.0]
    hyperbolic = fit_hyperbolic_discounting(
        delays, [100.0 / (1.0 + 0.05 * d) for d in delays], amount=100.0
    )
    assert hyperbolic.k == pytest.approx(0.05, rel=1e-6)
    hyperboloid = fit_hyperboloid_discounting(
        delays, [100.0 / (1.0 + 0.05 * d) ** 0.7 for d in delays], amount=100.0
    )
    assert hyperboloid.k == pytest.approx(0.05, rel=1e-4)
    assert hyperboloid.s == pytest.approx(0.7, rel=1e-4)


# --- Probability discounting -------------------------------------------------
#
# Rachlin, Raineri, & Cross (1991), Equation 5:
#   v = V / (1 + h * theta),  theta = (1 / p) - 1  (odds against).


@pytest.mark.unit
def test_probability_fit_returns_h_of_one_for_expected_values() -> None:
    """At h = 1 the equation reduces to the expected value p * V."""
    result = fit_hyperbolic_probability_discounting(
        [0.95, 0.5, 0.05], [950.0, 500.0, 50.0], amount=1000.0
    )

    assert isinstance(result, HyperbolicProbabilityDiscountingParameters)
    assert result.h == pytest.approx(1.0, rel=1e-6)
    assert result.r_squared == pytest.approx(1.0, abs=1e-9)
    assert result.n == 3


@pytest.mark.unit
def test_probability_fit_matches_values_worked_out_by_hand() -> None:
    """h = 2: p = 0.5 has odds against 1, so 1000 / 3; p = 0.1 has odds
    against 9, so 1000 / 19."""
    result = fit_hyperbolic_probability_discounting(
        [0.5, 0.1], [1000.0 / 3.0, 1000.0 / 19.0], amount=1000.0
    )
    assert result.h == pytest.approx(2.0, rel=1e-6)


@pytest.mark.unit
@pytest.mark.parametrize("h_true", [0.01, 0.3, 1.6, 10.0, 100.0])
@pytest.mark.parametrize("amount", [1.0, 1000.0, 1e6])
def test_probability_fit_recovers_h(h_true: float, amount: float) -> None:
    probabilities = [0.95, 0.9, 0.7, 0.5, 0.3, 0.1, 0.05]
    values = [amount * p / (p + h_true * (1.0 - p)) for p in probabilities]
    result = fit_hyperbolic_probability_discounting(probabilities, values, amount=amount)
    assert result.h == pytest.approx(h_true, rel=1e-4)


@pytest.mark.unit
def test_probability_fit_equals_delay_fit_on_odds_against() -> None:
    probabilities = [0.9, 0.7, 0.5, 0.3, 0.1]
    values = [90.0, 60.0, 45.0, 20.0, 9.0]
    odds_against = [(1.0 / p) - 1.0 for p in probabilities]

    by_probability = fit_hyperbolic_probability_discounting(probabilities, values, amount=100.0)
    by_odds = fit_hyperbolic_discounting(odds_against, values, amount=100.0)

    assert by_probability.h == pytest.approx(by_odds.k, rel=1e-5)
    assert by_probability.r_squared == pytest.approx(by_odds.r_squared, abs=1e-8)


@pytest.mark.unit
def test_probability_result_fields_follow_the_delay_result() -> None:
    delay_fields = [f.name for f in dataclasses.fields(HyperbolicDiscountingParameters)]
    fields = [f.name for f in dataclasses.fields(HyperbolicProbabilityDiscountingParameters)]
    assert fields == ["h", *delay_fields[1:]]


@pytest.mark.unit
@pytest.mark.parametrize("bad", [0.0, 1.0, -0.1, 1.5, 50.0, float("nan")])
def test_probability_outside_the_open_interval_raises(bad: float) -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        fit_hyperbolic_probability_discounting([0.5, bad], [50.0, 40.0], amount=100.0)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("probabilities", "values", "amount", "message"),
    [
        ([0.5, 0.1], [50.0], 100.0, "same length"),
        ([0.5], [50.0], 100.0, "at least 2"),
        ([0.5, 0.5], [50.0, 40.0], 100.0, "distinct"),
        ([0.5, 0.1], [50.0, 10.0], 0.0, "positive"),
        ([0.5, 0.1], [50.0, 10.0], float("nan"), "positive"),
        ([0.5, 0.1], [50.0, float("nan")], 100.0, "finite"),
    ],
)
def test_probability_fit_rejects_unusable_input(
    probabilities: list[float], values: list[float], amount: float, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        fit_hyperbolic_probability_discounting(probabilities, values, amount=amount)


# --- Nonsystematic data ------------------------------------------------------
#
# Johnson & Bickel (2008). Criterion 1: an indifference point is higher than
# the one before it by more than 20% of the larger later reward. Criterion 2:
# the last indifference point is not lower than the first by at least 10% of it.


@pytest.mark.unit
@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([95.0, 60.0, 40.0, 10.0], False),  # falls all the way
        ([95.0, 40.0, 60.0, 10.0], False),  # rises by exactly 20
        ([95.0, 40.0, 60.1, 10.0], True),  # rises by 20.1
        ([60.0, 81.0, 40.0, 10.0], True),  # at the second delay
        ([95.0, 40.0, 10.0, 31.0], True),  # at the last delay
        ([50.0, 65.0, 80.0, 95.0], False),  # 45 in all, 15 at a time
    ],
)
def test_criterion_1_compares_each_point_with_the_one_before(
    values: list[float], expected: bool
) -> None:
    result = check_nonsystematic_discounting([1.0, 7.0, 30.0, 90.0], values, amount=100.0)
    assert result.criterion_1 is expected


@pytest.mark.unit
@pytest.mark.parametrize("amount", [1.0, 100.0, 1000.0])
def test_a_rise_of_exactly_the_threshold_is_not_flagged(amount: float) -> None:
    """0.9 - 0.7 is slightly above 0.2 in binary floating point."""
    result = check_nonsystematic_discounting(
        [1.0, 7.0], [0.7 * amount, 0.9 * amount], amount=amount
    )
    assert result.criterion_1 is False


@pytest.mark.unit
def test_criterion_1_takes_the_delays_in_order() -> None:
    # In order of delay: 95, 70, 40, 10. As given: 40, 95, 10, 70.
    result = check_nonsystematic_discounting(
        [30.0, 1.0, 90.0, 7.0], [40.0, 95.0, 10.0, 70.0], amount=100.0
    )
    assert result.criterion_1 is False


@pytest.mark.unit
def test_criterion_1_threshold_is_adjustable() -> None:
    delays, values = [1.0, 7.0, 30.0], [80.0, 95.0, 10.0]  # rises by 15
    assert not check_nonsystematic_discounting(delays, values, amount=100.0).criterion_1
    assert check_nonsystematic_discounting(
        delays, values, amount=100.0, criterion_1_threshold=0.1
    ).criterion_1


@pytest.mark.unit
@pytest.mark.parametrize("threshold", [-0.1, 20.0, float("nan")])
def test_criterion_1_threshold_is_a_proportion(threshold: float) -> None:
    with pytest.raises(ValueError, match="criterion_1_threshold"):
        check_nonsystematic_discounting(
            [1.0, 7.0], [95.0, 80.0], amount=100.0, criterion_1_threshold=threshold
        )


@pytest.mark.unit
def test_the_criteria_are_independent() -> None:
    """A rise in the middle does not keep the last point from being lower."""
    result = check_nonsystematic_discounting(
        [1.0, 7.0, 30.0, 90.0], [95.0, 180.0, 50.0, 20.0], amount=200.0
    )
    assert (result.criterion_1, result.criterion_2) == (True, False)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([95.0, 95.0, 94.0, 93.0], True),  # falls by 2
        ([95.0, 60.0, 40.0, 10.0], False),  # falls by 85
        ([95.0, 90.0, 88.0, 85.0], False),  # falls by exactly 10
        ([95.0, 90.0, 88.0, 85.1], True),  # falls by 9.9
        ([20.0, 50.0, 80.0, 95.0], True),  # rises
        ([95.0, 20.0, 20.0, 94.0], True),  # only the first and last count
    ],
)
def test_criterion_2_compares_first_and_last(values: list[float], expected: bool) -> None:
    result = check_nonsystematic_discounting([1.0, 7.0, 30.0, 90.0], values, amount=100.0)
    assert isinstance(result, NonsystematicDiscountingCheck)
    assert result.criterion_2 is expected


@pytest.mark.unit
@pytest.mark.parametrize("amount", [1.0, 100.0, 1000.0])
def test_a_fall_of_exactly_the_threshold_is_not_flagged(amount: float) -> None:
    """0.9 - 0.8 is slightly below 0.1 in binary floating point."""
    result = check_nonsystematic_discounting(
        [1.0, 7.0], [0.9 * amount, 0.8 * amount], amount=amount
    )
    assert result.criterion_2 is False


@pytest.mark.unit
def test_check_orders_the_points_by_delay_and_keeps_the_input() -> None:
    delays, values = [90.0, 1.0, 30.0], [10.0, 95.0, 40.0]
    result = check_nonsystematic_discounting(delays, values, amount=100.0)
    assert result.criterion_2 is False
    assert (delays, values) == ([90.0, 1.0, 30.0], [10.0, 95.0, 40.0])


@pytest.mark.unit
def test_criterion_2_threshold_is_adjustable() -> None:
    delays, values = [1.0, 7.0], [95.0, 80.0]  # falls by 15
    assert not check_nonsystematic_discounting(delays, values, amount=100.0).criterion_2
    assert check_nonsystematic_discounting(
        delays, values, amount=100.0, criterion_2_threshold=0.2
    ).criterion_2


@pytest.mark.unit
@pytest.mark.parametrize(
    ("delays", "values", "amount", "threshold", "message"),
    [
        ([1.0, 7.0], [95.0], 100.0, 0.1, "same length"),
        ([1.0], [95.0], 100.0, 0.1, "at least 2"),
        ([1.0, 1.0], [95.0, 80.0], 100.0, 0.1, "distinct"),
        ([-1.0, 1.0], [95.0, 80.0], 100.0, 0.1, "non-negative"),
        ([1.0, float("nan")], [95.0, 80.0], 100.0, 0.1, "finite"),
        ([1.0, 7.0], [95.0, float("nan")], 100.0, 0.1, "finite"),
        ([1.0, 7.0], [95.0, 80.0], 0.0, 0.1, "positive"),
        ([1.0, 7.0], [95.0, 80.0], float("nan"), 0.1, "positive"),
        ([1.0, 7.0], [95.0, 80.0], 100.0, -0.1, "criterion_2_threshold"),
        ([1.0, 7.0], [95.0, 80.0], 100.0, 10.0, "criterion_2_threshold"),
        ([1.0, 7.0], [95.0, 80.0], 100.0, float("nan"), "criterion_2_threshold"),
    ],
)
def test_check_rejects_unusable_input(
    delays: list[float], values: list[float], amount: float, threshold: float, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        check_nonsystematic_discounting(
            delays, values, amount=amount, criterion_2_threshold=threshold
        )
