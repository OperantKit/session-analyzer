"""Preference-pulse graph: log10(P/N) by response position or time.

One line for the pulse from
:func:`session_analyzer.analytics.preference_pulse.compute_preference_pulse`
and a dashed horizontal line at 0, where both alternatives receive the
same number of responses. A position or bin without a value (too few
responses) breaks the line. With the time index, each bin is drawn at its
midpoint.

Line ``gid`` values identify the elements (``"data"``, ``"indifference"``)
for callers that post-process the figure.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import IO

import matplotlib
from matplotlib.figure import Figure

from ..analytics.preference_pulse import PreferencePulse
from .single_case import _infer_format
from .themes import ThemeSpec, get_theme
from .themes.mpl_adapter import apply_theme_to_axes, theme_to_rcparams

__all__ = [
    "build_preference_pulse_figure",
    "render_preference_pulse_plot",
]

ThemeArg = str | ThemeSpec
OutputTarget = Path | IO[bytes]


def build_preference_pulse_figure(
    pulse: PreferencePulse, *, theme: ThemeArg = "readable"
) -> Figure:
    """Build the figure. Raises ``ValueError`` when no point has a value."""
    if all(p.log_ratio is None for p in pulse.points):
        raise ValueError(
            f"nothing to plot: no position or bin has at least {pulse.min_count} responses"
        )
    if pulse.index_kind == "time":
        if pulse.bin_sec is None:
            raise ValueError("a time-indexed pulse needs bin_sec")
        xs = [(p.index + 0.5) * pulse.bin_sec for p in pulse.points]
        xlabel = "Time since reinforcer (s)"
    else:
        xs = [float(p.index) for p in pulse.points]
        xlabel = "Response position after reinforcer"
    ys = [math.nan if p.log_ratio is None else p.log_ratio for p in pulse.points]

    spec = theme if isinstance(theme, ThemeSpec) else get_theme(theme)
    with matplotlib.rc_context(theme_to_rcparams(spec)):
        fig = Figure(figsize=(spec.figure_width_in, spec.figure_height_in))
        ax = fig.subplots()
        apply_theme_to_axes(ax, spec)
        ax.axhline(0.0, color=spec.foreground, linewidth=spec.line_width_pt * 0.6,
                   linestyle="--", gid="indifference")
        ax.plot(xs, ys, color=spec.foreground, linewidth=spec.line_width_pt,
                marker="o", markersize=3, gid="data")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("log10(P / N)")
        fig.tight_layout()
    return fig


def render_preference_pulse_plot(
    pulse: PreferencePulse,
    output: OutputTarget,
    *,
    theme: ThemeArg = "readable",
    fmt: str | None = None,
) -> None:
    """Write the preference-pulse graph to ``output`` (PNG, SVG or PDF)."""
    fig = build_preference_pulse_figure(pulse, theme=theme)
    try:
        fig.savefig(output, format=_infer_format(output, fmt))
    finally:
        fig.clear()
