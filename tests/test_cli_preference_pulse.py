"""Tests for the ``preference-pulse`` subcommand and its figure."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from session_analyzer.analytics import (
    PreferencePulse,
    PulsePoint,
    compute_preference_pulse,
    preference_pulse_from_records,
)
from session_analyzer.cli import main
from session_analyzer.visualizer import build_preference_pulse_figure
from session_analyzer.visualizer.themes import get_theme
from tests.conftest import write_okl_log

MAGNITUDE = 0.6
LENGTH = 5


def _planted_events(n: int = 6000, seed: int = 11) -> list[dict[str, Any]]:
    """The first ``LENGTH`` responses after a reinforcer go to the
    just-reinforced side with log10(P/N) = ``MAGNITUDE``; the rest are
    indifferent. One response every 0.5 s."""
    rng = np.random.default_rng(seed)
    p_same = 10**MAGNITUDE / (1 + 10**MAGNITUDE)
    other = {"left": "right", "right": "left"}
    events: list[dict[str, Any]] = []
    last, remaining = "left", 0
    for i in range(n):
        if remaining > 0:
            side = last if rng.random() < p_same else other[last]
            remaining -= 1
        else:
            side = "left" if rng.random() < 0.5 else "right"
        t = i * 0.5
        events.append({"timestamp": t, "type": "response", "operandum": side})
        if rng.random() < 0.05:
            events.append({"timestamp": t, "type": "reinforcer_start", "operandum": side})
            last, remaining = side, LENGTH
    return events


@pytest.fixture
def planted_log(tmp_path: Path) -> Path:
    log = tmp_path / "conc.okl"
    write_okl_log(log, _planted_events())
    return log


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> dict[str, Any]:
    assert main(["preference-pulse", *argv]) == 0
    out: dict[str, Any] = json.loads(capsys.readouterr().out)
    return out


@pytest.mark.integration
def test_prints_the_planted_pulse_by_response_position(
    planted_log: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(capsys, str(planted_log), "--max-index", "12")
    assert out["index_kind"] == "response"
    assert out["bin_sec"] is None
    assert out["min_count"] == 40
    assert out["n_events"] > 200
    points = out["points"]
    assert [p["index"] for p in points] == list(range(1, 13))
    assert set(points[0]) == {"index", "n_p", "n_n", "log_ratio"}
    inside = [p["log_ratio"] for p in points[:LENGTH]]
    outside = [p["log_ratio"] for p in points[LENGTH:]]
    assert np.mean(inside) == pytest.approx(MAGNITUDE, abs=0.1)
    assert abs(np.mean(outside)) < 0.1


@pytest.mark.integration
def test_time_index_options_reach_the_analysis(
    planted_log: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run(
        capsys, str(planted_log), "--index", "time", "--bin-sec", "1", "--max-index", "9",
        "--min-count", "5", "--side", "left",
    )
    events = _planted_events()
    expected = preference_pulse_from_records(
        events, index="time", bin_sec=1.0, max_index=9, min_count=5, reinforcer_side="left"
    )
    assert out["index_kind"] == "time"
    assert out["bin_sec"] == 1.0
    assert out["min_count"] == 5
    assert out["n_events"] == expected.n_events
    assert out["n_events"] == sum(
        e["type"] == "reinforcer_start" and e["operandum"] == "left" for e in events
    )
    assert [p["n_p"] for p in out["points"]] == [p.n_p for p in expected.points]
    assert [p["n_n"] for p in out["points"]] == [p.n_n for p in expected.points]


@pytest.mark.integration
def test_side_matches_an_integer_operandum(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    number = {"left": 0, "right": 1}
    events = [e | {"operandum": number[e["operandum"]]} for e in _planted_events(n=1000)]
    log = tmp_path / "int.okl"
    write_okl_log(log, events)
    out = _run(capsys, str(log), "--side", "0", "--max-index", "3")
    n_left = sum(e["type"] == "reinforcer_start" and e["operandum"] == 0 for e in events)
    assert out["n_events"] == n_left > 0


@pytest.mark.integration
def test_position_below_the_minimum_count_is_null(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "short.okl"
    write_okl_log(log, _planted_events(n=100))
    out = _run(capsys, str(log), "--max-index", "3")
    assert [p["log_ratio"] for p in out["points"]] == [None, None, None]


@pytest.mark.integration
def test_plot_writes_the_figure_and_still_prints_json(
    planted_log: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    png = tmp_path / "pulse.png"
    out = _run(capsys, str(planted_log), "--max-index", "12", "--plot", str(png))
    assert len(out["points"]) == 12
    assert png.read_bytes().startswith(b"\x89PNG")


def _assert_exits_2_with_one_line(
    capsys: pytest.CaptureFixture[str], argv: list[str], needle: str
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["preference-pulse", *argv])
    assert exc_info.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert needle in captured.err
    assert captured.err.startswith("error: ")
    assert captured.err.count("\n") == 1


@pytest.mark.integration
def test_missing_log_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _assert_exits_2_with_one_line(capsys, [str(tmp_path / "absent.okl")], "no such file")


@pytest.mark.integration
def test_log_without_operandum_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "single.okl"
    write_okl_log(log, [{"timestamp": 1.0, "type": "response"}])
    _assert_exits_2_with_one_line(capsys, [str(log)], "no operandum")


@pytest.mark.integration
def test_three_alternatives_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "three.okl"
    write_okl_log(
        log,
        [
            {"timestamp": float(i), "type": "response", "operandum": side}
            for i, side in enumerate(("a", "b", "c"))
        ],
    )
    _assert_exits_2_with_one_line(capsys, [str(log)], "at most two alternatives")


@pytest.mark.integration
def test_unknown_side_exits_2_and_names_the_sides(
    planted_log: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _assert_exits_2_with_one_line(capsys, [str(planted_log), "--side", "centre"], "left, right")


@pytest.mark.integration
def test_plot_without_any_value_exits_2_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "short.okl"
    write_okl_log(log, _planted_events(n=100))
    png = tmp_path / "pulse.png"
    _assert_exits_2_with_one_line(capsys, [str(log), "--plot", str(png)], "nothing to plot")
    assert not png.exists()


@pytest.mark.unit
@pytest.mark.parametrize(
    "option",
    [("--bin-sec", "0"), ("--bin-sec", "nan"), ("--max-index", "-1"), ("--min-count", "0")],
)
def test_unusable_numbers_are_rejected(
    option: tuple[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["preference-pulse", "x.okl", f"{option[0]}={option[1]}"])
    assert exc_info.value.code == 2
    assert option[0] in capsys.readouterr().err


# Figure


def _pulse(kind: str, bin_sec: float | None, values: list[float | None]) -> PreferencePulse:
    first = 1 if kind == "response" else 0
    return PreferencePulse(
        index_kind=kind,  # type: ignore[arg-type]
        bin_sec=bin_sec,
        min_count=1,
        n_events=10,
        points=tuple(
            PulsePoint(index=k, n_p=1, n_n=1, log_ratio=v) for k, v in enumerate(values, first)
        ),
    )


def _line(fig: Any, gid: str) -> Any:
    return next(line for line in fig.axes[0].lines if line.get_gid() == gid)


@pytest.mark.unit
def test_figure_puts_positions_on_x_and_breaks_at_missing_values() -> None:
    fig = build_preference_pulse_figure(_pulse("response", None, [0.5, None, 0.1]))
    data = _line(fig, "data")
    assert list(data.get_xdata()) == [1, 2, 3]
    ys = list(data.get_ydata())
    assert ys[0] == 0.5 and math.isnan(ys[1]) and ys[2] == 0.1
    assert list(_line(fig, "indifference").get_ydata()) == [0.0, 0.0]


@pytest.mark.unit
def test_figure_puts_time_bins_at_their_midpoints() -> None:
    fig = build_preference_pulse_figure(_pulse("time", 2.0, [0.5, 0.2, 0.1]))
    assert list(_line(fig, "data").get_xdata()) == [1.0, 3.0, 5.0]


@pytest.mark.unit
def test_figure_uses_the_theme_foreground() -> None:
    fig = build_preference_pulse_figure(_pulse("response", None, [0.5, 0.1]))
    assert _line(fig, "data").get_color() == get_theme("readable").foreground


@pytest.mark.unit
def test_figure_needs_a_value() -> None:
    with pytest.raises(ValueError, match="nothing to plot"):
        build_preference_pulse_figure(_pulse("response", None, [None, None]))


@pytest.mark.unit
def test_analysis_is_exported() -> None:
    assert compute_preference_pulse(["L"], [0.0], [], []).points == ()
