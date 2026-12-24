"""Tests for the scoring of the Monetary Choice Questionnaire.

The items are made up so that every expected value can be worked out by hand:
100 now or 200 after 100, 10 or 1 days is an indifference k of 0.01, 0.1 or 1.
"""

from __future__ import annotations

import math

import pytest

from session_analyzer.analytics.monetary_choice import (
    MonetaryChoiceItem,
    MonetaryChoiceLadderScore,
    MonetaryChoiceScore,
    indifference_k,
    score_monetary_choice,
)

NOW, LATER = 0, 1


def _item(item_id: int | str, delay: float, magnitude: str | None = None) -> MonetaryChoiceItem:
    return MonetaryChoiceItem(
        item_id=item_id,
        immediate_amount=100.0,
        delayed_amount=200.0,
        delay=delay,
        magnitude=magnitude,
    )


THREE_ITEMS = [_item("a", 100.0), _item("b", 10.0), _item("c", 1.0)]  # k = 0.01, 0.1, 1

# Two magnitudes at each of the three k values.
SIX_ITEMS = [
    _item(1, 100.0, "small"),
    _item(2, 100.0, "large"),
    _item(3, 10.0, "small"),
    _item(4, 10.0, "large"),
    _item(5, 1.0, "small"),
    _item(6, 1.0, "large"),
]
SIX_RESPONSES = {1: NOW, 2: LATER, 3: NOW, 4: LATER, 5: LATER, 6: LATER}


@pytest.mark.unit
def test_indifference_k_of_the_worked_example_of_kaplan_2016() -> None:
    # Equation 6: 11 now or 30 in 7 days.
    assert indifference_k(11.0, 30.0, 7.0) == pytest.approx(0.246753, abs=5e-7)


@pytest.mark.unit
@pytest.mark.reference(
    module="monetary_choice", verdict="definition", source="Kaplan et al. (2016)"
)
@pytest.mark.parametrize(
    ("choices", "k", "consistency", "proportion_delayed"),
    [
        # Consistent counts at the four cut points: 1, 2, 3, 2.
        ((NOW, NOW, LATER), math.sqrt(0.1 * 1.0), 1.0, 1 / 3),
        # 2, 1, 2, 1: the geometric mean of the values at the two tied cut points.
        ((LATER, NOW, LATER), math.sqrt(0.01 * math.sqrt(0.1 * 1.0)), 2 / 3, 2 / 3),
        # Choices all on one side take the value at the end of the ladder.
        ((LATER, LATER, LATER), 0.01, 1.0, 1.0),
        ((NOW, NOW, NOW), 1.0, 1.0, 0.0),
    ],
)
def test_ladder_equals_the_hand_computation(
    choices: tuple[int, int, int], k: float, consistency: float, proportion_delayed: float
) -> None:
    score = score_monetary_choice(dict(zip("abc", choices, strict=True)), THREE_ITEMS)

    assert isinstance(score, MonetaryChoiceScore)
    assert isinstance(score.overall, MonetaryChoiceLadderScore)
    assert score.overall.k == pytest.approx(k, rel=1e-12)
    assert score.overall.consistency == pytest.approx(consistency)
    assert score.overall.proportion_delayed == pytest.approx(proportion_delayed)
    assert score.overall.n_items == 3
    assert score.by_magnitude == {}
    assert score.geomean_k is None


@pytest.mark.unit
def test_scores_each_magnitude_and_their_geometric_mean() -> None:
    score = score_monetary_choice(SIX_RESPONSES, SIX_ITEMS)

    # Overall choices 0, 1, 0, 1, 1, 1: five consistent choices with the cut
    # after item 1 (k = 0.01) and after item 3 (k = 0.1). Both cuts lie between
    # two items of the same k.
    assert score.overall.k == pytest.approx(math.sqrt(0.01 * 0.1), rel=1e-12)
    assert score.overall.consistency == pytest.approx(5 / 6)
    assert score.overall.proportion_delayed == pytest.approx(4 / 6)

    assert list(score.by_magnitude) == ["small", "large"]
    small, large = score.by_magnitude["small"], score.by_magnitude["large"]
    assert small.k == pytest.approx(math.sqrt(0.1 * 1.0), rel=1e-12)
    assert large.k == pytest.approx(0.01, rel=1e-12)
    assert (small.n_items, large.n_items) == (3, 3)
    assert score.geomean_k == pytest.approx(math.sqrt(math.sqrt(0.1) * 0.01), rel=1e-12)


@pytest.mark.unit
def test_overall_edge_k_applies_to_the_overall_ladder_only() -> None:
    score = score_monetary_choice(dict.fromkeys(range(1, 7), NOW), SIX_ITEMS, overall_edge_k=4.0)
    assert score.overall.k == pytest.approx(2.0)  # sqrt(1 * 4)
    assert score.by_magnitude["small"].k == pytest.approx(1.0)
    assert score.by_magnitude["large"].k == pytest.approx(1.0)


