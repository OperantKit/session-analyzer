"""Values copied from other programs are listed in ``REFERENCE_SOURCES.md``.

The file has two tables: the programs (version and license) and the values
(test, source, program, ...). A test file that names a program of the first
table needs a row for that program in the second one; a file that says
"R package" or "reference implementation" needs a row with some program. Rows
must point to tests that exist.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

import pytest

TESTS = Path(__file__).resolve().parent
LEDGER = TESTS / "REFERENCE_SOURCES.md"

# These two files are about the marks and the ledger; they hold no values.
GUARDS = {"test_reference_sources.py", "test_reference_value_coverage.py"}
PHRASE = re.compile(r"\bR packages?\b|\breference implementations?\b", re.IGNORECASE)
NO_PROGRAM = "—"


class Row(NamedTuple):
    """One line of the values table."""

    tests: tuple[str, ...]  # "file.py::test_name"
    program: str

    @property
    def files(self) -> set[str]:
        return {t.partition("::")[0] for t in self.tests}


def _table(text: str, heading: str) -> list[list[str]]:
    section = re.search(rf"^## {heading}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert section, f"no '## {heading}' section in {LEDGER.name}"
    lines = [line for line in section.group(1).splitlines() if line.startswith("|")]
    cells = [[c.strip() for c in line.strip("|").split("|")] for line in lines]
    assert len(cells) > 2, f"empty table under '## {heading}'"
    widths = {len(row) for row in cells}
    assert len(widths) == 1, f"rows of different width under '## {heading}'"
    return cells[2:]  # header and separator


def _programs(text: str) -> dict[str, tuple[str, str]]:
    """Program name -> (version, license)."""
    return {row[0]: (row[1], row[2]) for row in _table(text, "Programs")}


def _rows(text: str) -> list[Row]:
    return [
        Row(tuple(re.findall(r"`([^`]+)`", row[0])), row[2]) for row in _table(text, "Values")
    ]


def _test_sources() -> dict[str, str]:
    return {
        p.name: p.read_text(encoding="utf-8")
        for p in sorted(TESTS.glob("test_*.py"))
        if p.name not in GUARDS
    }


def _unlisted(sources: Mapping[str, str], programs: set[str], rows: list[Row]) -> list[str]:
    """Mentions of a program in a test file that the values table does not cover."""
    listed = {(file, row.program) for row in rows for file in row.files}
    problems = []
    for file, source in sources.items():
        for name in sorted(programs):
            if name.lower() in source.lower() and (file, name) not in listed:
                problems.append(f"{file} names {name} but has no row for it")
        with_program = any(f == file and p != NO_PROGRAM for f, p in listed)
        # A phrase may wrap over two comment lines.
        if PHRASE.search(re.sub(r"\s*\n\s*#?\s*", " ", source)) and not with_program:
            problems.append(f"{file} mentions another program but has no row with a program")
    return problems


@pytest.mark.unit
def test_programs_named_in_the_tests_are_listed() -> None:
    text = LEDGER.read_text(encoding="utf-8")
    problems = _unlisted(_test_sources(), set(_programs(text)), _rows(text))
    assert not problems, "add a row to tests/REFERENCE_SOURCES.md: " + "; ".join(problems)


@pytest.mark.unit
def test_rows_point_to_existing_tests() -> None:
    defined = {
        f"{file}::{node.name}"
        for file, source in _test_sources().items()
        for node in ast.walk(ast.parse(source))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    rows = _rows(LEDGER.read_text(encoding="utf-8"))
    assert all(row.tests for row in rows), "a row names no test"
    missing = sorted({t for row in rows for t in row.tests} - defined)
    assert not missing, f"rows for tests that do not exist: {missing}"


@pytest.mark.unit
def test_programs_have_a_version_and_a_license_and_are_used() -> None:
    text = LEDGER.read_text(encoding="utf-8")
    programs = _programs(text)
    assert all(version and license_ for version, license_ in programs.values())
    used = {row.program for row in _rows(text)} - {NO_PROGRAM}
    assert used == set(programs)


@pytest.mark.unit
def test_removing_the_rows_of_any_program_is_detected() -> None:
    text = LEDGER.read_text(encoding="utf-8")
    sources, programs, rows = _test_sources(), set(_programs(text)), _rows(text)
    pairs = {(file, r.program) for r in rows if r.program != NO_PROGRAM for file in r.files}
    for file, program in sorted(pairs):
        kept = [r for r in rows if not (r.program == program and file in r.files)]
        assert _unlisted(sources, programs, kept), f"not detected: {program} in {file}"


@pytest.mark.unit
@pytest.mark.parametrize("source", ["# from Foo 1.2\n", "def test_matches_foo_output(): ...\n"])
def test_program_names_are_detected_in_any_case_and_in_function_names(source: str) -> None:
    assert _unlisted({"test_new.py": source}, {"foo"}, [])


@pytest.mark.unit
def test_phrases_are_detected_across_a_line_break() -> None:
    sources = {"test_new.py": "# Expected values: the R\n# package foo\n"}
    assert _unlisted(sources, set(), [])
    assert not _unlisted(sources, {"foo"}, [Row(("test_new.py::test_x",), "foo")])
