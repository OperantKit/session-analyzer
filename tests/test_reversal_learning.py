"""Tests for the reversal-learning measures.

The session below is made up. Every expected value was counted by hand from it.
"""

from __future__ import annotations

import pytest

from session_analyzer.analytics import (
    analyze_reversals,
    analyze_win_stay_lose_shift,
)

# trial      0    1    2    3  |  4    5    6    7    8    9    10  |  11   12   13
RICHER = ["L", "L", "L", "L", "R", "R", "R", "R", "R", "R", "R", "L", "L", "L"]
CHOICE = ["R", "L", "L", "L", "L", None, "L", "R", "L", "R", "R", "R", "R", None]
REINF = [bool(r) for r in [0, 1, 1, 0, 0, 0, 1, 1, 0, 1, 1, 1, 0, 0]]


@pytest.mark.unit
@pytest.mark.reference(
    module="reversal_learning",
    verdict="definition",
    source="Dalton et al. (2016)",
)
def test_errors_and_reversals_by_hand() -> None:
    m = analyze_reversals(CHOICE, RICHER)

    assert (m.n_trials, m.n_omissions, m.n_reversals) == (14, 2, 2)
    # 2 reversals in 14 - 2 = 12 completed trials
    assert m.reversals_per_100_trials == pytest.approx(100 * 2 / 12)

    first, second, third = m.phases
    assert (first.richer_side, first.first_trial, first.completed) == ("L", 0, True)
    assert (first.n_correct, first.n_errors, first.n_omissions) == (3, 1, 0)
    # Nothing was reversed before the initial discrimination.
    assert first.perseverative_errors is None
    assert first.reacquisition_errors is None

    # Trials 4 and 6 precede the first correct choice (trial 7); the omission
    # on trial 5 is not a correct choice. Trial 8 comes after it.
    assert (second.richer_side, second.first_trial, second.completed) == ("R", 4, True)
    assert (second.n_correct, second.n_errors, second.n_omissions) == (3, 3, 1)
    assert (second.perseverative_errors, second.reacquisition_errors) == (2, 1)

    # The session ended before the third phase did.
    assert (third.richer_side, third.first_trial, third.completed) == ("L", 11, False)
    assert (third.n_correct, third.n_errors, third.n_omissions) == (0, 2, 1)
    assert (third.perseverative_errors, third.reacquisition_errors) == (2, 0)


@pytest.mark.unit
def test_no_reversal_gives_one_open_phase() -> None:
    m = analyze_reversals(["L", "R"], ["L", "L"])
    assert (m.n_reversals, m.reversals_per_100_trials) == (0, 0.0)
    assert len(m.phases) == 1
    assert not m.phases[0].completed


@pytest.mark.unit
def test_first_choice_correct_after_reversal_is_zero_perseverative_errors() -> None:
    m = analyze_reversals(["L", "R", "L"], ["L", "R", "R"])
    assert (m.phases[1].perseverative_errors, m.phases[1].reacquisition_errors) == (0, 1)


@pytest.mark.unit
def test_rate_is_none_without_a_completed_trial() -> None:
    m = analyze_reversals([None, None], ["L", "R"])
    assert (m.n_omissions, m.reversals_per_100_trials) == (2, None)


@pytest.mark.unit
@pytest.mark.reference(
    module="reversal_learning",
    verdict="definition",
    source="Bari et al. (2010)",
)
def test_win_stay_lose_shift_by_hand() -> None:
    m = analyze_win_stay_lose_shift(CHOICE, REINF)
    # Reinforced: 1, 2, 6, 7, 9, 10, 11. Same side next: 1, 2, 9, 10, 11.
    assert (m.n_win_stay, m.n_win) == (5, 7)
    assert m.win_stay == pytest.approx(5 / 7)
    # Not reinforced: 0, 3, 4, 8, 12. Other side next: 0, 8. Omissions follow 4 and 12.
    assert (m.n_lose_shift, m.n_lose) == (2, 5)
    assert m.lose_shift == pytest.approx(2 / 5)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("no_next_choice", "win", "lose"),
    [
        ("count", (5, 7), (2, 5)),
        ("drop", (5, 7), (2, 3)),  # trials 4 and 12 leave the denominator
        ("skip", (5, 7), (2, 4)),  # trial 4 is compared with trial 6; 12 has no later choice
    ],
)
def test_no_next_choice(no_next_choice: str, win: tuple[int, int], lose: tuple[int, int]) -> None:
    m = analyze_win_stay_lose_shift(CHOICE, REINF, no_next_choice=no_next_choice)  # type: ignore[arg-type]
    assert (m.n_win_stay, m.n_win) == win
    assert (m.n_lose_shift, m.n_lose) == lose


