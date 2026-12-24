"""CLI entry points that read one CSV: probability discounting."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from session_analyzer.cli import main

# v = 100 / (1 + 2 * theta) at theta = 1/9, 1, 3 and 9 (h = 2 by construction).
PROBABILITY_CSV = "probability,value\n0.9,81.818182\n0.5,33.333333\n0.25,14.285714\n0.1,5.263158\n"


def _write(path: Path, text: str, *, encoding: str = "utf-8") -> str:
    path.write_text(text, encoding=encoding)
    return str(path)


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
@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_probability_discounting_recovers_h(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], encoding: str
) -> None:
    path = _write(tmp_path / "p.csv", PROBABILITY_CSV, encoding=encoding)
    assert main(["probability-discounting", path, "--amount", "100"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert set(out) == {"h", "r_squared", "n"}
    assert out["h"] == pytest.approx(2.0, abs=1e-5)
    assert out["r_squared"] == pytest.approx(1.0)
    assert out["n"] == 4


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "the file is empty"),
        (
            "p,value\n0.5,50\n",
            "missing column 'probability' (found: 'p', 'value')",
        ),
        ("probability,value\n", "at least 2 data points are required, got 0"),
        ("probability,value\n0.9,90\n0.5,abc\n", "line 3: value 'abc' is not a number"),
        ("probability,value\n0.9,90\n0.5\n", "line 3: value is empty"),
        ("probability,value\n0.9,nan\n0.5,50\n", "line 2: value 'nan' is not finite"),
        (
            "probability,value\n90,90\n50,50\n",
            "line 2: probability '90' is not strictly between 0 and 1 "
            "(give proportions, not percentages)",
        ),
        (
            "probability,value\n0.9,90\n1,100\n",
            "line 3: probability '1' is not strictly between 0 and 1 "
            "(give proportions, not percentages)",
        ),
        (
            "probability,value\n0.5,50\n0.5,40\n",
            "probabilities must contain at least 2 distinct values",
        ),
    ],
    ids=[
        "empty",
        "column",
        "header-only",
        "text",
        "short-row",
        "nan",
        "percent",
        "certain",
        "one-probability",
    ],
)
def test_probability_discounting_reports_bad_content_on_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str, message: str
) -> None:
    path = _write(tmp_path / "p.csv", text)
    _assert_one_line_error(
        capsys,
        ["probability-discounting", path, "--amount", "100"],
        f"error: {path}: {message}",
    )


@pytest.mark.unit
def test_probability_discounting_missing_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "nope.csv")
    _assert_one_line_error(
        capsys,
        ["probability-discounting", path, "--amount", "100"],
        f"error: {path}: no such file",
        code=2,
    )


@pytest.mark.unit
@pytest.mark.parametrize("amount", ["0", "-1", "nan", "inf", "x"])
def test_probability_discounting_rejects_bad_amount(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], amount: str
) -> None:
    path = _write(tmp_path / "p.csv", PROBABILITY_CSV)
    with pytest.raises(SystemExit) as exc_info:
        main(["probability-discounting", path, "--amount", amount])
    assert exc_info.value.code == 2
    assert "is not a finite number above 0" in capsys.readouterr().err


@pytest.mark.unit
def test_file_that_is_not_text_is_a_one_line_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "p.csv"
    path.write_bytes(b"probability,value\n\xff\xfe,1\n")
    _assert_one_line_error(
        capsys,
        ["probability-discounting", str(path), "--amount", "100"],
        f"error: {path}: the file is not UTF-8 text",
    )
