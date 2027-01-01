"""Tests for the delay-reduction prediction of concurrent-chains choice."""

from __future__ import annotations

import math

import pytest

from session_analyzer.analytics.delay_reduction import (
    DelayReductionPrediction,
    expected_time_to_reinforcement,
    predict_delay_reduction_choice,
)


@pytest.mark.unit
@pytest.mark.reference(
    module="delay_reduction",
    verdict="published",
    source="Fantino (1969)",
)
@pytest.mark.parametrize(
    ("initial_30", "initial_90", "time", "proportion"),
    [
        (90.0, 30.0, 97.5, 0.90),
        (600.0, 600.0, 360.0, 0.55),
        (120.0, 120.0, 120.0, 0.75),
        (40.0, 40.0, 80.0, 1.00),
    ],
)
def test_predictions_of_fantino_1969_table_2(
    initial_30: float, initial_90: float, time: float, proportion: float
) -> None:
    """Terminal links VI 30 s (left) and VI 90 s (right); the article prints two decimals."""
    result = predict_delay_reduction_choice(
        left_initial=initial_30,
        right_initial=initial_90,
        left_terminal=30.0,
        right_terminal=90.0,
        left_responses=60,
        right_responses=40,
    )
    assert isinstance(result, DelayReductionPrediction)
    assert result.time_to_reinforcement == pytest.approx(time, rel=1e-12)
    assert result.predicted_proportion_left == pytest.approx(proportion, abs=1e-12)
    assert result.observed_proportion_left == pytest.approx(0.6)
    assert result.deviation == pytest.approx(0.6 - proportion)


@pytest.mark.unit
def test_time_to_reinforcement_weighs_each_terminal_link_by_its_entries() -> None:
    # Entries come at 1/10 and 1/30 per second: one every 7.5 s, 3 of 4 on the left.
    time = expected_time_to_reinforcement(
        left_initial=10.0, right_initial=30.0, left_terminal=4.0, right_terminal=8.0
    )
    assert time == pytest.approx(7.5 + 0.75 * 4.0 + 0.25 * 8.0)


@pytest.mark.unit
def test_reductions_are_signed() -> None:
    result = predict_delay_reduction_choice(
        left_initial=40.0,
        right_initial=40.0,
        left_terminal=90.0,
        right_terminal=30.0,
        left_responses=0,
        right_responses=5,
    )
    assert result.reduction_left == pytest.approx(-10.0)
    assert result.reduction_right == pytest.approx(50.0)
    assert result.predicted_proportion_left == 0.0
    assert result.observed_proportion_left == 0.0
    assert result.deviation == 0.0


@pytest.mark.unit
def test_terminal_link_as_long_as_the_whole_time_gets_no_choice() -> None:
    # T = 30 + (30 + 90) / 2 = 90 = t_R.
    result = predict_delay_reduction_choice(
        left_initial=60.0,
        right_initial=60.0,
        left_terminal=30.0,
        right_terminal=90.0,
        left_responses=1,
        right_responses=1,
    )
    assert result.reduction_right == 0.0
    assert result.predicted_proportion_left == 1.0


@pytest.mark.unit
def test_swapping_the_sides_gives_the_complement() -> None:
    def left(li: float, ri: float, lt: float, rt: float) -> float:
        return predict_delay_reduction_choice(
            left_initial=li,
            right_initial=ri,
            left_terminal=lt,
            right_terminal=rt,
            left_responses=1,
            right_responses=1,
        ).predicted_proportion_left

    assert left(60.0, 100.0, 20.0, 50.0) == pytest.approx(1.0 - left(100.0, 60.0, 50.0, 20.0))


@pytest.mark.unit
@pytest.mark.parametrize("terminal", [0.0, 25.0])
def test_equal_terminal_links_predict_indifference_at_any_initial_links(terminal: float) -> None:
    result = predict_delay_reduction_choice(
        left_initial=20.0,
        right_initial=200.0,
        left_terminal=terminal,
        right_terminal=terminal,
        left_responses=1,
        right_responses=1,
    )
    assert result.predicted_proportion_left == pytest.approx(0.5)


@pytest.mark.unit
def test_no_responses_leave_the_observation_undefined() -> None:
    result = predict_delay_reduction_choice(
        left_initial=120.0,
        right_initial=120.0,
        left_terminal=30.0,
        right_terminal=90.0,
        left_responses=0,
        right_responses=0,
    )
    assert result.predicted_proportion_left == pytest.approx(0.75)
    assert result.observed_proportion_left is None
    assert result.deviation is None


@pytest.mark.unit
@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"left_initial": 0.0}, "left_initial"),
        ({"right_initial": -1.0}, "right_initial"),
        ({"left_initial": math.inf}, "left_initial"),
        ({"left_terminal": -1.0}, "left_terminal"),
        ({"right_terminal": math.nan}, "right_terminal"),
        ({"right_terminal": math.inf}, "right_terminal"),
        ({"left_initial": 1e-20, "right_initial": 1e-20, "left_terminal": 90.0}, "too short"),
        ({"left_responses": -1}, "response counts"),
        ({"right_responses": -1}, "response counts"),
    ],
)
def test_rejects_values_outside_the_procedure(override: dict[str, float], message: str) -> None:
    arguments: dict[str, float] = {
        "left_initial": 120.0,
        "right_initial": 120.0,
        "left_terminal": 30.0,
        "right_terminal": 90.0,
        "left_responses": 1,
        "right_responses": 1,
    }
    with pytest.raises(ValueError, match=message):
        predict_delay_reduction_choice(**{**arguments, **override})  # type: ignore[arg-type]
