"""Scoring of the Monetary Choice Questionnaire (MCQ).

Each item of the questionnaire is a choice between a smaller amount now
(``V``) and a larger amount (``A``) after a delay (``D``). Under Mazur's
(1987) hyperbola ``V = A / (1 + k * D)`` a person is indifferent between the
two at

    ``k = (A / V - 1) / D``    (Kaplan et al., 2016, Equation 5)

Choosing the immediate amount implies a discounting rate at or above that
``k``, choosing the delayed amount one at or below it. The items, ordered by
``k``, form a ladder ``k_1 ... k_n``, and the score is the place on the ladder
that agrees with the most choices.

Two procedures are in print:

- Kirby, Petry, and Bickel (1999) assign one of ten values: the geometric
  midpoints between their nine levels of ``k`` and the two end values.
- Kaplan et al. (2016), who published a scoring spreadsheet, treat every item
  as its own step, so 27 items have 28 places to cut the ladder.

**This module implements the second procedure.** The two can differ when the
choices change between items built for the same level of ``k``. State the
procedure when you report ``k``.

For a cut after item ``j`` (``j = 0 ... n``):

1. The consistent choices are the immediate choices at items ``1 ... j`` plus
   the delayed choices at items ``j + 1 ... n``.
2. The value of the cut is ``sqrt(k_j * k_{j+1})``. At the lower end
   ``k_0 = k_1``, so choosing every delayed amount gives ``k_1``. At the upper
   end ``k_{n+1}`` is ``k_n``, or ``overall_edge_k`` for the whole set.
3. The assigned ``k`` is the geometric mean of the values of all cuts with the
   largest number of consistent choices.
4. ``consistency`` is that largest number divided by ``n``.

The same steps are applied to the items of each reward magnitude. The
geometric mean of those ``k`` values is ``geomean_k``, the composite ``k`` of
Kaplan et al. (2016).

Kaplan et al. (2016) do not spell out the two ends in step 2. They are taken
from the R package beezdiscounting, which follows the spreadsheet and uses 0.25
as the upper end for the 27 items together: pass ``overall_edge_k=0.25`` to
score that questionnaire the same way.

Choices all on one side get an end value of the ladder, as in Kirby et al.
(1999); the true ``k`` may lie beyond it. A missing choice is an error:
Kaplan et al. (2016) score complete response sets only, and Kirby et al. (1999)
do not describe another treatment. No choice pattern is rejected for low
consistency; Kaplan et al. (2016) recommend examining individual patterns when
it is below .75.

The amounts and delays of the published questionnaire are not included. Pass
them as :class:`MonetaryChoiceItem` objects.

References
----------
Kaplan, B. A., Amlung, M., Reed, D. D., Jarmolowicz, D. P., McKerchar, T. L.,
    & Lemley, S. M. (2016). Automating scoring of delay discounting for the
    21- and 27-item Monetary Choice Questionnaires. *The Behavior Analyst*,
    *39*(2), 293-304. https://doi.org/10.1007/s40614-016-0070-9

Kirby, K. N., Petry, N. M., & Bickel, W. K. (1999). Heroin addicts have higher
    discount rates for delayed rewards than non-drug-using controls. *Journal
    of Experimental Psychology: General*, *128*(1), 78-87.
    https://doi.org/10.1037/0096-3445.128.1.78

Mazur, J. E. (1987). An adjusting procedure for studying delayed
    reinforcement. In M. L. Commons, J. E. Mazur, J. A. Nevin, &
    H. Rachlin (Eds.), *Quantitative analyses of behavior, Vol. 5:
    The effect of delay and of intervening events on reinforcement
    value* (pp. 55-73). Lawrence Erlbaum Associates.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

# Items built for the same level of k differ by rounding of the amounts (up to
# 2.6 % in the 27-item questionnaire, whose levels are more than a factor of 2
# apart), so a small step down is part of the ladder. A larger one means the
# items are not sorted by k.
_MAX_DROP = 0.1


@dataclass(frozen=True)
class MonetaryChoiceItem:
    """One choice of the questionnaire.

    Attributes
    ----------
    item_id : int or str
        Identifier used as the key of the response.
    immediate_amount : float
        Smaller amount available now (positive).
    delayed_amount : float
        Larger amount available after ``delay``.
    delay : float
        Delay of the larger amount (positive). ``k`` is in the inverse of its
        unit; the published questionnaire uses days.
    magnitude : str or None
        Reward-size category, such as ``"small"``. Give it for every item or
        for none.
    """

    item_id: int | str
    immediate_amount: float
    delayed_amount: float
    delay: float
    magnitude: str | None = None


@dataclass(frozen=True)
class MonetaryChoiceLadderScore:
    """Score of one ordered set of items.

    Attributes
    ----------
    k : float
        Assigned discounting rate.
    consistency : float
        Proportion of choices consistent with the assigned ``k``.
    proportion_delayed : float
        Proportion of choices of the larger, delayed amount.
    n_items : int
        Number of items.
    """

    k: float
    consistency: float
    proportion_delayed: float
    n_items: int


@dataclass(frozen=True)
class MonetaryChoiceScore:
    """Score of a questionnaire.

    Attributes
    ----------
    overall : MonetaryChoiceLadderScore
        Score of all items together.
    by_magnitude : dict of str to MonetaryChoiceLadderScore
        Score per reward magnitude, in the order the magnitudes first appear;
        empty when the items carry no magnitude.
    geomean_k : float or None
        Geometric mean of the ``k`` values in ``by_magnitude``; ``None`` when
        the items carry no magnitude.
    """

    overall: MonetaryChoiceLadderScore
    by_magnitude: dict[str, MonetaryChoiceLadderScore]
    geomean_k: float | None


def indifference_k(immediate_amount: float, delayed_amount: float, delay: float) -> float:
    """Discounting rate at which the two options of an item are equal in value.

    ``k = (delayed_amount / immediate_amount - 1) / delay`` (Kaplan et al.,
    2016, Equation 5).

    Raises
    ------
    ValueError
        If an argument is not finite, ``immediate_amount`` or ``delay`` is not
        positive, or ``delayed_amount`` is not larger than ``immediate_amount``.
    """
    if not all(math.isfinite(x) for x in (immediate_amount, delayed_amount, delay)):
        raise ValueError(
            "amounts and delay must be finite, got "
            f"{immediate_amount}, {delayed_amount} and {delay}"
        )
    if immediate_amount <= 0.0:
        raise ValueError(f"immediate_amount must be positive, got {immediate_amount}")
    if delayed_amount <= immediate_amount:
        raise ValueError(
            "delayed_amount must be larger than immediate_amount, got "
            f"{delayed_amount} and {immediate_amount}"
        )
    if delay <= 0.0:
        raise ValueError(f"delay must be positive, got {delay}")
    return (delayed_amount / immediate_amount - 1.0) / delay


def _geometric_mean(values: Sequence[float]) -> float:
    return math.exp(math.fsum(math.log(v) for v in values) / len(values))


def _item_ks(items: Sequence[MonetaryChoiceItem]) -> list[float]:
    """Indifference k of each item, checking that the items form a ladder."""
    if not items:
        raise ValueError("scoring requires at least one item")
    seen: set[int | str] = set()
    ks: list[float] = []
    for item in items:
        if item.item_id in seen:
            raise ValueError(f"duplicate item_id in items: {item.item_id!r}")
        seen.add(item.item_id)
        try:
            k = indifference_k(item.immediate_amount, item.delayed_amount, item.delay)
        except ValueError as error:
            raise ValueError(f"item {item.item_id!r}: {error}") from error
        if ks and k < (1.0 - _MAX_DROP) * max(ks):
            raise ValueError(
                "items must be in ascending order of their indifference k, not in order of "
                f"presentation; item {item.item_id!r} (k = {k:.6g}) follows an item with "
                f"k = {max(ks):.6g}"
            )
        ks.append(k)

    unlabelled = [item.item_id for item in items if item.magnitude is None]
    if unlabelled and len(unlabelled) < len(items):
        raise ValueError(
            f"magnitude must be given for every item or for none; missing for {unlabelled}"
        )
    return ks


def _choices(
    responses: Mapping[int | str, int], items: Sequence[MonetaryChoiceItem]
) -> list[int]:
    """Responses in the order of the items, complete and coded 0 / 1."""
    ids = [item.item_id for item in items]
    unknown = [key for key in responses if key not in set(ids)]
    if unknown:
        raise ValueError(f"responses to items that are not in items: {unknown}")
    values = [responses.get(i) for i in ids]
    # NaN is how tabular data mark a blank cell; it is the only value != itself.
    missing = [i for i, v in zip(ids, values, strict=True) if v is None or v != v]
    if missing:
        raise ValueError(f"every item needs a response; missing for {missing}")
    invalid = [i for i, v in zip(ids, values, strict=True) if v not in (0, 1)]
    if invalid:
        raise ValueError(
            f"responses must be 0 (immediate) or 1 (delayed); other values for {invalid}"
        )
    return [1 if v == 1 else 0 for v in values]


def _score_ladder(
    choices: Sequence[int], ks: Sequence[float], edge_k: float
) -> MonetaryChoiceLadderScore:
    n = len(choices)
    delayed = sum(choices)
    # consistent[j]: immediate choices among the first j items plus delayed
    # choices among the rest.
    consistent = [delayed]
    for choice in choices:
        consistent.append(consistent[-1] + (1 if choice == 0 else -1))
    best = max(consistent)

    ladder = [ks[0], *ks, edge_k]
    tied = [
        math.sqrt(ladder[j] * ladder[j + 1]) for j, count in enumerate(consistent) if count == best
    ]
    return MonetaryChoiceLadderScore(
        k=_geometric_mean(tied),
        consistency=best / n,
        proportion_delayed=delayed / n,
        n_items=n,
    )


def score_monetary_choice(
    responses: Mapping[int | str, int],
    items: Sequence[MonetaryChoiceItem],
    *,
    overall_edge_k: float | None = None,
) -> MonetaryChoiceScore:
    """Score one person's choices on the Monetary Choice Questionnaire.

    The procedure is that of Kaplan et al. (2016); the module docstring gives
    the steps and how it differs from Kirby et al. (1999).

    Parameters
    ----------
    responses : mapping of item_id to int
        ``0`` for the smaller, immediate amount and ``1`` for the larger,
        delayed amount, for every item.
    items : sequence of MonetaryChoiceItem
        The items in ascending order of their indifference ``k``, which is not
        the order in which the questionnaire presents them. The order is used
        as given: items built for the same level of ``k`` may be slightly out
        of order (up to 10 % below the largest ``k`` so far).
    overall_edge_k : float, optional
        Value beyond the last item for the ladder of all items. It matters only
        when the cut after the last item is among the best ones, as when every
        choice is immediate. By default the ``k`` of the last item. Ladders per
        magnitude always use their own last item.

    Returns
    -------
    MonetaryChoiceScore

    Raises
    ------
    ValueError
        If a response is missing, is not 0 or 1, or belongs to no item; if there
        are no items, an ``item_id`` is repeated, an item has no positive
        indifference ``k``, the items are not in ascending order of ``k``, or
        only some items have a magnitude; if ``overall_edge_k`` is not positive
        and finite.
    """
    ks = _item_ks(items)
    choices = _choices(responses, items)
    if overall_edge_k is not None and not (math.isfinite(overall_edge_k) and overall_edge_k > 0.0):
        raise ValueError(f"overall_edge_k must be positive and finite, got {overall_edge_k}")

    overall = _score_ladder(choices, ks, ks[-1] if overall_edge_k is None else overall_edge_k)

    by_magnitude: dict[str, MonetaryChoiceLadderScore] = {}
    for magnitude in dict.fromkeys(item.magnitude for item in items):
        if magnitude is None:
            break
        rows = [i for i, item in enumerate(items) if item.magnitude == magnitude]
        magnitude_ks = [ks[i] for i in rows]
        by_magnitude[magnitude] = _score_ladder(
            [choices[i] for i in rows], magnitude_ks, magnitude_ks[-1]
        )

    return MonetaryChoiceScore(
        overall=overall,
        by_magnitude=by_magnitude,
        geomean_k=_geometric_mean([s.k for s in by_magnitude.values()]) if by_magnitude else None,
    )
