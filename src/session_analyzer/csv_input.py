"""Read the CSV files of the analyses that take their data from one file.

The command line and other callers share these readers. Every problem with the
content of a file raises :class:`ValueError` with a one-line message that names
the line; the message does not repeat the path. A file that cannot be opened
raises :class:`OSError`.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Iterator, Sequence
from os import PathLike


def _rows(
    path: str | PathLike[str], required: Sequence[str]
) -> Iterator[tuple[int, dict[str, str]]]:
    """Yield (line number, cells) for each data row, with cells stripped."""
    # utf-8-sig: spreadsheet exports often start with a byte-order mark.
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        try:
            header = next(reader, None)
            if header is None:
                raise ValueError("the file is empty")
            fields = [name.strip() for name in header]
            missing = [name for name in required if name not in fields]
            if missing:
                raise ValueError(
                    f"missing column {', '.join(map(repr, missing))} "
                    f"(found: {', '.join(map(repr, fields))})"
                )
            for row in reader:
                if not any(cell.strip() for cell in row):
                    continue
                cells = [cell.strip() for cell in row] + [""] * (len(fields) - len(row))
                yield reader.line_num, dict(zip(fields, cells, strict=False))
        except UnicodeDecodeError:
            raise ValueError("the file is not UTF-8 text") from None
        except csv.Error as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from None


def _number(cells: dict[str, str], column: str, line: int) -> float:
    raw = cells[column]
    if not raw:
        raise ValueError(f"line {line}: {column} is empty")
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"line {line}: {column} {raw!r} is not a number") from None
    if not math.isfinite(value):
        raise ValueError(f"line {line}: {column} {raw!r} is not finite")
    return value


def read_probability_csv(path: str | PathLike[str]) -> tuple[list[float], list[float]]:
    """Read indifference points of probability discounting.

    Parameters
    ----------
    path : path-like
        CSV with the columns ``probability`` (a proportion strictly between 0
        and 1) and ``value``. Other columns and blank lines are ignored.

    Returns
    -------
    tuple of list of float
        Probabilities and values, in the order of the file, for
        :func:`~session_analyzer.analytics.fit_hyperbolic_probability_discounting`.

    Raises
    ------
    ValueError
        If the file is empty, a column is missing, a cell is not a finite
        number, or a probability is outside the open interval (0, 1).
    """
    probabilities: list[float] = []
    values: list[float] = []
    for line, cells in _rows(path, ("probability", "value")):
        probability = _number(cells, "probability", line)
        if not 0.0 < probability < 1.0:
            raise ValueError(
                f"line {line}: probability {cells['probability']!r} is not strictly between "
                "0 and 1 (give proportions, not percentages)"
            )
        probabilities.append(probability)
        values.append(_number(cells, "value", line))
    return probabilities, values
