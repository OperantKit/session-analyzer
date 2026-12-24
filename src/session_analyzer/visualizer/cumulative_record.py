"""Cumulative-record plotting in the canonical Ferster & Skinner style.

Canonical defaults reflect the Gerbrands C-3/C-4 cumulative recorder as
documented by Lattal (2004):

- Reinforcement mark: a short diagonal *pip* (~30 deg below horizontal)
  drawn as a pen deflection off the response-stepping trace.
- Response pen reset: every 550 responses the pen returns to baseline.
- Event pen: a separate on/off trace below the cumulative record records
  stimulus-event (e.g., SD) state in binary step form.

Reference
---------
Lattal, K. A. (2004). Steps and pips in the history of the cumulative
recorder. Journal of the Experimental Analysis of Behavior, 82(3), 329-355.
https://doi.org/10.1901/jeab.2004.82-329
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import IO, Union

import matplotlib
from matplotlib.axes import Axes
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: F401
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from session_recorder import (
    EVENT_TYPE_REINFORCER_START,
    EVENT_TYPE_RESPONSE,
)

from .._log_sections import place_end_to_end, select_sections
from ._cumulative_core import (
    CANONICAL_PIP_ANGLE_DEG,
    CANONICAL_PIP_LENGTH_PT,
    CANONICAL_RESET_RESPONSES,
    EventMarkerSpec,
    EventTime,
    draw_event_pen,
    draw_pip,
    find_response_y,
    has_event_pen,
    pip_legend_handle,
    reinforcement_mark_color,
    response_axis_top,
    wrap_cumulative,
)
from .themes import ThemeSpec, get_theme
from .themes.mpl_adapter import apply_theme_to_axes, theme_to_rcparams

__all__ = [
    "CANONICAL_PIP_ANGLE_DEG",
    "CANONICAL_PIP_LENGTH_PT",
    "CANONICAL_RESET_RESPONSES",
    "EventMarkerSpec",
    "EventTime",
    "build_cumulative_record_figure",
    "render_cumulative_record",
    "plot_cumulative_record",
]

logger = logging.getLogger(__name__)

ThemeArg = Union[str, ThemeSpec]
OutputTarget = Union[Path, IO[bytes]]

_ALLOWED_FORMATS = frozenset({"png", "svg", "pdf"})


def _resolve_theme(theme: ThemeArg) -> ThemeSpec:
    if isinstance(theme, ThemeSpec):
        return theme
    return get_theme(theme)


def _infer_format(output: OutputTarget, fmt: str | None) -> str:
    if fmt is not None:
        fmt_norm = fmt.lower().lstrip(".")
        if fmt_norm not in _ALLOWED_FORMATS:
            raise ValueError(
                f"Unsupported format {fmt!r}; expected one of {sorted(_ALLOWED_FORMATS)}."
            )
        return fmt_norm
    if isinstance(output, Path):
        ext = output.suffix.lower().lstrip(".")
        if ext in _ALLOWED_FORMATS:
            return ext
    return "png"


def build_cumulative_record_figure(
    response_times: Sequence[float],
    reinforcement_times: Sequence[float],
    *,
    theme: ThemeArg = "readable",
    pip_angle_deg: float = CANONICAL_PIP_ANGLE_DEG,
    pip_length_pt: float = CANONICAL_PIP_LENGTH_PT,
    reset_responses: int | None = CANONICAL_RESET_RESPONSES,
    show_event_pen: bool = True,
    event_markers: Mapping[str, Sequence[EventTime]] | None = None,
    event_marker_styles: Mapping[str, EventMarkerSpec] | None = None,
    time_range: tuple[float, float] | None = None,
) -> tuple[Figure, Axes, Axes | None]:
    """Build a canonical F&S cumulative-record figure.

    Returns the figure and its axes (main cumulative axis, optional
    event-pen axis). Callers are responsible for saving/closing the figure;
    this is the seam tests hook into so they can inspect artists directly.

    ``time_range`` sets the time-axis limits ``(start, end)`` in seconds;
    when omitted the axis spans the first to the last response.

    ``reset_responses`` is the pen-reset interval. A record with fewer
    responses than that gets a response axis that fits the record, so short
    records drawn one by one do not share a vertical scale; once the record
    reaches the interval the axis ends at ``reset_responses``. With ``None``
    the axis ends at the last response.

    The event-pen axis is split off only when ``show_event_pen`` is true
    and ``event_markers`` has at least one channel; otherwise the figure has
    the cumulative axis alone and the third item is ``None``. Reinforcement
    pips use a palette color distinct from the response trace, and the
    legend shows them as a diagonal stroke.
    """
    spec = _resolve_theme(theme)
    pip_color = reinforcement_mark_color(spec.foreground, spec.palette)

    with matplotlib.rc_context(theme_to_rcparams(spec)):
        fig = Figure(figsize=(spec.figure_width_in, spec.figure_height_in))

        event_ax: Axes | None
        if has_event_pen(show_event_pen, event_markers):
            axes = fig.subplots(
                2,
                1,
                sharex=True,
                gridspec_kw={"height_ratios": [4, 1]},
            )
            main_ax, event_ax = axes[0], axes[1]
        else:
            main_ax = fig.subplots()
            event_ax = None

        apply_theme_to_axes(main_ax, spec)
        if event_ax is not None:
            apply_theme_to_axes(event_ax, spec)

        xs_wrap, ys_wrap, response_marks = wrap_cumulative(
            list(response_times), reset_responses
        )

        if xs_wrap:
            main_line = Line2D(
                xs_wrap,
                ys_wrap,
                color=spec.foreground,
                linewidth=spec.line_width_pt,
                drawstyle="steps-post",
                label="_cumulative",
            )
            main_ax.add_line(main_line)
        if time_range is not None:
            x_lo, x_hi = float(time_range[0]), float(time_range[1])
        elif xs_wrap:
            x_lo, x_hi = min(xs_wrap), max(xs_wrap)
        else:
            x_lo, x_hi = 0.0, 1.0
        if xs_wrap:
            main_ax.set_xlim(x_lo, max(x_hi, x_lo + 1e-6))
            main_ax.set_ylim(0, response_axis_top(max(ys_wrap), reset_responses))

        main_ax.set_xlabel("Time (seconds)")
        main_ax.set_ylabel("Cumulative Responses")
        main_ax.set_title("Cumulative Record")

        if event_ax is not None and event_markers:
            draw_event_pen(
                event_ax,
                event_markers,
                event_marker_styles,
                default_color=spec.foreground,
                linewidth=spec.line_width_pt,
                x_lo=x_lo,
                x_hi=max(x_hi, x_lo + 1e-6),
            )
            event_ax.set_xlabel("Time (seconds)")
            main_ax.set_xlabel("")

        # Legend proxies: only emit when the corresponding data is present.
        if xs_wrap:
            main_ax.add_line(
                Line2D(
                    [],
                    [],
                    color=spec.foreground,
                    linewidth=spec.line_width_pt,
                    label="Responses",
                )
            )
        if reinforcement_times:
            main_ax.add_line(
                pip_legend_handle(
                    color=pip_color,
                    angle_deg=pip_angle_deg,
                    length_pt=pip_length_pt,
                    linewidth=spec.line_width_pt,
                )
            )
        main_ax.legend(loc="best")

        fig.tight_layout()

        # Draw pips AFTER tight_layout so the data-space offset is computed
        # against the final axes transform; otherwise later layout shifts
        # subtly skew the display-space angle.
        for rt in reinforcement_times:
            y_at_r = find_response_y(response_marks, float(rt))
            draw_pip(
                main_ax,
                fig,
                float(rt),
                float(y_at_r),
                angle_deg=pip_angle_deg,
                length_pt=pip_length_pt,
                color=pip_color,
                linewidth=spec.line_width_pt,
            )
    return fig, main_ax, event_ax


def render_cumulative_record(
    response_times: Sequence[float],
    reinforcement_times: Sequence[float],
    output: OutputTarget,
    *,
    theme: ThemeArg = "readable",
    fmt: str | None = None,
    pip_angle_deg: float = CANONICAL_PIP_ANGLE_DEG,
    pip_length_pt: float = CANONICAL_PIP_LENGTH_PT,
    reset_responses: int | None = CANONICAL_RESET_RESPONSES,
    show_event_pen: bool = True,
    event_markers: Mapping[str, Sequence[EventTime]] | None = None,
    event_marker_styles: Mapping[str, EventMarkerSpec] | None = None,
    time_range: tuple[float, float] | None = None,
) -> bool:
    """Render a canonical Ferster & Skinner cumulative record to ``output``.

    Returns ``True`` on success, ``False`` if ``response_times`` is empty
    (no figure is written).
    """
    output_format = _infer_format(output, fmt)

    if not response_times:
        logger.info("No responses to plot; skipping render.")
        return False

    fig, _, _ = build_cumulative_record_figure(
        response_times,
        reinforcement_times,
        theme=theme,
        pip_angle_deg=pip_angle_deg,
        pip_length_pt=pip_length_pt,
        reset_responses=reset_responses,
        show_event_pen=show_event_pen,
        event_markers=event_markers,
        event_marker_styles=event_marker_styles,
        time_range=time_range,
    )
    try:
        fig.savefig(output, format=output_format)
    finally:
        fig.clear()
    return True


def plot_cumulative_record(
    log_path: Path,
    output_path: Path,
    *,
    theme: ThemeArg = "readable",
    pip_angle_deg: float = CANONICAL_PIP_ANGLE_DEG,
    pip_length_pt: float = CANONICAL_PIP_LENGTH_PT,
    reset_responses: int | None = CANONICAL_RESET_RESPONSES,
    show_event_pen: bool = True,
    event_markers: Mapping[str, Sequence[EventTime]] | None = None,
    event_marker_styles: Mapping[str, EventMarkerSpec] | None = None,
    phase: str | None = None,
    whole_log: bool = False,
) -> None:
    """Plot a cumulative response record from an OKL v1 session log.

    Reads ``log_path`` through ``session-recorder`` (the format
    authority). Type discrimination uses
    :data:`session_recorder.EVENT_TYPE_RESPONSE` /
    :data:`session_recorder.EVENT_TYPE_REINFORCER_START` rather than
    string literals; unknown / future record types are ignored so that
    additive format evolution does not break this view.

    Only the stretch in which a schedule was in effect is drawn (from the
    ``state_change`` to ``RUNNING`` to the one to ``FINISHED`` or ``IDLE``),
    so responses of a habituation or post-session period are not in the
    record. ``phase`` draws the phase of that label instead, and
    ``whole_log`` everything from the first record to the last. A log
    without ``state_change`` lines does not say when a schedule was in
    effect and is drawn whole.

    The time axis spans all of that stretch and starts at 0 s at its
    beginning; the times in ``event_markers`` count from there. If there are
    several stretches they are drawn end to end, because a flat line for the
    time between them would read as a pause in responding.

    Raises
    ------
    ValueError
        If the log has no phase labelled ``phase``, if that phase is entered
        again before it ends, or if both ``phase`` and ``whole_log`` are
        given.
    """
    sections = select_sections(log_path, phase=phase, whole_log=whole_log)
    if not sections:
        logger.info("Nothing to plot in log: %s", log_path)
        return

    response_times: list[float] = []
    reinforcement_times: list[float] = []
    session_end = 0.0
    for section, offset in place_end_to_end(sections):
        session_end = section.end - offset
        for record in section.records:
            rel_time = float(record.timestamp) - offset
            if record.type == EVENT_TYPE_RESPONSE:
                response_times.append(rel_time)
            elif record.type == EVENT_TYPE_REINFORCER_START:
                reinforcement_times.append(rel_time)

    if not response_times:
        logger.info("No responses recorded in log: %s", log_path)
        return

    rendered = render_cumulative_record(
        response_times,
        reinforcement_times,
        output_path,
        theme=theme,
        pip_angle_deg=pip_angle_deg,
        pip_length_pt=pip_length_pt,
        reset_responses=reset_responses,
        show_event_pen=show_event_pen,
        event_markers=event_markers,
        event_marker_styles=event_marker_styles,
        time_range=(0.0, session_end),
    )
    if rendered:
        logger.info("Graph saved to %s", output_path)