@pytest.mark.unit
def test_order_of_the_responses_does_not_matter() -> None:
    backwards = dict(reversed(list(SIX_RESPONSES.items())))
    assert score_monetary_choice(backwards, SIX_ITEMS) == score_monetary_choice(
        SIX_RESPONSES, SIX_ITEMS
    )


@pytest.mark.unit
@pytest.mark.parametrize("blank", ["absent", None, math.nan])
def test_missing_response_raises_and_names_the_item(blank: object) -> None:
    responses: dict = {"a": NOW, "b": blank, "c": LATER}
    if blank == "absent":
        del responses["b"]
    with pytest.raises(ValueError, match=r"missing.*'b'"):
        score_monetary_choice(responses, THREE_ITEMS)


@pytest.mark.unit
@pytest.mark.parametrize("bad", [2, -1, 0.5, "1"])
def test_response_other_than_0_or_1_raises(bad: object) -> None:
    responses: dict = {"a": NOW, "b": bad, "c": LATER}
    with pytest.raises(ValueError, match=r"0 .*or 1 .*'b'"):
        score_monetary_choice(responses, THREE_ITEMS)


@pytest.mark.unit
def test_response_to_an_unknown_item_raises() -> None:
    with pytest.raises(ValueError, match=r"not in items.*'z'"):
        score_monetary_choice({"a": 0, "b": 0, "c": 1, "z": 1}, THREE_ITEMS)


@pytest.mark.unit
def test_no_items_or_duplicate_items_raise() -> None:
    with pytest.raises(ValueError, match="at least one item"):
        score_monetary_choice({}, [])
    with pytest.raises(ValueError, match=r"duplicate item_id.*'a'"):
        score_monetary_choice({"a": 0}, [_item("a", 100.0), _item("a", 10.0)])


@pytest.mark.unit
def test_magnitude_on_some_items_only_raises() -> None:
    items = [_item("a", 100.0, "small"), _item("b", 10.0)]
    with pytest.raises(ValueError, match=r"magnitude.*'b'"):
        score_monetary_choice({"a": 0, "b": 1}, items)


@pytest.mark.unit
def test_items_in_order_of_presentation_raise() -> None:
    # k = 0.1, 0.01, 1: a cut point has no meaning in this order.
    items = [THREE_ITEMS[1], THREE_ITEMS[0], THREE_ITEMS[2]]
    with pytest.raises(ValueError, match=r"ascending.*'a'"):
        score_monetary_choice({"a": 0, "b": 0, "c": 1}, items)


@pytest.mark.unit
def test_near_equal_k_may_be_out_of_order() -> None:
    # Items built for the same k differ slightly; their given order is kept.
    items = [_item("a", 100.0), _item("b", 10.0), _item("c", 10.1), _item("d", 1.0)]
    score = score_monetary_choice({"a": 0, "b": 0, "c": 1, "d": 1}, items)
    assert score.overall.k == pytest.approx(math.sqrt(0.1 * (1 / 10.1)), rel=1e-12)
    assert score.overall.consistency == 1.0


@pytest.mark.unit
@pytest.mark.parametrize(
    ("immediate", "delayed", "delay", "message"),
    [
        (0.0, 30.0, 7.0, "immediate_amount"),
        (30.0, 30.0, 7.0, "delayed_amount"),
        (31.0, 30.0, 7.0, "delayed_amount"),
        (11.0, 30.0, 0.0, "delay"),
        (11.0, 30.0, -7.0, "delay"),
        (math.nan, 30.0, 7.0, "finite"),
        (11.0, math.inf, 7.0, "finite"),
        (11.0, 30.0, math.inf, "finite"),
    ],
)
def test_indifference_k_rejects_items_without_a_positive_k(
    immediate: float, delayed: float, delay: float, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        indifference_k(immediate, delayed, delay)


@pytest.mark.unit
def test_invalid_item_is_named_in_the_error() -> None:
    with pytest.raises(ValueError, match=r"'b'.*delay"):
        score_monetary_choice({"a": 0, "b": 1}, [_item("a", 100.0), _item("b", 0.0)])


@pytest.mark.unit
@pytest.mark.parametrize("edge", [0.0, -0.25, math.nan, math.inf])
def test_overall_edge_k_must_be_positive_and_finite(edge: float) -> None:
    with pytest.raises(ValueError, match="overall_edge_k"):
        score_monetary_choice({"a": 0, "b": 0, "c": 0}, THREE_ITEMS, overall_edge_k=edge)
