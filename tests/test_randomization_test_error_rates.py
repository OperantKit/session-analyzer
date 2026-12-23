"""How often data without an effect look like an effect in an AB design.

Every series is generated here: 25 sessions, no intervention effect, noise from
a stationary first-order autoregressive process with unit variance, and a
linear trend. Two things are measured on the same series:

- how often ``phase_randomization_test`` gives a proportion of .05 or less,
  with the start of B drawn at random and with the start at a fixed session;
- how ``nap`` and ``tau_u`` are distributed. No cut-off for a "large" value is
  applied, because this package cites none.

At least three sessions per phase leave 20 possible starts. Without ties
exactly one of them has the largest statistic, so a start drawn at random gives
p <= .05 with probability 1/20 for any series, autocorrelated or not. That is
the nominal level itself, and the measured rate must agree with it within the
sampling error of the simulation.

The documentation prints these numbers. To print the tables again::

    python tests/test_randomization_test_error_rates.py
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
import numpy.typing as npt
import pytest

from session_analyzer.analytics import SingleCaseSeries, nap, phase_randomization_test, tau_u

SESSIONS = 25
SHORTEST = 3
STARTS = tuple(range(SHORTEST + 1, SESSIONS - SHORTEST + 2))  # sessions, from 1
FIXED = {"first": STARTS[0], "middle": 13, "last": STARTS[-1]}
LEVEL = 0.05
SERIES = 4_000
AUTOCORRELATIONS = (0.0, 0.3, 0.6, 0.9)
TRENDS = (0.0, 0.1)  # standard deviations per session
CELLS = [(phi, trend) for phi in AUTOCORRELATIONS for trend in TRENDS]

DOCS = Path(__file__).resolve().parents[1] / "docs"


def _series(phi: float, trend: float, count: int, rng: np.random.Generator) -> npt.NDArray:
    """``count`` series without an effect, one per row; the noise has variance 1."""
    shocks = rng.standard_normal((count, SESSIONS))
    noise = np.empty_like(shocks)
    noise[:, 0] = shocks[:, 0]
    for t in range(1, SESSIONS):
        noise[:, t] = phi * noise[:, t - 1] + math.sqrt(1 - phi**2) * shocks[:, t]
    return noise + trend * np.arange(SESSIONS)


def _proportion(values: npt.NDArray, start: int, *, randomized: bool) -> float:
    before = start - 1
    result = phase_randomization_test(
        SingleCaseSeries(
            values=tuple(values), phases=("A",) * before + ("B",) * (SESSIONS - before)
        ),
        randomized=randomized,
        min_phase_length=SHORTEST,
    )
    assert result.n_assignments == len(STARTS)
    assert result.p_value == (result.reference_proportion if randomized else None)
    return result.reference_proportion


@dataclass(frozen=True)
class Cell:
    rates: tuple[float, ...]  # random start, then FIXED in order
    effect_sizes: tuple[float, ...]  # median, 5th, 95th percentile of each of EFFECT_SIZES


EFFECT_SIZES = (("nap", "random"), ("nap", "middle"), ("tau_u", "random"), ("tau_u", "middle"))


@cache
def _measure(phi: float, trend: float) -> Cell:
    rng = np.random.default_rng([763, CELLS.index((phi, trend))])
    data = _series(phi, trend, SERIES, rng)
    drawn = rng.choice(STARTS, size=SERIES)
    hits = np.zeros(1 + len(FIXED))
    sizes: dict[tuple[str, str], list[float]] = {key: [] for key in EFFECT_SIZES}
    for values, start in zip(data, drawn.tolist(), strict=True):
        hits[0] += _proportion(values, start, randomized=True) <= LEVEL
        for column, fixed in enumerate(FIXED.values(), start=1):
            hits[column] += _proportion(values, fixed, randomized=False) <= LEVEL
        for where, first_b in (("random", start), ("middle", FIXED["middle"])):
            a, b = values[: first_b - 1].tolist(), values[first_b - 1 :].tolist()
            sizes["nap", where].append(nap(a, b))
            sizes["tau_u", where].append(tau_u(a, b))
    percentiles = [np.percentile(sizes[key], (50, 5, 95)) for key in EFFECT_SIZES]
    return Cell(
        rates=tuple((hits / SERIES).tolist()),
        effect_sizes=tuple(np.concatenate(percentiles).tolist()),
    )


@pytest.mark.parametrize(("phi", "trend"), CELLS)
def test_exactly_one_start_in_twenty_reaches_the_level(phi: float, trend: float) -> None:
    for values in _series(phi, trend, 25, np.random.default_rng(1)):
        proportions = [_proportion(values, start, randomized=True) for start in STARTS]
        assert sorted(proportions) == pytest.approx([k / 20 for k in range(1, 21)])


@pytest.mark.slow
@pytest.mark.parametrize(("phi", "trend"), CELLS)
def test_a_random_start_keeps_the_nominal_level(phi: float, trend: float) -> None:
    three_standard_errors = 3 * math.sqrt(LEVEL * (1 - LEVEL) / SERIES)
    assert _measure(phi, trend).rates[0] == pytest.approx(LEVEL, abs=three_standard_errors)


@pytest.mark.slow
@pytest.mark.parametrize("language", ["en", "ja"])
def test_the_documentation_prints_the_measured_values(language: str) -> None:
    text = (DOCS / language / "analyses" / "single-case.md").read_text(encoding="utf-8")
    rows = [
        [float(x) for x in re.findall(r"-?\d*\.\d+|-?\d+", line.replace("−", "-"))]
        for line in text.splitlines()
        if re.match(r"\| 0(\.\d)? \| 0(\.\d)? \|", line)
    ]
    expected = [[phi, trend, *_measure(phi, trend).rates] for phi, trend in CELLS]
    expected += [[phi, trend, *_measure(phi, trend).effect_sizes] for phi, trend in CELLS]
    assert len(rows) == len(expected)
    for printed, measured in zip(rows, expected, strict=True):
        # Half of the last printed digit, plus room for a rounding difference
        # between platforms.
        assert printed == pytest.approx(measured, abs=0.0065 if len(printed) > 6 else 0.001)


def _print_tables() -> None:
    for phi, trend in CELLS:
        rates = " | ".join(f"{r:.3f}"[1:] for r in _measure(phi, trend).rates)
        print(f"| {phi:g} | {trend:g} | {rates} |")
    print()
    for phi, trend in CELLS:
        q = [f"{x:.2f}".replace("-", "−") for x in _measure(phi, trend).effect_sizes]
        columns = " | ".join(f"{q[i]} ({q[i + 1]}, {q[i + 2]})" for i in range(0, len(q), 3))
        print(f"| {phi:g} | {trend:g} | {columns} |")


if __name__ == "__main__":
    _print_tables()
