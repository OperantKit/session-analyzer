"""Tests for single-case design non-overlap effect sizes (NAP / PND / Tau / Tau-U).

Expected values are printed in the articles below or counted by hand; none
was derived from this implementation.

- Parker, Vannest & Davis (2011): the nine indices worked on one data set.
- Parker & Vannest (2009): the worked NAP example.
- Parker, Vannest, Davis & Sauber (2011), Table 1: counts and Tau values
  for A = 2,3,5,3 / B = 4,5,5,7,6.
- Pustejovsky (2016), "What is Tau-U?": original vs revised denominator.

The tau-b rows are checked on a small made-up series with ties, counted by
hand and compared with ``scipy.stats.kendalltau``. Every external source is
listed in ``tests/REFERENCE_SOURCES.md``.
"""

from __future__ import annotations

import math

import pytest
from scipy.stats import kendalltau

from session_analyzer.analytics.single_case import (
    NonOverlapResult,
    SingleCaseSeries,
    TauUTable,
    nap,
    nonoverlap,
    pnd,
    select_phases,
    tau,
    tau_u,
    tau_u_table,
)

# Parker, Vannest & Davis (2011), the points of Figure 1. The article draws the
# series without listing it; SingleCaseES and Pustejovsky (2016) list the values.
P2011B_A = (20, 20, 26, 25, 22, 23)
P2011B_B = (28, 25, 24, 27, 30, 30, 29)
# Parker & Vannest (2009), p. 360: the values are listed in the text.
PV2009_A = (4, 3, 4, 3, 4, 7, 5, 2, 3, 2)
PV2009_B = (5, 9, 7, 9, 7, 5, 9, 11, 11, 10, 9)
# Parker, Vannest, Davis & Sauber (2011), p. 286.
P2011_A = (2, 3, 5, 3)
P2011_B = (4, 5, 5, 7, 6)
# Made up for this file; ties within and between the phases.
TIED_A = (3, 5, 4, 4)
TIED_B = (4, 6, 5, 7, 7)

EXACT = 5e-7
DISPLAY = 5e-3  # Table 1 prints 2 decimals

AVB = "A vs. B"
TREND_A = "Trend A"
TREND_B = "Trend B"
AVB_MINUS_A = "A vs. B - Trend A"
AVB_PLUS_B = "A vs. B + Trend B"
AVB_PLUS_B_MINUS_A = "A vs. B + Trend B - Trend A"


def _flip(values: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(-v for v in values)


# --------------------------------------------------------------------------
# Values printed in the articles
# --------------------------------------------------------------------------
#
# Parker, R. I., Vannest, K. J., & Davis, J. L. (2011). Effect size in
# single-case research: A review of nine nonoverlap techniques. Behavior
# Modification, 35(4), 303-322. https://doi.org/10.1177/0145445511399147
# Page numbers below are those of the online-first version (1-20).
#
# Parker, R. I., & Vannest, K. J. (2009). An improved effect size for
# single-case research: Nonoverlap of all pairs. Behavior Therapy, 40(4),
# 357-367. https://doi.org/10.1016/j.beth.2008.10.006


@pytest.mark.unit
@pytest.mark.reference(
    module="single_case",
    verdict="published",
    source="Parker, Vannest & Davis (2011)",
)
def test_nap_parker_vannest_davis_2011() -> None:
    # Figure 1g and p. 10: (38 + .5) / 42.
    assert nap(P2011B_A, P2011B_B) == pytest.approx(38.5 / 42, abs=EXACT)


@pytest.mark.unit
def test_pnd_parker_vannest_davis_2011() -> None:
    # Figure 1b and p. 8: 5 / 7.
    assert pnd(P2011B_A, P2011B_B) == pytest.approx(5 / 7, abs=EXACT)


@pytest.mark.unit
def test_tau_parker_vannest_davis_2011() -> None:
    # Figure 1h and p. 11: (38 - 3) / 42.
    assert tau(P2011B_A, P2011B_B) == pytest.approx(35 / 42, abs=EXACT)


@pytest.mark.unit
def test_tau_u_default_parker_vannest_davis_2011() -> None:
    # p. 12: S = 31 over 6 x 7 = 42 pairs.
    assert tau_u(P2011B_A, P2011B_B) == pytest.approx(31 / 42, abs=EXACT)


@pytest.mark.unit
def test_tau_u_parker_original_denominator_pustejovsky() -> None:
    got = tau_u(P2011B_A, P2011B_B, method="parker_original")
    assert got == pytest.approx(0.5438596, abs=EXACT)


@pytest.mark.unit
def test_nap_parker_vannest_2009_example() -> None:
    # p. 361: 106 / 110.
    assert nap(PV2009_A, PV2009_B) == pytest.approx(106 / 110, abs=EXACT)


# --------------------------------------------------------------------------
# Pustejovsky (2016): original vs revised denominator
# --------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize(
    ("a", "b", "original", "revised"),
    [
        ((2, 3, 5, 3), (4, 5, 5, 7, 6), 0.5000000, 0.6500000),
        (P2011B_A, P2011B_B, 0.5438596, 0.7380952),
        ((3, 3, 4, 5), (4, 5, 6, 7, 7), 0.4230769, 0.5500000),
        ((22, 21, 23, 23, 23, 22), (24, 22, 23, 23, 24, 26, 25), 0.4385965, 0.5952381),
    ],
)
def test_tau_u_pustejovsky_table(
    a: tuple[int, ...], b: tuple[int, ...], original: float, revised: float
) -> None:
    assert tau_u(a, b, method="parker_original") == pytest.approx(original, abs=EXACT)
    assert tau_u(a, b, method="singlecasees") == pytest.approx(revised, abs=EXACT)


