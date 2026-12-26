"""Every fit rejects input that cannot determine its parameters.

``FITS`` lists each public analytics function that runs a numerical fit, with
input it must fit and input that leaves its parameters undetermined, such as
the same delay in every condition. An optimizer given the latter returns its
starting values, or one of many equally good solutions, as if they were
estimates.

``test_every_fit_is_listed`` reads the sources and fails when a public function
reaches an optimizer or a least-squares routine and is neither in ``FITS`` nor
in ``NOT_CHECKED``. It does not see fits written out in closed form (for example
``estimate_resistance_to_change``). Fits with as many points as parameters, and
responses that carry no information (all equal), are not covered either.
"""

from __future__ import annotations

import ast
import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from session_analyzer.analytics.demand import fit_exponential_demand
from session_analyzer.analytics.discounting import (
    fit_hyperbolic_discounting,
    fit_hyperbolic_probability_discounting,
    fit_hyperboloid_discounting,
)
from session_analyzer.analytics.forgetting import fit_forgetting_function
from session_analyzer.analytics.generalization import (
    fit_exponential_gradient,
    fit_gaussian_gradient,
)
from session_analyzer.analytics.hierarchical_gml import fit_hierarchical_gml
from session_analyzer.analytics.killeen_law import fit_killeen_law
from session_analyzer.analytics.log_survivor import fit_bilinear_log_survivor
from session_analyzer.analytics.matching import (
    estimate_matching_parameters,
    fit_single_alternative_matching,
)
from session_analyzer.analytics.matching_induction import fit_matching_with_induction
from session_analyzer.analytics.psychometric import fit_psychometric
from session_analyzer.analytics.rescorla_wagner import fit_rescorla_wagner
from session_analyzer.analytics.stimulus_control import detect_peak_shift
from session_analyzer.analytics.time_matching import estimate_time_matching_parameters
from session_analyzer.analytics.unit_price import (
    compute_cross_price_elasticity,
    fit_unit_price_elasticity,
)

ANALYTICS = Path(__file__).resolve().parent.parent / "src" / "session_analyzer" / "analytics"

DISTINCT = r"requires at least \d+ distinct"


@dataclass(frozen=True)
class Fit:
    """One fit: ``run`` called with ``good`` returns, with each of ``bad`` it does not.

    ``message`` is the pattern of the ``ValueError``; ``None`` marks a fit that
    is documented to return ``None`` for input it cannot fit. The message is
    checked because ``numpy.linalg.LinAlgError`` is a ``ValueError`` too.
    """

    run: Callable[..., Any]
    good: dict[str, Any]
    bad: dict[str, dict[str, Any]]
    message: str | None = DISTINCT


def _ratios(b: list[float], r: list[float], first: str = "responses_ratios") -> dict[str, Any]:
    return {first: b, "reinforcement_ratios": r}


def _induction(r1: list[float], r2: list[float]) -> dict[str, Any]:
    ratios = [a / b for a, b in zip(r1, r2, strict=True)]
    return {
        "responses_ratios": [1.1 * r**0.8 + 0.01 * (i % 2) for i, r in enumerate(ratios)],
        "reinforcement_ratios": ratios,
        "reinforcement_rates_1": r1,
        "reinforcement_rates_2": r2,
    }


def _subjects(xs: dict[str, list[float]]) -> dict[str, Any]:
    noise = [0.05, -0.04, 0.02, -0.03]
    return {
        "log_response_ratios": {
            s: [0.8 * x + e for x, e in zip(v, noise, strict=False)] for s, v in xs.items()
        },
        "log_reinforcement_ratios": xs,
    }


_PEAK = {"s_plus": 550.0, "s_minus": 555.0}

