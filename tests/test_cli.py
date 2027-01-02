"""Tests for the session-analyzer CLI."""

from __future__ import annotations

import errno
import json
import os
import warnings
from pathlib import Path

import pytest

from session_analyzer.cli import main
from tests.conftest import write_okl_log as _write_log


@pytest.mark.unit
def test_help_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "operantkit-analyze" in captured.out
    assert "plot" in captured.out


@pytest.mark.integration
def test_plot_subcommand_writes_png(tmp_path: Path) -> None:
    log = tmp_path / "session.txt"
    _write_log(
        log,
        [
            {"timestamp": 0.0, "type": "session_start"},
            {"timestamp": 0.4, "type": "response"},
            {"timestamp": 0.9, "type": "response"},
            {"timestamp": 1.0, "type": "reinforcer_start"},
        ],
    )
    output = tmp_path / "cli_out.png"

    rc = main(["plot", str(log), "--output", str(output)])
    assert rc == 0
    assert output.exists()


@pytest.mark.unit
def test_plot_requires_log_path() -> None:
    with pytest.raises(SystemExit):
        main(["plot"])


@pytest.mark.integration
def test_diff_plot_subcommand_writes_png(tmp_path: Path) -> None:
    log = tmp_path / "s.txt"
    _write_log(
        log,
        [
            {"timestamp": 0.0, "type": "response"},
            {"timestamp": 0.5, "type": "response"},
            {"timestamp": 5.0, "type": "response"},
            {"timestamp": 5.1, "type": "reinforcer_start"},
        ],
    )
    out = tmp_path / "irt.png"
    rc = main(
        ["diff-plot", str(log), "--output", str(out), "--irt-threshold", "2.0"]
    )
    assert rc == 0
    assert out.exists()


@pytest.mark.integration
def test_latency_subcommand_prints_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "s.txt"
    _write_log(
        log,
        [
            {"timestamp": 0.0, "type": "reinforcer_start"},
            {"timestamp": 1.2, "type": "response"},
            {"timestamp": 10.0, "type": "reinforcer_start"},
            {"timestamp": 11.0, "type": "response"},
            {"timestamp": 11.5, "type": "response"},
        ],
    )
    rc = main(["latency", str(log)])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["n"] == 2
    assert out["mean"] == pytest.approx(1.1, abs=1e-6)