# --------------------------------------------------------------------------
# Parker, Vannest, Davis & Sauber (2011) Table 1
# --------------------------------------------------------------------------
#
# Parker, R. I., Vannest, K. J., Davis, J. L., & Sauber, S. B. (2011).
# Combining nonoverlap and trend for single-case research: Tau-U. Behavior
# Therapy, 42(2), 284-299. https://doi.org/10.1016/j.beth.2010.08.006
# Table 1 is on p. 291; the worked steps are on p. 292.


@pytest.mark.unit
def test_parker2011_table1_counts() -> None:
    table = tau_u_table(P2011_A, P2011_B, method="singlecasees")
    avb = table.row(AVB)
    assert (avb.pairs, avb.pos, avb.neg, avb.s) == (20, 17, 1, 16)
    trend_a = table.row(TREND_A)
    assert (trend_a.pairs, trend_a.pos, trend_a.neg, trend_a.s) == (6, 4, 1, 3)
    trend_b = table.row(TREND_B)
    assert (trend_b.pairs, trend_b.pos, trend_b.neg, trend_b.s) == (10, 8, 1, 7)
    plus_b = table.row(AVB_PLUS_B)
    # Table 1 prints #neg = 3 for this column, a misprint: the worked
    # example in the same paper reads "Obtain S = (25 - 2) = 23", and the
    # partition counts are stated to be strictly additive (1 + 1 = 2).
    assert (plus_b.pairs, plus_b.pos, plus_b.neg, plus_b.s) == (30, 25, 2, 23)
    assert plus_b.tau == pytest.approx(23 / 30, abs=EXACT)
    full = table.row(AVB_PLUS_B_MINUS_A)
    assert (full.pairs, full.pos, full.neg, full.s) == (36, 26, 6, 20)


@pytest.mark.unit
def test_parker2011_tau_values() -> None:
    # Table 1 prints .80, .77 and .56. It has no A vs. B - Trend A column: .65 is
    # its S = 16 - 3 over the 20 A x B pairs, as in Pustejovsky (2016).
    table = tau_u_table(P2011_A, P2011_B, method="singlecasees")
    assert table.row(AVB).tau == pytest.approx(0.80, abs=DISPLAY)
    assert table.row(AVB_MINUS_A).tau == pytest.approx(0.65, abs=DISPLAY)
    assert table.row(AVB_PLUS_B).tau == pytest.approx(0.77, abs=DISPLAY)
    assert table.row(AVB_PLUS_B_MINUS_A).tau == pytest.approx(0.56, abs=DISPLAY)


@pytest.mark.unit
def test_parker2011_original_control_method() -> None:
    # Table 1: 20 / 36 = .56. The other row has S = 16 - 3 = 13 over 20 + 6 pairs,
    # the value Pustejovsky (2016) gives for the original denominator.
    table = tau_u_table(P2011_A, P2011_B, method="parker_original")
    assert table.row(AVB_PLUS_B_MINUS_A).tau == pytest.approx(20 / 36, abs=EXACT)
    assert table.row(AVB_MINUS_A).tau == pytest.approx(0.5, abs=EXACT)


# --------------------------------------------------------------------------
# tau-b denominators, counted by hand on a series with ties
# --------------------------------------------------------------------------


