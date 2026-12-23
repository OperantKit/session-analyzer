"""Tests for the visual-analysis aids of single-case designs.

Level, trend, variability, immediacy and overlap follow the definitions
of the What Works Clearinghouse single-case design standards
(Kratochwill et al., 2010, pp. 17-18). The standards define the measures
without a numeric example, so the expected values are worked out by hand on
a small made-up series.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from session_analyzer.analytics.single_case import SingleCaseSeries
from session_analyzer.analytics.visual_analysis import (
    PhaseContrast,
    PhaseDescriptives,
    VisualAnalysis,
    contrast_phases,
    describe_phases,
    visual_analysis,
)

# Made up for this file (A = 5, B = 6 sessions).
CASE_VALUES = (10, 12, 11, 13, 14, 20, 22, 21, 25, 24, 26)
CASE = SingleCaseSeries(values=CASE_VALUES, phases=("A",) * 5 + ("B",) * 6, name="Case 1")

# Parker, R. I., Vannest, K. J., Davis, J. L., & Sauber, S. B. (2011). Combining
# nonoverlap and trend for single-case research: Tau-U. Behavior Therapy, 42(2),
# 284-299. https://doi.org/10.1016/j.beth.2010.08.006 (values listed on p. 286).
P2011 = SingleCaseSeries(values=(2, 3, 5, 3, 4, 5, 5, 7, 6), phases=("A",) * 4 + ("B",) * 5)


# --------------------------------------------------------------------------
# Phase descriptives
# --------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.reference(
    module="visual_analysis",
    verdict="properties",
    source="Kratochwill et al. (2010)",
)
def test_trend_equals_the_least_squares_line_by_hand() -> None:
    # Sessions count from 0 in each phase.
    a, b = describe_phases(CASE)
    # A: Sxy = 9, Sxx = 10, means 2 and 12.
    assert a.slope == pytest.approx(9 / 10)
    assert a.intercept == pytest.approx(12 - 2 * 9 / 10)
    # B: Sxy = 20, Sxx = 17.5, means 2.5 and 23.
    assert b.slope == pytest.approx(8 / 7)
    assert b.intercept == pytest.approx(23 - 2.5 * 8 / 7)


@pytest.mark.unit
def test_level_and_variability_of_each_phase() -> None:
    a, b = describe_phases(CASE)
    assert isinstance(a, PhaseDescriptives)
    assert (a.label, a.n, a.start, a.stop) == ("A", 5, 0, 5)
    assert (b.label, b.n, b.start, b.stop) == ("B", 6, 5, 11)
    assert (a.mean, a.median) == pytest.approx((12.0, 12.0))
    assert (a.minimum, a.maximum) == (10.0, 14.0)
    assert (b.mean, b.median) == pytest.approx((23.0, 23.0))
    assert (b.minimum, b.maximum) == (20.0, 26.0)
    # Squared deviations sum to 10 and 28 (n - 1 degrees of freedom); the trend
    # line removes Sxy^2 / Sxx = 8.1 and 160 / 7 (n - 2 degrees of freedom).
    assert a.sd == pytest.approx(math.sqrt(10 / 4))
    assert b.sd == pytest.approx(math.sqrt(28 / 5))
    assert a.residual_sd == pytest.approx(math.sqrt(1.9 / 3))
    assert b.residual_sd == pytest.approx(math.sqrt(9 / 7))


@pytest.mark.unit
def test_short_phases_return_nan_where_undefined() -> None:
    series = SingleCaseSeries(values=(1, 2, 3, 5), phases=("A", "B", "B", "C"))
    a, b, c = describe_phases(series)
    assert a.n == 1 and a.mean == 1.0
    assert math.isnan(a.sd) and math.isnan(a.slope) and math.isnan(a.residual_sd)
    assert b.slope == pytest.approx(1.0) and b.intercept == pytest.approx(2.0)
    assert math.isnan(b.residual_sd)  # needs n >= 3
    assert c.label == "C"


@pytest.mark.unit
def test_repeated_labels_are_separate_runs_in_a_reversal() -> None:
    series = SingleCaseSeries(values=(1, 1, 5, 5, 1, 2, 6, 6), phases=tuple("AABBAABB"))
    runs = describe_phases(series)
    assert [(r.label, r.start, r.stop) for r in runs] == [
        ("A", 0, 2), ("B", 2, 4), ("A", 4, 6), ("B", 6, 8),
    ]
    assert runs[2].mean == pytest.approx(1.5)


@pytest.mark.unit
def test_by_label_pools_alternating_treatments() -> None:
    series = SingleCaseSeries(values=(1, 4, 2, 6, 3, 8), phases=tuple("ABABAB"))
    a, b = describe_phases(series, by="label")
    assert (a.label, a.n, a.mean) == ("A", 3, 2.0)
    assert (b.label, b.n, b.mean) == ("B", 3, 6.0)
    # Trend in session order of the pooled points (sessions 0, 2, 4 for A).
    assert a.slope == pytest.approx(0.5)
    assert b.slope == pytest.approx(1.0)


# --------------------------------------------------------------------------
# Adjacent-phase contrasts
# --------------------------------------------------------------------------


@pytest.mark.unit
def test_contrast_level_trend_and_immediacy() -> None:
    (c,) = contrast_phases(CASE)
    assert isinstance(c, PhaseContrast)
    assert (c.from_label, c.to_label) == ("A", "B")
    assert c.level_change == pytest.approx(23 - 12)
    assert c.trend_change == pytest.approx(8 / 7 - 9 / 10)
    # Mean of B's first three (20, 22, 21) minus mean of A's last three (11, 13, 14).
    assert c.immediacy == pytest.approx(21 - 38 / 3)
    assert c.immediacy_points == 3
    assert c.overlap == 0.0


@pytest.mark.unit
def test_contrast_overlap_nap_pnd_on_parker_2011() -> None:
    (c,) = contrast_phases(P2011)
    # B points inside A's range [2, 5]: 4, 5, 5.
    assert c.overlap == pytest.approx(0.6)
    # B points above A's maximum 5: 7, 6.
    assert c.pnd == pytest.approx(0.4)
    # 17 of 20 pairs improve, 2 ties: (17 + 0.5 * 2) / 20.
    assert c.nap == pytest.approx(0.9)
    # First three of B (4, 5, 5) minus last three of A (3, 5, 3).
    assert c.immediacy == pytest.approx(1.0)


@pytest.mark.unit
def test_contrast_uses_improvement_direction() -> None:
    series = SingleCaseSeries(
        values=(5, 6, 7, 2, 1, 1), phases=tuple("AAABBB"), improvement="decrease"
    )
    (c,) = contrast_phases(series)
    assert c.nap == 1.0 and c.pnd == 1.0
    assert c.level_change == pytest.approx(4 / 3 - 6.0)


@pytest.mark.unit
def test_immediacy_uses_fewer_points_when_a_phase_is_short() -> None:
    series = SingleCaseSeries(values=(1, 2, 10, 12, 14, 16), phases=tuple("AABBBB"))
    (c,) = contrast_phases(series)
    assert c.immediacy_points == 2
    assert c.immediacy == pytest.approx(11.0 - 1.5)


@pytest.mark.unit
def test_reversal_gives_one_contrast_per_adjacent_pair() -> None:
    labels = ("A1",) * 2 + ("B1",) * 2 + ("A2",) * 2 + ("B2",) * 2
    series = SingleCaseSeries(values=(1, 1, 5, 5, 1, 2, 6, 6), phases=labels)
    pairs = [(c.from_label, c.to_label) for c in contrast_phases(series)]
    assert pairs == [("A1", "B1"), ("B1", "A2"), ("A2", "B2")]


# --------------------------------------------------------------------------
# Combined result
# --------------------------------------------------------------------------


@pytest.mark.unit
def test_visual_analysis_bundles_descriptives_and_contrasts() -> None:
    result = visual_analysis(CASE)
    assert isinstance(result, VisualAnalysis)
    assert result.name == "Case 1"
    assert result.by == "run"
    assert len(result.phases) == 2 and len(result.contrasts) == 1


@pytest.mark.unit
def test_visual_analysis_by_label_has_no_contrasts() -> None:
    series = SingleCaseSeries(values=(1, 4, 2, 6), phases=tuple("ABAB"))
    result = visual_analysis(series, by="label")
    assert result.contrasts == ()


@pytest.mark.unit
def test_invalid_by_raises() -> None:
    with pytest.raises(ValueError, match="by must be"):
        describe_phases(CASE, by="phase")  # type: ignore[arg-type]


# --------------------------------------------------------------------------
# Figure
# --------------------------------------------------------------------------

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


@pytest.mark.integration
def test_plot_writes_png(tmp_path: Path) -> None:
    from session_analyzer.visualizer.single_case import render_single_case_plot

    out = tmp_path / "case.png"
    render_single_case_plot(CASE, out)
    assert out.read_bytes()[:8] == PNG_MAGIC


@pytest.mark.integration
def test_plot_figure_has_phase_lines_and_trend_lines() -> None:
    from session_analyzer.visualizer.single_case import build_single_case_figure

    fig = build_single_case_figure(CASE)
    (ax,) = fig.axes
    gids = [line.get_gid() for line in ax.get_lines()]
    assert gids.count("phase-change") == 1
    assert gids.count("level") == 2
    assert gids.count("trend") == 2
    assert gids.count("data") == 2  # one data path per phase, not joined across the line
    # Data paths stay solid whatever the theme's line-style cycle is.
    from session_analyzer.visualizer.single_case import build_single_case_figure as build

    bw = build(CASE, theme="jeab-bw")
    assert {ln.get_linestyle() for ln in bw.axes[0].get_lines() if ln.get_gid() == "data"} == {"-"}
    labels = {t.get_text() for t in ax.texts}
    assert {"A", "B"} <= labels


@pytest.mark.integration
def test_plot_multiple_baseline_stacks_one_panel_per_case(tmp_path: Path) -> None:
    from session_analyzer.visualizer.single_case import build_single_case_figure

    other = SingleCaseSeries(
        values=(3, 4, 3, 4, 3, 9, 9, 8), phases=("A",) * 5 + ("B",) * 3, name="Case 2"
    )
    fig = build_single_case_figure([CASE, other])
    assert len(fig.axes) == 2
    assert "Case 2" in {t.get_text() for t in fig.axes[1].texts}
    assert "Case 1" in {t.get_text() for t in fig.axes[0].texts}


@pytest.mark.integration
def test_plot_alternating_treatments_joins_points_by_label() -> None:
    from session_analyzer.visualizer.single_case import build_single_case_figure

    series = SingleCaseSeries(values=(1, 4, 2, 6, 3, 8), phases=tuple("ABABAB"))
    fig = build_single_case_figure(series, by="label")
    (ax,) = fig.axes
    gids = [line.get_gid() for line in ax.get_lines()]
    assert gids.count("phase-change") == 0
    assert gids.count("data") == 2
