"""Which part of a log ``plot``, ``diff-plot``, ``latency`` and ``breakpoint`` use."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

import session_analyzer.visualizer.cumulative_diff as cd
import session_analyzer.visualizer.cumulative_record as cr
from session_analyzer.cli import main
from tests.conftest import write_okl_log

pytestmark = pytest.mark.integration

Event = dict[str, Any]


def _response(t: float) -> Event:
    return {"timestamp": t, "type": "response"}


def _reinforcer(t: float) -> Event:
    return {"timestamp": t, "type": "reinforcer_start", "potency": 1.0}


def _state(t: float, before: str, after: str) -> Event:
    return {"timestamp": t, "type": "state_change", "from": before, "to": after}


def _enter(t: float, label: str) -> Event:
    return {"timestamp": t, "type": "phase_enter", "label": label}


def _exit(t: float, label: str) -> Event:
    return {"timestamp": t, "type": "phase_exit", "label": label}


def _fr5(start: float) -> list[Event]:
    """FR 5, a response every 2 s, 1-s reinforcers, ending at the fifth: 51 s."""
    events = [_state(start, "IDLE", "RUNNING")]
    for i in range(1, 26):
        t = start + 2.0 * i
        events.append(_response(t))
        if i % 5 == 0:
            events += [
                _reinforcer(t),
                _state(t, "RUNNING", "REINFORCING"),
                {"timestamp": t + 1.0, "type": "reinforcer_end"},
                _state(t + 1.0, "REINFORCING", "RUNNING"),
            ]
    return [*events, _state(start + 51.0, "RUNNING", "FINISHED")]


def _habituation_training_post() -> list[Event]:
    """60 s of habituation (12 responses), FR 5 for 51 s, 59 s after it (2 responses)."""
    return [
        _enter(0.0, "habituation"),
        *(_response(2.5 + 5.0 * i) for i in range(12)),
        _exit(60.0, "habituation"),
        _enter(60.0, "training"),
        *_fr5(60.0),
        _exit(111.0, "training"),
        _enter(111.0, "post"),
        _response(130.0),
        _response(150.0),
        _exit(170.0, "post"),
    ]


def _two_sessions() -> list[Event]:
    """Two FR 5 sessions labelled alike, 100 s apart, with a response in between."""
    return [
        _enter(0.0, "training"),
        *_fr5(0.0),
        _exit(51.0, "training"),
        _response(90.0),
        _enter(151.0, "training"),
        *_fr5(151.0),
        _exit(202.0, "training"),
    ]


@pytest.fixture
def log(tmp_path: Path) -> Callable[[list[Event]], str]:
    def write(events: list[Event]) -> str:
        path = tmp_path / "session.okl"
        numbered = [
            {**e, "id": i} if e["type"].startswith(("response", "reinforcer")) else e
            for i, e in enumerate(events, start=1)
        ]
        write_okl_log(path, numbered)
        return str(path)

    return write


@pytest.fixture
def run_json(capsys: pytest.CaptureFixture[str]) -> Callable[..., dict[str, Any]]:
    def run(*argv: str) -> dict[str, Any]:
        assert main(list(argv)) == 0
        return json.loads(capsys.readouterr().out)

    return run


@pytest.fixture
def drawn(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Callable[..., dict[str, Any]]:
    """Run ``plot`` or ``diff-plot`` and return what was handed to the figure."""

    def run(*argv: str) -> dict[str, Any]:
        seen: dict[str, Any] = {}
        module, name = (
            (cr, "build_cumulative_record_figure")
            if argv[0] == "plot"
            else (cd, "build_irt_coded_figure")
        )
        build = getattr(module, name)

        def spy(responses: Any, reinforcers: Any, **kwargs: Any) -> Any:
            seen.update(responses=responses, reinforcers=reinforcers, **kwargs)
            return build(responses, reinforcers, **kwargs)

        monkeypatch.setattr(module, name, spy)
        assert main([*argv, "--output", str(tmp_path / "out.png")]) == 0
        monkeypatch.setattr(module, name, build)
        return seen

    return run


# --- default: the stretch under the schedule ---------------------------------


def test_plot_draws_the_schedule_section(log: Any, drawn: Any) -> None:
    seen = drawn("plot", log(_habituation_training_post()))
    assert seen["responses"] == [2.0 * i for i in range(1, 26)]
    assert seen["reinforcers"] == [10.0, 20.0, 30.0, 40.0, 50.0]
    assert seen["time_range"] == (0.0, 51.0)


def test_diff_plot_draws_the_schedule_section(log: Any, drawn: Any) -> None:
    seen = drawn("diff-plot", log(_habituation_training_post()), "--irt-threshold", "3")
    # The first response has no preceding IRT; the others follow by 2 s.
    assert seen["responses"] == [(2.0 * i, i, i == 1) for i in range(1, 26)]
    assert seen["reinforcers"] == [(10.0 * i, 5 * i) for i in range(1, 6)]


def test_latency_does_not_reach_past_the_session(log: Any, run_json: Any) -> None:
    out = run_json("latency", log(_habituation_training_post()))
    assert (out["n"], out["mean"], out["max"]) == (4, 2.0, 2.0)


def test_breakpoint_pause_ends_with_the_session(log: Any, run_json: Any) -> None:
    out = run_json("breakpoint", log(_habituation_training_post()))
    assert out["terminal_pause_sec"] == 1.0
    assert out["n_ratios_completed"] == 5


def test_session_not_finished_runs_to_the_last_record(
    log: Any, drawn: Any, run_json: Any
) -> None:
    events = [_response(3.0), _state(10.0, "IDLE", "RUNNING"), _reinforcer(12.0), _response(15.0)]
    path = log([*events, {"timestamp": 19.0, "type": "reinforcer_end"}])
    seen = drawn("plot", path)
    assert (seen["responses"], seen["time_range"]) == ([5.0], (0.0, 9.0))
    assert run_json("breakpoint", path)["terminal_pause_sec"] == 7.0


def test_phase_lines_inside_the_section_stay_available(log: Any, run_json: Any) -> None:
    path = log(
        [
            _enter(0.0, "habituation"),
            _response(1.0),
            _exit(5.0, "habituation"),
            _state(5.0, "IDLE", "RUNNING"),
            _enter(10.0, "B"),
            _response(13.0),
            _exit(20.0, "B"),
            _state(20.0, "RUNNING", "FINISHED"),
        ]
    )
    out = run_json("latency", path, "--reference-type", "phase_enter")
    assert (out["n"], out["mean"]) == (1, 3.0)


# --- several schedule sections -----------------------------------------------


def test_plot_puts_sections_end_to_end(log: Any, drawn: Any) -> None:
    seen = drawn("plot", log(_two_sessions()))
    first = [2.0 * i for i in range(1, 26)]
    assert seen["responses"] == first + [51.0 + t for t in first]
    assert seen["reinforcers"][5:] == [61.0, 71.0, 81.0, 91.0, 101.0]
    assert seen["time_range"] == (0.0, 102.0)


def test_diff_plot_takes_no_irt_across_sections(log: Any, drawn: Any) -> None:
    # End to end, 3 s separate the last response of one from the first of the next.
    seen = drawn("diff-plot", log(_two_sessions()), "--irt-threshold", "5")
    assert [p[1] for p in seen["responses"] if p[2]] == [1, 26]
    assert seen["reinforcers"][5] == (61.0, 30)


def test_latency_takes_none_across_sections(log: Any, run_json: Any) -> None:
    out = run_json("latency", log(_two_sessions()))
    assert (out["n"], out["max"]) == (8, 2.0)


def test_breakpoint_reports_each_section(log: Any, run_json: Any) -> None:
    out = run_json("breakpoint", log(_two_sessions()))
    assert list(out) == ["sections"]
    assert [
        (s["start_time"], s["end_time"], s["n_ratios_completed"], s["terminal_pause_sec"])
        for s in out["sections"]
    ] == [(0.0, 51.0, 5, 1.0), (151.0, 202.0, 5, 1.0)]


# --- --phase and --whole-log -------------------------------------------------


def test_phase_uses_that_phase_only(log: Any, drawn: Any) -> None:
    path = log(_habituation_training_post())
    seen = drawn("plot", path, "--phase", "habituation")
    assert seen["responses"] == [2.5 + 5.0 * i for i in range(12)]
    assert seen["time_range"] == (0.0, 60.0)
    seen = drawn("plot", path, "--phase", "post")
    assert (seen["responses"], seen["time_range"]) == ([19.0, 39.0], (0.0, 59.0))


def test_phase_applies_to_every_command(log: Any, drawn: Any, run_json: Any) -> None:
    path = log(_habituation_training_post())
    seen = drawn("diff-plot", path, "--irt-threshold", "3", "--phase", "post")
    assert [p[0] for p in seen["responses"]] == [19.0, 39.0]
    assert run_json("latency", path, "--phase", "training")["n"] == 4
    assert run_json("latency", path, "--phase", "post")["n"] == 0
    out = run_json("breakpoint", path, "--phase", "post")
    assert (out["method"], out["terminal_pause_sec"]) == ("no_completions", 59.0)


def test_phase_entered_twice_gives_two_sections(log: Any, run_json: Any) -> None:
    path = log(_two_sessions())
    assert run_json("latency", path, "--phase", "training")["n"] == 8
    assert len(run_json("breakpoint", path, "--phase", "training")["sections"]) == 2


@pytest.mark.parametrize(
    ("events", "message"),
    [
        (_habituation_training_post(), "no phase 'x' (found: habituation, training, post)"),
        ([_response(1.0)], "no phase 'x' (the log has no phases)"),
        (
            [_enter(0.0, "x"), _response(1.0), _enter(2.0, "x"), _response(3.0), _exit(4.0, "x")],
            "phase 'x' is entered again before it ends",
        ),
    ],
)
def test_phase_that_cannot_be_selected(
    log: Any, capsys: pytest.CaptureFixture[str], events: list[Event], message: str
) -> None:
    path = log(events)
    for argv in (["plot"], ["diff-plot", "--irt-threshold", "3"], ["latency"], ["breakpoint"]):
        with pytest.raises(SystemExit) as exc_info:
            main([*argv, path, "--phase", "x"])
        assert exc_info.value.code == 2
        captured = capsys.readouterr()
        assert (captured.out, captured.err) == ("", f"error: {path}: {message}\n")


def test_whole_log_counts_everything(log: Any, drawn: Any, run_json: Any) -> None:
    path = log(_habituation_training_post())
    seen = drawn("plot", path, "--whole-log")
    assert (len(seen["responses"]), seen["time_range"]) == (39, (0.0, 170.0))
    seen = drawn("diff-plot", path, "--irt-threshold", "3", "--whole-log")
    assert len(seen["responses"]) == 39
    out = run_json("latency", path, "--whole-log")
    assert (out["n"], out["mean"]) == (5, pytest.approx(5.6))
    assert run_json("breakpoint", path, "--whole-log")["terminal_pause_sec"] == 60.0


def test_phase_and_whole_log_exclude_each_other(log: Any, tmp_path: Path) -> None:
    path = log(_habituation_training_post())
    with pytest.raises(SystemExit) as exc_info:
        main(["latency", path, "--phase", "post", "--whole-log"])
    assert exc_info.value.code == 2
    with pytest.raises(ValueError, match="phase and whole_log"):
        cr.plot_cumulative_record(Path(path), tmp_path / "o.png", phase="post", whole_log=True)


# --- what the log does not say, and what is left out -------------------------


def test_log_without_state_changes_is_used_whole(
    log: Any, drawn: Any, run_json: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    events = [e for e in _habituation_training_post() if e["type"] != "state_change"]
    path = log(events)
    seen = drawn("plot", path)
    assert (len(seen["responses"]), seen["time_range"]) == (39, (0.0, 170.0))
    assert len(drawn("diff-plot", path, "--irt-threshold", "3")["responses"]) == 39
    assert capsys.readouterr().err == ""
    assert run_json("latency", path)["n"] == 5
    assert run_json("breakpoint", path)["terminal_pause_sec"] == 60.0


def test_responses_left_out_are_reported(log: Any, capsys: pytest.CaptureFixture[str]) -> None:
    path = log(_habituation_training_post())
    note = (
        f"note: {path}: 14 of 39 responses were made while no schedule was in effect "
        "and are not used (--phase LABEL or --whole-log includes them)\n"
    )
    assert main(["latency", path]) == 0
    assert capsys.readouterr().err == note
    for option in (["--whole-log"], ["--phase", "post"]):
        assert main(["latency", path, *option]) == 0
        assert capsys.readouterr().err == ""


def test_schedule_that_never_started(
    log: Any, tmp_path: Path, run_json: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    path = log([_response(1.0), _state(2.0, "IDLE", "FINISHED")])
    assert run_json("latency", path)["n"] == 0
    assert run_json("breakpoint", path) == {"message": "no schedule was in effect"}
    capsys.readouterr()
    with pytest.raises(SystemExit) as exit_info:
        main(["plot", path, "--output", str(tmp_path / "none.png")])
    assert exit_info.value.code == 1
    err = capsys.readouterr().err
    assert "1 of 1 responses" in err
    assert "no responses while a schedule was in effect" in err


def test_plot_of_a_phase_without_responses_is_an_error(
    log: Any, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = log([_response(1.0), _enter(2.0, "rest"), _exit(3.0, "rest")])
    with pytest.raises(SystemExit) as exit_info:
        main(["plot", path, "--phase", "rest", "--output", str(tmp_path / "none.png")])
    assert exit_info.value.code == 1
    assert "no responses in phase 'rest'" in capsys.readouterr().err
    assert not (tmp_path / "none.png").exists()


def test_breakpoint_of_an_empty_log(tmp_path: Path, run_json: Any) -> None:
    (tmp_path / "empty.okl").write_text("")
    assert run_json("breakpoint", str(tmp_path / "empty.okl")) == {"message": "empty log"}