@pytest.mark.unit
def test_tau_b_table_by_hand() -> None:
    table = tau_u_table(TIED_A, TIED_B, method="scan_complete_b")
    # Tied values over both phases: 4 three times, 5 and 7 twice = 3 + 1 + 1
    # pairs of the 36, so 31 remain. The coding vector leaves 26, 30 or 36.
    want = {
        AVB: (20, 16, 1, 3, 15, 18.5),
        TREND_A: (6, 3, 2, 1, 1, math.sqrt(5 * 6)),
        TREND_B: (10, 8, 1, 1, 7, math.sqrt(9 * 10)),
        AVB_MINUS_A: (26, 18, 4, 4, 14, math.sqrt(31 * 26)),
        AVB_PLUS_B: (30, 24, 2, 4, 22, math.sqrt(31 * 30)),
        AVB_PLUS_B_MINUS_A: (36, 26, 5, 5, 21, math.sqrt(31 * 36)),
    }
    assert [r.label for r in table.rows] == list(want)
    for row in table.rows:
        pairs, pos, neg, ties, s, d = want[row.label]
        assert (row.pairs, row.pos, row.neg, row.ties, row.s) == (pairs, pos, neg, ties, s)
        assert row.d == pytest.approx(d, rel=1e-12)
        assert row.tau == pytest.approx(s / d, rel=1e-12)
    assert tau_u(TIED_A, TIED_B, method="scan_complete_b") == table.row(AVB_MINUS_A).tau


@pytest.mark.unit
@pytest.mark.parametrize(
    ("label", "values", "coding"),
    [
        (TREND_A, TIED_A, (1, 2, 3, 4)),
        (TREND_B, TIED_B, (1, 2, 3, 4, 5)),
        (AVB_MINUS_A, TIED_A + TIED_B, (4, 3, 2, 1, 5, 5, 5, 5, 5)),
        (AVB_PLUS_B, TIED_A + TIED_B, (0, 0, 0, 0, 5, 6, 7, 8, 9)),
        (AVB_PLUS_B_MINUS_A, TIED_A + TIED_B, (4, 3, 2, 1, 5, 6, 7, 8, 9)),
    ],
)
def test_tau_b_rows_equal_scipy_kendalltau(
    label: str, values: tuple[int, ...], coding: tuple[int, ...]
) -> None:
    table = tau_u_table(TIED_A, TIED_B, method="scan_complete_b")
    assert table.row(label).tau == pytest.approx(kendalltau(values, coding).statistic, rel=1e-12)


@pytest.mark.unit
def test_overlap_and_both_tau_a_denominators_by_hand_with_ties() -> None:
    # 16 of 20 pairs improve, 3 tie; 6, 7, 7 exceed A's maximum 5.
    assert nap(TIED_A, TIED_B) == pytest.approx(17.5 / 20)
    assert pnd(TIED_A, TIED_B) == pytest.approx(3 / 5)
    # S = 15 - 1 over m n = 20, or over 20 + 6.
    assert tau_u(TIED_A, TIED_B, method="singlecasees") == pytest.approx(14 / 20)
    assert tau_u(TIED_A, TIED_B, method="parker_original") == pytest.approx(14 / 26)


# --------------------------------------------------------------------------
# Improvement direction
# --------------------------------------------------------------------------


@pytest.mark.unit
def test_decrease_mirrors_increase_on_negated_data() -> None:
    a, b = _flip(P2011B_A), _flip(P2011B_B)
    assert nap(a, b, improvement="decrease") == pytest.approx(38.5 / 42, abs=EXACT)
    assert pnd(a, b, improvement="decrease") == pytest.approx(5 / 7, abs=EXACT)
    assert tau(a, b, improvement="decrease") == pytest.approx(35 / 42, abs=EXACT)
    assert tau_u(a, b, improvement="decrease") == pytest.approx(31 / 42, abs=EXACT)


@pytest.mark.unit
def test_pnd_decrease_uses_baseline_minimum() -> None:
    # Baseline minimum is 3; only 1 and 2 fall strictly below it.
    assert pnd((5, 3, 4), (1, 3, 2, 6), improvement="decrease") == 0.5


@pytest.mark.unit
def test_nap_counts_ties_as_half() -> None:
    assert nap((1,), (1,)) == 0.5
    assert tau((1,), (1,)) == 0.0


@pytest.mark.unit
def test_revised_tau_u_can_exceed_one() -> None:
    # Falling baseline + complete separation: (S_AB - S_A) / mn > 1.
    assert tau_u((5, 4, 3, 2, 1), (10, 11)) > 1.0
    assert tau_u((5, 4, 3, 2, 1), (10, 11), method="parker_original") <= 1.0


# --------------------------------------------------------------------------
# Series input
# --------------------------------------------------------------------------