@pytest.mark.unit
def test_last_trial_of_the_session() -> None:
    # Two reinforced choices; only the first has a next trial.
    count = analyze_win_stay_lose_shift(["L", "L"], [True, True])
    drop = analyze_win_stay_lose_shift(["L", "L"], [True, True], no_next_choice="drop")
    assert (count.n_win_stay, count.n_win) == (1, 2)
    assert (drop.n_win_stay, drop.n_win) == (1, 1)
    assert count.lose_shift is None


@pytest.mark.unit
@pytest.mark.parametrize(
    ("previous", "win", "lose"),
    [("correct", (4, 5), (0, 1)), ("incorrect", (1, 2), (2, 4))],
)
def test_split_by_the_preceding_choice(
    previous: str, win: tuple[int, int], lose: tuple[int, int]
) -> None:
    m = analyze_win_stay_lose_shift(CHOICE, REINF, RICHER, previous_choice=previous)  # type: ignore[arg-type]
    assert (m.n_win_stay, m.n_win) == win
    assert (m.n_lose_shift, m.n_lose) == lose


@pytest.mark.unit
def test_leaving_out_pairs_that_span_a_reversal() -> None:
    # Pairs 3-4 (not reinforced) and 10-11 (reinforced) span a reversal.
    m = analyze_win_stay_lose_shift(CHOICE, REINF, RICHER, across_reversals=False)
    assert (m.n_win_stay, m.n_win) == (4, 6)
    assert (m.n_lose_shift, m.n_lose) == (2, 4)


@pytest.mark.unit
def test_two_reversals_during_skipped_omissions_still_span_a_reversal() -> None:
    m = analyze_win_stay_lose_shift(
        ["L", None, "L"],
        [True, False, False],
        ["L", "R", "L"],
        no_next_choice="skip",
        across_reversals=False,
    )
    assert m.n_win == 0


@pytest.mark.unit
def test_invalid_input_raises() -> None:
    with pytest.raises(ValueError, match="same length"):
        analyze_reversals(["L"], ["L", "R"])
    with pytest.raises(ValueError, match="same length"):
        analyze_win_stay_lose_shift(["L"], [True, False])
    with pytest.raises(ValueError, match="same length"):
        analyze_win_stay_lose_shift(["L"], [True], ["L", "R"])
    with pytest.raises(ValueError, match="at least one trial"):
        analyze_reversals([], [])
    with pytest.raises(ValueError, match="at least one trial"):
        analyze_win_stay_lose_shift([], [])
    with pytest.raises(ValueError, match="omission"):
        analyze_win_stay_lose_shift([None], [True])
    with pytest.raises(ValueError, match="reinforced"):
        analyze_win_stay_lose_shift(["L"], [float("nan")])  # type: ignore[list-item]
    with pytest.raises(ValueError, match="None"):
        analyze_reversals([float("nan")], ["L"])
    with pytest.raises(ValueError, match="richer_sides"):
        analyze_reversals(["L"], [None])
    with pytest.raises(ValueError, match="richer_sides is required"):
        analyze_win_stay_lose_shift(["L"], [True], previous_choice="correct")
    with pytest.raises(ValueError, match="richer_sides is required"):
        analyze_win_stay_lose_shift(["L"], [True], across_reversals=False)
    with pytest.raises(ValueError, match="no_next_choice"):
        analyze_win_stay_lose_shift(["L"], [True], no_next_choice="x")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="previous_choice"):
        analyze_win_stay_lose_shift(["L"], [True], previous_choice="x")  # type: ignore[arg-type]


@pytest.mark.unit
def test_labels_that_never_match_raise() -> None:
    with pytest.raises(ValueError, match="labels"):
        analyze_reversals(["left", "right"], ["L", "R"])