@pytest.mark.integration
def test_latency_reports_no_valid_when_empty(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "s.txt"
    _write_log(log, [{"timestamp": 0.0, "type": "response"}])
    rc = main(["latency", str(log)])
    assert rc == 0
    assert "no valid latencies" in capsys.readouterr().out


@pytest.mark.integration
def test_breakpoint_subcommand_detects_terminal_pause(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "s.txt"
    _write_log(
        log,
        [
            {"timestamp": 0.0, "type": "session_start"},
            {"timestamp": 10.0, "type": "reinforcer_start", "ratio": 1},
            {"timestamp": 30.0, "type": "reinforcer_start", "ratio": 2},
            {"timestamp": 60.0, "type": "reinforcer_start", "ratio": 4},
            {"timestamp": 700.0, "type": "session_end"},
        ],
    )
    rc = main(["breakpoint", str(log), "--pause-threshold", "300"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["breakpoint_ratio"] == 4
    assert out["method"] == "pause_threshold"


@pytest.mark.integration
def test_discounting_subcommand_fits_from_csv(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = tmp_path / "disc.csv"
    csv_path.write_text(
        "delay,value\n"
        "0,100\n1,95.24\n7,74.07\n30,40.0\n90,18.18\n180,10.0\n"
    )
    rc = main(["discounting", str(csv_path), "--amount", "100", "--model", "hyperbolic"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["k"] == pytest.approx(0.05, rel=0.05)


@pytest.mark.integration
def test_demand_subcommand_fits_from_csv(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import math

    # Generate from known parameters (q0=50, alpha=0.005, k=3).
    prices = [0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0]
    q0, alpha, k_val = 50.0, 0.005, 3.0
    rows = ["price,consumption"]
    for p in prices:
        q = q0 * 10 ** (k_val * (math.exp(-alpha * q0 * p) - 1.0))
        rows.append(f"{p},{q}")
    csv_path = tmp_path / "demand.csv"
    csv_path.write_text("\n".join(rows) + "\n")

    rc = main(["demand", str(csv_path), "--k", str(k_val)])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["q0"] == pytest.approx(q0, rel=1e-2)
    assert out["alpha"] == pytest.approx(alpha, rel=1e-2)
    assert out["p_max"] > 0.0
    assert out["o_max"] > 0.0


@pytest.mark.unit
def test_unknown_subcommand_rejected() -> None:
    with pytest.raises(SystemExit):
        main(["bogus"])


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv",
    [["plot"], ["diff-plot", "--irt-threshold", "5"], ["latency"], ["breakpoint"], ["clock-drift"]],
    ids=lambda argv: argv[0],
)
def test_missing_log_is_a_one_line_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    log = tmp_path / "absent.okl"
    with pytest.raises(SystemExit) as exc_info:
        main([*argv, str(log)])
    assert exc_info.value.code == 2
    captured = capsys.readouterr()
    assert captured.err == f"error: {log}: no such file\n"
    assert captured.out == ""


def _assert_one_line_error(
    capsys: pytest.CaptureFixture[str], argv: list[str], expected: str, *, code: int = 1
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(argv)
    captured = capsys.readouterr()
    assert exc_info.value.code == code
    assert captured.err == f"{expected}\n"
    assert captured.out == ""


@pytest.mark.integration
@pytest.mark.parametrize(
    "argv", [["plot"], ["diff-plot", "--irt-threshold", "5"]], ids=lambda argv: argv[0]
)
@pytest.mark.parametrize("content", ["empty file", "header only", "no responses"])
def test_plot_of_a_log_without_responses_says_no_figure_was_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv: list[str], content: str
) -> None:
    log = tmp_path / "s.txt"
    if content == "empty file":
        log.write_text("")
    elif content == "header only":
        _write_log(log, [])
    else:
        _write_log(
            log,
            [
                {"timestamp": 0.0, "type": "session_start"},
                {"timestamp": 1.0, "type": "reinforcer_start"},
            ],
        )
    missing = "responses" if content == "no responses" else "events"
    output = tmp_path / "e.png"
    _assert_one_line_error(
        capsys,
        [*argv, str(log), "--output", str(output)],
        f"error: {log}: no {missing} in the log; {output} was not written",
    )
    assert not output.exists()


@pytest.mark.integration
def test_plot_of_an_empty_log_is_an_error_even_when_the_output_exists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log, output = tmp_path / "s.txt", tmp_path / "e.png"
    log.write_text("")
    output.write_text("figure of an earlier session")
    _assert_one_line_error(
        capsys,
        ["plot", str(log), "-o", str(output)],
        f"error: {log}: no events in the log; {output} was not written",
    )
    assert output.read_text() == "figure of an earlier session"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("argv", "body", "message"),
    [
        (
            ["discounting", "--amount", "100"],
            "delay,value\n1,95\n",
            "discounting fits require at least 2 data points, got 1",
        ),
        (
            ["demand", "--k", "3.0"],
            "price,consumption\n1,10\n2,0\n4,0\n",
            "consumption must be strictly positive",
        ),
        (
            ["discounting", "--amount", "100"],
            "delay,value\n1,95\n7,abc\n30,50\n",
            "line 3: value 'abc' is not a number",
        ),
        (
            ["discounting", "--amount", "100"],
            "delay,value\n1,95\n7\n30,50\n",
            "line 3: value '' is not a number",
        ),
        (
            ["demand"],
            "price,consumption\n1,10\ninf,8\n4,3\n",
            "line 3: price 'inf' is not finite",
        ),
    ],
    ids=["one point", "zero consumption", "text", "missing cell", "infinite"],
)
def test_unusable_csv_values_are_a_one_line_error(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
    body: str,
    message: str,
) -> None:
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text(body)
    _assert_one_line_error(
        capsys, [argv[0], str(csv_path), *argv[1:]], f"error: {csv_path}: {message}"
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv",
    [["plot"], ["diff-plot", "--irt-threshold", "5"], ["latency"], ["breakpoint"], ["clock-drift"]],
    ids=lambda argv: argv[0],
)
def test_file_that_is_not_an_okl_log_is_a_one_line_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    other = tmp_path / "d.csv"
    other.write_text("delay,value\n1,95\n")
    _assert_one_line_error(
        capsys,
        [*argv, str(other)],
        f"error: {other}: expected '# OKL v1' as first line, got 'delay,value'",
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv",
    [["discounting", "--amount", "100"], ["demand"], ["single-case"]],
    ids=lambda argv: argv[0],
)
def test_missing_csv_is_a_one_line_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    csv_path = tmp_path / "absent.csv"
    _assert_one_line_error(
        capsys,
        [argv[0], str(csv_path), *argv[1:]],
        f"error: {csv_path}: no such file",
        code=2,
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv",
    [
        ["discounting", "d.csv", "--amount", "-1"],
        ["demand", "p.csv", "--k", "0"],
        ["diff-plot", "s.txt", "--irt-threshold", "nan"],
        ["breakpoint", "s.txt", "--pause-threshold", "0"],
    ],
    ids=lambda argv: argv[0],
)
def test_option_that_must_be_positive_is_a_usage_error(
    capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(argv)
    assert exc_info.value.code == 2
    assert f"argument {argv[2]}: {argv[3]!r} is not a number above 0" in capsys.readouterr().err


@pytest.mark.unit
def test_help_states_the_exit_statuses(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["--help"])
    out = " ".join(capsys.readouterr().out.split())
    assert "one line on standard error" in out
    assert "exit status is 1 when its content is the problem" in out
    assert "2 when a file cannot be opened or an option is wrong" in out


def _write_single_case_csv(path: Path, rows: list[tuple[str, str, float]]) -> None:
    lines = ["case,phase,value"] + [f"{c},{p},{v}" for c, p, v in rows]
    path.write_text("\n".join(lines) + "\n")


@pytest.mark.integration
def test_single_case_subcommand_reports_each_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # A made-up case, and the series listed on p. 286 of Parker, Vannest, Davis &
    # Sauber (2011), https://doi.org/10.1016/j.beth.2010.08.006
    made_up = [10, 12, 11, 13, 14, 20, 22, 21, 25, 24, 26]
    rows = [("Case 1", "A" if i < 5 else "B", v) for i, v in enumerate(made_up)]
    parker = [2, 3, 5, 3, 4, 5, 5, 7, 6]
    rows += [("Parker", "A" if i < 4 else "B", v) for i, v in enumerate(parker)]
    csv_path = tmp_path / "cases.csv"
    _write_single_case_csv(csv_path, rows)
    figure = tmp_path / "cases.png"

    rc = main(["single-case", str(csv_path), "--plot", str(figure)])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert [c["name"] for c in out["cases"]] == ["Case 1", "Parker"]
    case_out, parker_out = out["cases"]
    phase_a, phase_b = case_out["visual_analysis"]["phases"]
    assert phase_a["slope"] == pytest.approx(9 / 10)
    assert phase_b["intercept"] == pytest.approx(23 - 2.5 * 8 / 7)
    (contrast,) = parker_out["visual_analysis"]["contrasts"]
    assert contrast["overlap"] == pytest.approx(0.6)
    assert parker_out["nonoverlap"]["nap"] == pytest.approx(0.9)
    assert figure.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


@pytest.mark.integration
def test_single_case_subcommand_without_case_column_and_nan_as_null(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = tmp_path / "one.csv"
    csv_path.write_text("phase,value\nA,1\nB,2\nB,3\n")

    rc = main(["single-case", str(csv_path), "--improvement", "decrease"])
    assert rc == 0
    raw = capsys.readouterr().out
    assert "NaN" not in raw  # strict JSON
    (case,) = json.loads(raw)["cases"]
    assert case["name"] is None
    assert case["visual_analysis"]["improvement"] == "decrease"
    assert case["visual_analysis"]["phases"][0]["sd"] is None


@pytest.mark.integration
def test_single_case_subcommand_alternating_treatments(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = tmp_path / "atd.csv"
    csv_path.write_text("phase,value\nA,1\nB,4\nA,2\nB,6\nA,3\nB,8\n")

    rc = main(["single-case", str(csv_path), "--by", "label"])
    assert rc == 0
    (case,) = json.loads(capsys.readouterr().out)["cases"]
    assert case["visual_analysis"]["contrasts"] == []
    assert case["nonoverlap"]["nap"] == 1.0
    assert case["nonoverlap"]["tau_u"] is None


@pytest.mark.integration
def test_single_case_subcommand_selects_phases(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = tmp_path / "abab.csv"
    csv_path.write_text("phase,value\nA1,1\nA1,2\nB1,5\nB1,6\nA2,2\nA2,1\nB2,7\nB2,6\n")

    rc = main(["single-case", str(csv_path), "--a", "A1,A2", "--b", "B1,B2"])
    assert rc == 0
    (case,) = json.loads(capsys.readouterr().out)["cases"]
    assert case["nonoverlap"]["a_labels"] == ["A1", "A2"]
    assert case["nonoverlap"]["n_b"] == 4
    assert len(case["visual_analysis"]["contrasts"]) == 3


@pytest.mark.unit
def test_single_case_subcommand_rejects_missing_columns(tmp_path: Path) -> None:
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text("condition,score\nA,1\n")
    with pytest.raises(SystemExit, match="phase"):
        main(["single-case", str(csv_path)])


@pytest.mark.integration
def test_single_case_subcommand_keeps_other_cases_when_one_cannot_be_compared(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Multiple baseline: case Y has not entered intervention yet.
    csv_path = tmp_path / "mb.csv"
    csv_path.write_text("case,phase,value\nX,A,1\nX,A,2\nX,B,5\nY,A,1\nY,A,2\n")

    rc = main(["single-case", str(csv_path)])
    assert rc == 0
    x, y = json.loads(capsys.readouterr().out)["cases"]
    assert x["nonoverlap"]["nap"] == 1.0 and x["error"] is None
    assert y["nonoverlap"] is None
    assert "two phase labels" in y["error"]
    assert y["visual_analysis"]["phases"][0]["n"] == 2


@pytest.mark.unit
@pytest.mark.parametrize(
    "body", ["phase,value\nA,1\nB,\n", "phase,value\nA,1\nB,nan\n", "phase,value\nA,1\nB\n"]
)
def test_single_case_subcommand_reports_bad_rows(tmp_path: Path, body: str) -> None:
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text(body)
    with pytest.raises(SystemExit, match="line 3"):
        main(["single-case", str(csv_path)])


@pytest.mark.integration
def test_single_case_subcommand_reads_utf8_bom_and_strips_spaces(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = tmp_path / "excel.csv"
    csv_path.write_bytes("﻿phase, value\n A ,1\nB,2\n".encode())

    rc = main(["single-case", str(csv_path), "--a", "A"])
    assert rc == 0
    (case,) = json.loads(capsys.readouterr().out)["cases"]
    assert [p["label"] for p in case["visual_analysis"]["phases"]] == ["A", "B"]


def _write_drifting_log(path: Path, ppm: float, *, missing: int = 0) -> None:
    """200 responses, 3 s apart, whose apparatus clock runs ``ppm`` fast."""
    events: list[dict[str, object]] = [
        {
            "type": "response",
            "timestamp": 3.0 * i,
            "id": i,
            "device_time": 0.25 + 3.0 * i * (1.0 + ppm * 1e-6),
        }
        for i in range(200)
    ]
    events += [
        {"type": "response", "timestamp": 600.0 + i, "id": 200 + i, "device_time": None}
        for i in range(missing)
    ]
    _write_log(path, events)


def _clock_drift_rows(out: str) -> dict[str, str]:
    """The table part of the output: label -> value."""
    lines = [line for line in out.splitlines() if not line.startswith("WARNING")]
    return dict(line.rsplit(maxsplit=1) for line in lines)


@pytest.mark.integration
def test_clock_drift_subcommand_prints_a_table(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "s.okl"
    _write_drifting_log(log, 100.0, missing=3)

    assert main(["clock-drift", str(log)]) == 0

    out = capsys.readouterr().out
    rows = _clock_drift_rows(out)
    assert list(rows) == [
        "responses with device_time",
        "responses without device_time",
        "min difference (s)",
        "max difference (s)",
        "median difference (s)",
        "drift (ppm)",
        "intercept (s)",
    ]
    assert rows["responses with device_time"] == "200"
    assert rows["responses without device_time"] == "3"
    assert float(rows["min difference (s)"]) == pytest.approx(0.25, abs=1e-6)
    # 597 s of a clock that runs 100 ppm fast.
    assert float(rows["max difference (s)"]) == pytest.approx(0.25 + 0.0597, abs=1e-6)
    assert float(rows["drift (ppm)"]) == pytest.approx(100.0, abs=0.01)
    assert float(rows["intercept (s)"]) == pytest.approx(0.25, abs=1e-6)
    assert "WARNING" not in out


@pytest.mark.integration
@pytest.mark.parametrize("ppm", [200.0, -200.0])
def test_clock_drift_subcommand_warns_beyond_the_default_threshold(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], ppm: float
) -> None:
    log = tmp_path / "s.okl"
    _write_drifting_log(log, ppm)

    assert main(["clock-drift", str(log)]) == 0

    (warning,) = [
        line for line in capsys.readouterr().out.splitlines() if line.startswith("WARNING")
    ]
    assert f"{ppm:.2f} ppm" in warning
    assert "150 ppm" in warning


@pytest.mark.integration
@pytest.mark.parametrize(
    ("ppm", "threshold", "warns"),
    [(100.0, "50", True), (200.0, "250", False), (-100.0, "50", True)],
)
def test_clock_drift_threshold_can_be_set(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    ppm: float,
    threshold: str,
    warns: bool,
) -> None:
    log = tmp_path / "s.okl"
    _write_drifting_log(log, ppm)

    assert main(["clock-drift", str(log), "--threshold-ppm", threshold]) == 0

    out = capsys.readouterr().out
    assert ("WARNING" in out) is warns
    assert (f"{threshold} ppm" in out) is warns


@pytest.mark.integration
def test_clock_drift_at_the_threshold_does_not_warn(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "s.okl"
    # A drift of exactly 0 ppm is not beyond a threshold of 0.
    _write_log(
        log,
        [
            {"type": "response", "timestamp": float(i), "id": i, "device_time": float(i)}
            for i in range(5)
        ],
    )

    assert main(["clock-drift", str(log), "--threshold-ppm", "0"]) == 0
    assert "WARNING" not in capsys.readouterr().out


@pytest.mark.integration
def test_clock_drift_subcommand_without_device_time(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "s.okl"
    _write_log(log, [{"type": "response", "timestamp": float(i), "id": i} for i in range(5)])

    assert main(["clock-drift", str(log)]) == 0

    out = capsys.readouterr().out
    rows = _clock_drift_rows(out)
    assert rows["responses with device_time"] == "0"
    assert rows["responses without device_time"] == "5"
    assert rows["drift (ppm)"] == "-"
    assert "WARNING" not in out


@pytest.mark.integration
def test_clock_drift_subcommand_reports_each_run_of_a_restarted_clock(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "s.okl"
    # The clock restarts at 100 s; it runs 40 ppm slow before and 200 ppm fast after.
    device_times = [i * (1.0 - 40e-6) for i in range(100)]
    device_times += [i * (1.0 + 200e-6) for i in range(100)]
    _write_log(
        log,
        [
            {"type": "response", "timestamp": float(i), "id": i, "device_time": d}
            for i, d in enumerate(device_times)
        ],
    )

    assert main(["clock-drift", str(log)]) == 0

    lines = capsys.readouterr().out.splitlines()
    assert [line.split() for line in lines[:2]] == [
        ["responses", "with", "device_time", "200"],
        ["responses", "without", "device_time", "0"],
    ]
    assert lines[2] == "The apparatus clock went back 1 time; each run is fitted on its own."
    assert lines[3].split()[:2] == ["run", "responses"]
    first, second = (line.split() for line in lines[4:6])
    assert (first[0], first[1], first[5]) == ("1", "100", "-40.00")
    assert (second[0], second[1], second[5]) == ("2", "100", "200.00")
    # Only the run beyond the threshold is warned about.
    assert lines[6:] == [
        "WARNING: run 2: drift 200.00 ppm is beyond the threshold of 150 ppm"
    ]


@pytest.mark.unit
@pytest.mark.parametrize("value", ["nan", "inf", "-1", "fast"])
def test_clock_drift_rejects_an_unusable_threshold(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], value: str
) -> None:
    log = tmp_path / "s.okl"
    _write_drifting_log(log, 100.0)
    with pytest.raises(SystemExit) as exc_info:
        main(["clock-drift", str(log), f"--threshold-ppm={value}"])
    assert exc_info.value.code == 2
    assert "--threshold-ppm" in capsys.readouterr().err


@pytest.mark.unit
def test_input_path_that_is_a_directory_is_a_one_line_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for argv in (["latency", str(tmp_path)], ["demand", str(tmp_path)]):
        _assert_one_line_error(
            capsys, argv, f"error: {tmp_path}: {os.strerror(errno.EISDIR)}", code=2
        )


@pytest.mark.unit
def test_output_in_a_missing_directory_names_the_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log, output = tmp_path / "s.txt", tmp_path / "absent" / "e.png"
    _write_log(log, [{"timestamp": 0.5, "type": "response"}])
    _assert_one_line_error(
        capsys,
        ["plot", str(log), "-o", str(output)],
        f"error: {output}: {os.strerror(errno.ENOENT)}",
        code=2,
    )


@pytest.mark.integration
def test_plot_warns_once_about_an_undeclared_record_type(tmp_path: Path) -> None:
    log = tmp_path / "s.txt"
    _write_log(log, [{"timestamp": 0.5, "type": "response"}])
    with open(log, "a", encoding="utf-8") as f:
        f.write("1.0\tundeclared\n")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        main(["plot", str(log), "-o", str(tmp_path / "e.png")])
    assert len([w for w in caught if "undeclared" in str(w.message)]) == 1