@pytest.mark.unit
def test_series_nonoverlap_matches_functions() -> None:
    series = SingleCaseSeries(
        values=P2011B_A + P2011B_B,
        phases=("A",) * len(P2011B_A) + ("B",) * len(P2011B_B),
        name="Case 1",
    )
    result = nonoverlap(series)
    assert isinstance(result, NonOverlapResult)
    assert result.name == "Case 1"
    assert (result.n_a, result.n_b) == (6, 7)
    assert result.nap == pytest.approx(38.5 / 42, abs=EXACT)
    assert result.nap_rescaled == pytest.approx(2 * result.nap - 1)
    assert result.pnd == pytest.approx(5 / 7, abs=EXACT)
    assert result.tau == pytest.approx(35 / 42, abs=EXACT)
    assert result.tau_u == pytest.approx(31 / 42, abs=EXACT)
    assert result.method == "singlecasees"
    assert isinstance(result.tau_u_table, TauUTable)


@pytest.mark.unit
def test_select_phases_defaults_to_first_two_labels() -> None:
    series = SingleCaseSeries(
        values=(1, 2, 3, 4, 5, 6), phases=("A1", "A1", "B1", "B1", "A2", "B2")
    )
    assert select_phases(series) == ((1.0, 2.0), (3.0, 4.0))
    pooled = select_phases(series, a=("A1", "A2"), b=("B1", "B2"))
    assert pooled == ((1.0, 2.0, 5.0), (3.0, 4.0, 6.0))


@pytest.mark.unit
def test_alternating_treatments_omits_trend_correction() -> None:
    series = SingleCaseSeries(values=(1, 5, 2, 6, 1, 7), phases=("A", "B") * 3)
    result = nonoverlap(series)
    assert result.nap == 1.0
    assert result.tau_u is None
    assert result.tau_u_table is None


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------


@pytest.mark.unit
def test_series_rejects_length_mismatch() -> None:
    with pytest.raises(ValueError, match="same length"):
        SingleCaseSeries(values=(1, 2), phases=("A",))


@pytest.mark.unit
def test_rejects_unknown_improvement() -> None:
    with pytest.raises(ValueError, match="improvement"):
        nap((1,), (2,), improvement="up")
    with pytest.raises(ValueError, match="improvement"):
        SingleCaseSeries(values=(1, 2), phases=("A", "B"), improvement="up")


@pytest.mark.unit
def test_rejects_empty_phase_and_nan() -> None:
    with pytest.raises(ValueError, match="empty"):
        nap((), (1,))
    with pytest.raises(ValueError, match="finite"):
        pnd((1, math.nan), (2,))


@pytest.mark.unit
def test_rejects_unknown_tau_u_method() -> None:
    with pytest.raises(ValueError, match="method"):
        tau_u((1, 2), (3, 4), method="tarlow")


@pytest.mark.unit
def test_select_phases_rejects_missing_label() -> None:
    series = SingleCaseSeries(values=(1, 2), phases=("A", "B"))
    with pytest.raises(ValueError, match="no observations"):
        select_phases(series, a=("A",), b=("C",))


@pytest.mark.unit
def test_single_string_label_is_one_label() -> None:
    series = SingleCaseSeries(values=(1, 2, 9, 9, 5, 6), phases=("A", "A", "B", "B", "1", "1"))
    with pytest.raises(ValueError, match="no observations"):
        select_phases(series, a="A1", b="B")
    assert select_phases(series, a="A", b="B") == ((1.0, 2.0), (9.0, 9.0))


@pytest.mark.unit
def test_default_b_skips_labels_already_in_a() -> None:
    series = SingleCaseSeries(values=(1, 2, 3, 4), phases=("A", "B", "B", "C"))
    assert select_phases(series, a=("B",)) == ((2.0, 3.0), (1.0,))


@pytest.mark.unit
def test_reused_reversal_labels_need_explicit_trend_correction() -> None:
    values = (1, 2, 8, 9, 5, 6, 3, 4)
    series = SingleCaseSeries(values=values, phases=("A", "A", "B", "B") * 2)
    assert nonoverlap(series).tau_u is None
    forced = nonoverlap(series, trend_correction=True)
    # Pooled phases are concatenated in session order: A = 1,2,5,6 / B = 8,9,3,4.
    assert forced.tau_u == tau_u((1, 2, 5, 6), (8, 9, 3, 4))
    numbered = SingleCaseSeries(
        values=values, phases=("A1", "A1", "B1", "B1", "A2", "A2", "B2", "B2")
    )
    assert nonoverlap(numbered).tau_u == pytest.approx(tau_u((1, 2), (8, 9)))