FITS: dict[str, Fit] = {
    "demand.fit_exponential_demand": Fit(
        fit_exponential_demand,
        {"prices": [1, 2, 4, 8, 16], "consumption": [98, 95, 85, 60, 25]},
        {
            "one price, k free": {"prices": [2, 2, 2], "consumption": [10, 9, 11]},
            "two prices, k free": {"prices": [2, 2, 8, 8], "consumption": [10, 9, 5, 4]},
            "one price, k fixed": {"prices": [2, 2, 2], "consumption": [10, 9, 11], "k": 3.0},
            "one price, log10": {
                "prices": [2, 2, 2],
                "consumption": [10, 9, 11],
                "fit_space": "log10",
            },
        },
    ),
    "discounting.fit_hyperbolic_discounting": Fit(
        fit_hyperbolic_discounting,
        {"delays": [1, 7, 30], "values": [95, 80, 50], "amount": 100},
        {
            "one delay": {"delays": [10, 10, 10], "values": [50, 60, 40], "amount": 100},
            "no delay": {"delays": [0, 0, 0], "values": [50, 60, 40], "amount": 100},
        },
    ),
    "discounting.fit_hyperboloid_discounting": Fit(
        fit_hyperboloid_discounting,
        {"delays": [1, 7, 30], "values": [95, 80, 50], "amount": 100},
        {"one delay": {"delays": [10, 10, 10], "values": [50, 60, 40], "amount": 100}},
    ),
    "discounting.fit_hyperbolic_probability_discounting": Fit(
        fit_hyperbolic_probability_discounting,
        {"probabilities": [0.9, 0.5, 0.1], "values": [90, 60, 20], "amount": 100},
        {
            "one probability": {
                "probabilities": [0.5, 0.5, 0.5],
                "values": [50, 60, 40],
                "amount": 100,
            },
        },
        message="probabilities must contain at least 2 distinct",
    ),
    "forgetting.fit_forgetting_function": Fit(
        fit_forgetting_function,
        {"retention_intervals": [0, 2, 4, 8], "log_d": [2.0, 1.5, 1.1, 0.6]},
        {
            "one interval": {"retention_intervals": [4, 4, 4], "log_d": [1.0, 1.1, 0.9]},
            "log d zero everywhere": {"retention_intervals": [0, 2, 4], "log_d": [0.0] * 3},
            "log d above zero at one interval": {
                "retention_intervals": [0, 2, 4],
                "log_d": [1.0, 0.0, 0.0],
            },
        },
        message=r"requires at least 2 different|is not determined",
    ),
    "generalization.fit_exponential_gradient": Fit(
        fit_exponential_gradient,
        {"distances": [0, 1, 2, 3], "responses": [10, 6, 4, 2]},
        {
            "one distance": {"distances": [10, 10, 10], "responses": [5, 6, 4]},
            "no distance": {"distances": [0, 0, 0], "responses": [5, 5, 5]},
        },
    ),
    "generalization.fit_gaussian_gradient": Fit(
        fit_gaussian_gradient,
        {"distances": [0, 1, 2, 3], "responses": [10, 6, 4, 2]},
        {
            "one distance": {"distances": [10, 10, 10], "responses": [5, 6, 4]},
            "no distance": {"distances": [0, 0, 0], "responses": [5, 5, 5]},
        },
    ),
    "hierarchical_gml.fit_hierarchical_gml": Fit(
        fit_hierarchical_gml,
        _subjects({"s1": [-1.0, 0.0, 1.0], "s2": [-1.0, 0.5, 1.5]}),
        {
            "one ratio": _subjects({"s1": [0.5] * 3, "s2": [0.5] * 3}),
            "four observations": _subjects({"s1": [-1.0, 1.0], "s2": [-1.0, 1.0]}),
        },
        message=r"requires at least (\d+ distinct|5 observations)",
    ),
    "killeen_law.fit_killeen_law": Fit(
        fit_killeen_law,
        {"reinforcement_rates": [10, 40, 90], "response_rates": [30, 60, 80], "delta": 0.3},
        {
            "one rate": {
                "reinforcement_rates": [10, 10, 10],
                "response_rates": [30, 40, 50],
                "delta": 0.3,
            }
        },
    ),
    "log_survivor.fit_bilinear_log_survivor": Fit(
        fit_bilinear_log_survivor,
        {"irts": [0.1 * i for i in range(1, 21)] + [2.0 + i for i in range(1, 11)]},
        {
            "one IRT value": {"irts": [0.5] * 25},
            "two IRT values": {"irts": [0.5] * 15 + [1.0] * 15},
        },
        message=None,
    ),
    "matching.estimate_matching_parameters": Fit(
        estimate_matching_parameters,
        _ratios([0.4, 1.1, 2.1], [0.25, 1.0, 4.0]),
        {
            "one ratio": _ratios([1.0, 2.0, 4.0], [2.0, 2.0, 2.0]),
            "one ratio after filtering": _ratios([1.0, 2.0, 0.0], [2.0, 2.0, 4.0]),
        },
    ),
    "matching.fit_single_alternative_matching": Fit(
        fit_single_alternative_matching,
        {"reinforcement_rates": [10.0, 40.0, 90.0], "response_rates": [30.0, 60.0, 80.0]},
        {
            "one rate": {
                "reinforcement_rates": [10.0, 10.0, 10.0],
                "response_rates": [30.0, 40.0, 50.0],
            }
        },
    ),
    "matching_induction.fit_matching_with_induction": Fit(
        fit_matching_with_induction,
        _induction([10, 20, 40, 60, 65], [70, 60, 40, 15, 10]),
        {
            "one condition": _induction([20, 20, 20], [10, 10, 10]),
            "two conditions": _induction([20, 20, 40, 40], [40, 40, 20, 20]),
            "symmetric ratios": _induction([20, 40, 60], [60, 40, 20]),
        },
        message=r"design matrix has rank [12], 3 needed",
    ),
    "psychometric.fit_psychometric": Fit(
        fit_psychometric,
        {"stimuli": [1, 2, 3, 4], "n_correct": [1, 4, 7, 9], "n_total": [10] * 4},
        {
            "one level": {"stimuli": [2, 2, 2], "n_correct": [3, 5, 8], "n_total": [10] * 3},
            "two levels with lapse": {
                "stimuli": [2, 2, 4, 4],
                "n_correct": [3, 4, 8, 9],
                "n_total": [10] * 4,
                "fit_lapse": True,
            },
        },
    ),
    "rescorla_wagner.fit_rescorla_wagner": Fit(
        fit_rescorla_wagner,
        {"observed": [0.3, 0.5, 0.65, 0.45], "us_present": [True, True, True, False]},
        {
            "no US": {"observed": [0.0, 0.0, 0.0], "us_present": [False] * 3},
            "no US, V above 0": {
                "observed": [0.6, 0.45, 0.34],
                "us_present": [False] * 3,
                "initial_v": 0.8,
            },
            "US on the last trial only": {
                "observed": [0.0, 0.0, 0.225],
                "us_present": [False, False, True],
            },
        },
        message="cannot identify",
    ),
    "stimulus_control.detect_peak_shift": Fit(
        detect_peak_shift,
        {
            "stimulus_values": [530.0, 540.0, 550.0, 560.0],
            "response_rates": [20.0, 60.0, 50.0, 10.0],
            **_PEAK,
        },
        {
            "one value": {
                "stimulus_values": [550.0] * 4,
                "response_rates": [20.0, 30.0, 25.0, 20.0],
                **_PEAK,
            },
            "two values": {
                "stimulus_values": [540.0, 540.0, 560.0, 560.0],
                "response_rates": [20.0, 22.0, 40.0, 41.0],
                **_PEAK,
            },
        },
    ),
    "time_matching.estimate_time_matching_parameters": Fit(
        estimate_time_matching_parameters,
        _ratios([0.4, 1.1, 2.1], [0.25, 1.0, 4.0], "time_ratios"),
        {"one ratio": _ratios([1.0, 2.0, 4.0], [2.0, 2.0, 2.0], "time_ratios")},
    ),
    "unit_price.compute_cross_price_elasticity": Fit(
        compute_cross_price_elasticity,
        {"prices_other": [1.0, 2.0, 4.0], "consumption_target": [10.0, 12.0, 15.0]},
        {"one price": {"prices_other": [2.0] * 3, "consumption_target": [10.0, 9.0, 11.0]}},
    ),
    "unit_price.fit_unit_price_elasticity": Fit(
        fit_unit_price_elasticity,
        {"unit_prices": [1.0, 2.0, 4.0], "consumption": [10.0, 8.0, 5.0]},
        {"one price": {"unit_prices": [2.0] * 3, "consumption": [10.0, 9.0, 11.0]}},
    ),
}

NOT_CHECKED: dict[str, str] = {
    "demand.compute_pmax": "searches the price of maximum expenditure of given parameters; "
    "no data are fitted",
    "within_session.analyze_within_session": "the predictor is the bin number, so its values "
    "always differ; a segment of one bin has slope 0 by definition",
}


# ---------------------------------------------------------------------------
# Finding the fits in the sources
# ---------------------------------------------------------------------------

ROUTINES = {
    "curve_fit",
    "differential_evolution",
    "least_squares",
    "linregress",
    "lstsq",
    "minimize",
    "minimize_scalar",
    "polyfit",
}


def _names_used(node: ast.AST) -> set[str]:
    names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
    return names | {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}


def _public_fits(sources: dict[str, str]) -> set[str]:
    """Return ``module.function`` of public functions that reach a fitting routine.

    A routine is a name in ``ROUTINES`` or anything imported from
    ``scipy.optimize``. Private helpers are followed, also across modules;
    a public function that calls another public fit is not reported, because
    the fit it calls is.
    """
    uses: dict[str, set[str]] = {}
    where: list[tuple[str, str]] = []
    reaching = set(ROUTINES)
    for module, source in sources.items():
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "scipy.optimize":
                reaching |= {alias.asname or alias.name for alias in node.names}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                uses.setdefault(node.name, set()).update(_names_used(node))
                where.append((module, node.name))
    grew = True
    while grew:
        found = {n for n, used in uses.items() if n.startswith("_") and used & reaching}
        grew = not found <= reaching
        reaching |= found
    return {
        f"{module}.{name}"
        for module, name in where
        if not name.startswith("_") and uses[name] & reaching
    }


@pytest.mark.unit
def test_every_fit_is_listed() -> None:
    sources = {p.stem: p.read_text(encoding="utf-8") for p in ANALYTICS.glob("*.py")}
    found = _public_fits(sources)
    listed = set(FITS) | set(NOT_CHECKED)
    assert not found - listed, (
        f"fits without a row of undetermined input in FITS: {sorted(found - listed)}"
    )
    assert not listed - found, f"rows that match no fit: {sorted(listed - found)}"
    assert not set(FITS) & set(NOT_CHECKED)


@pytest.mark.unit
def test_search_follows_private_helpers_and_scipy_aliases() -> None:
    sources = {
        "a": "import numpy as np\ndef _line(x, y):\n    return np.polyfit(x, y, 1)\n",
        "b": "def _inner(x):\n    return _line(x, x)\ndef slope(x):\n    return _inner(x)\n",
        "c": "from scipy.optimize import root as solve\ndef zero(f):\n    return solve(f, 0)\n",
        "d": "def report(x):\n    return slope(x)\ndef mean(x):\n    return sum(x) / len(x)\n",
    }
    assert _public_fits(sources) == {"b.slope", "c.zero"}


# ---------------------------------------------------------------------------
# Running them
# ---------------------------------------------------------------------------

_BAD = [
    pytest.param(fit, kwargs, id=f"{name}-{label}")
    for name, fit in FITS.items()
    for label, kwargs in fit.bad.items()
]


@pytest.mark.unit
@pytest.mark.parametrize("fit", FITS.values(), ids=FITS.keys())
def test_fit_returns_finite_estimates_for_ordinary_input(fit: Fit) -> None:
    result = fit.run(**fit.good)
    assert result is not None
    numbers = [v for v in vars(result).values() if isinstance(v, float)]
    assert numbers and all(math.isfinite(v) for v in numbers)


@pytest.mark.unit
@pytest.mark.parametrize(("fit", "kwargs"), _BAD)
def test_fit_rejects_input_that_leaves_parameters_undetermined(
    fit: Fit, kwargs: dict[str, Any]
) -> None:
    if fit.message is None:
        assert fit.run(**kwargs) is None
        return
    with pytest.raises(ValueError, match=fit.message):
        fit.run(**kwargs)
