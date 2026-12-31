"""Delay- and probability-discounting fits, and a check for nonsystematic data.

Two standard models of delay discounting are provided:

- **Hyperbolic** (Mazur, 1987): ``V = A / (1 + k * D)``
- **Hyperboloid** (Myerson & Green, 1995; Green & Myerson, 2004):
  ``V = A / (1 + k * D)^s``

The hyperboloid here raises the whole denominator to ``s``. Rachlin's
(2006) two-parameter form raises delay itself to a power,
``V = A / (1 + k * D^s)``; it is a different function and is not the
model fitted by :func:`fit_hyperboloid_discounting`.

where ``A`` is the undiscounted amount, ``D`` is delay, ``V`` is the
subjective (indifference-point) value, ``k`` is the discounting rate,
and ``s`` is the non-linearity exponent.

The hyperboloid reduces to the hyperbolic model when ``s = 1``. Fitting
is performed on the raw (V, D) pairs via non-linear least squares
(``scipy.optimize.curve_fit``) rather than a log-transform, so that
``A`` need not equal ``V(0)`` exactly in the data (useful when the
zero-delay value is itself a psychometric estimate).

Probability discounting uses the hyperbola of Rachlin, Raineri, and Cross
(1991, Equation 5): ``v = V / (1 + h * theta)``, where ``theta`` is the
odds against receiving the reinforcer, ``(1 / p) - 1``.

:func:`check_nonsystematic_discounting` applies the two criteria of Johnson
and Bickel (2008) to the indifference points themselves, without fitting a
model.

References
----------
Mazur, J. E. (1987). An adjusting procedure for studying delayed
    reinforcement. In M. L. Commons, J. E. Mazur, J. A. Nevin, &
    H. Rachlin (Eds.), *Quantitative analyses of behavior, Vol. 5:
    The effect of delay and of intervening events on reinforcement
    value* (pp. 55-73). Lawrence Erlbaum Associates.

Myerson, J., & Green, L. (1995). Discounting of delayed rewards: Models
    of individual choice. *Journal of the Experimental Analysis of
    Behavior*, *64*(3), 263-276. https://doi.org/10.1901/jeab.1995.64-263

Green, L., & Myerson, J. (2004). A discounting framework for choice
    with delayed and probabilistic rewards. *Psychological Bulletin*,
    *130*(5), 769-792. https://doi.org/10.1037/0033-2909.130.5.769

Rachlin, H. (2006). Notes on discounting. *Journal of the Experimental
    Analysis of Behavior*, *85*(3), 425-435.
    https://doi.org/10.1901/jeab.2006.85-05

Rachlin, H., Raineri, A., & Cross, D. (1991). Subjective probability and
    delay. *Journal of the Experimental Analysis of Behavior*, *55*(2),
    233-244. https://doi.org/10.1901/jeab.1991.55-233

Johnson, M. W., & Bickel, W. K. (2008). An algorithm for identifying
    nonsystematic delay-discounting data. *Experimental and Clinical
    Psychopharmacology*, *16*(3), 264-274.
    https://doi.org/10.1037/1064-1297.16.3.264
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy.optimize import curve_fit

from session_analyzer._identifiability import require_distinct


@dataclass(frozen=True)
class HyperbolicDiscountingParameters:
    """Mazur (1987) hyperbolic discounting fit result.

    Attributes
    ----------
    k : float
        Discounting rate. Larger ``k`` means steeper discounting.
    r_squared : float
        Coefficient of determination of the non-linear fit.
    n : int
        Number of (delay, value) pairs used for the fit.
    """

    k: float
    r_squared: float
    n: int


@dataclass(frozen=True)
class HyperboloidDiscountingParameters:
    """Myerson & Green (1995) / Green & Myerson (2004) hyperboloid fit result.

    Attributes
    ----------
    k : float
        Discounting rate.
    s : float
        Non-linearity exponent. ``s = 1`` reduces to Mazur's hyperbolic.
    r_squared : float
        Coefficient of determination of the non-linear fit.
    n : int
        Number of (delay, value) pairs used for the fit.
    """

    k: float
    s: float
    r_squared: float
    n: int


@dataclass(frozen=True)
class HyperbolicProbabilityDiscountingParameters:
    """Rachlin, Raineri, & Cross (1991) probability-discounting fit result.

    Attributes
    ----------
    h : float
        Discounting rate per unit of odds against. ``h = 1`` values an
        outcome at its expected value ``p * V``; ``h > 1`` values it below
        that, ``h < 1`` above it.
    r_squared : float
        Coefficient of determination of the non-linear fit.
    n : int
        Number of (probability, value) pairs used for the fit.
    """

    h: float
    r_squared: float
    n: int


@dataclass(frozen=True)
class NonsystematicDiscountingCheck:
    """Result of :func:`check_nonsystematic_discounting`.

    Attributes
    ----------
    criterion_1 : bool
        ``True`` when the data meet Criterion 1 of Johnson & Bickel (2008):
        some indifference point is higher than the one at the next shorter
        delay by more than the threshold.
    criterion_2 : bool
        ``True`` when the data meet Criterion 2:
        the last indifference point is not lower than the first by at least
        the threshold.

    Johnson & Bickel (2008) call data nonsystematic when either is met.
    """

    criterion_1: bool
    criterion_2: bool


def _hyperbolic(delay: np.ndarray, k: float, amount: float) -> np.ndarray:
    return amount / (1.0 + k * delay)


def _hyperboloid(delay: np.ndarray, k: float, s: float, amount: float) -> np.ndarray:
    return amount / np.power(1.0 + k * delay, s)


def _r_squared(observed: np.ndarray, predicted: np.ndarray) -> float:
    ss_res = float(np.sum((observed - predicted) ** 2))
    ss_tot = float(np.sum((observed - np.mean(observed)) ** 2))
    if ss_tot == 0.0:
        return 0.0
    return 1.0 - ss_res / ss_tot


def _validate_inputs(
    delays: Sequence[float],
    values: Sequence[float],
    amount: float,
) -> tuple[np.ndarray, np.ndarray]:
    if len(delays) != len(values):
        raise ValueError(
            f"delays and values must have the same length (got {len(delays)} and {len(values)})"
        )
    if amount <= 0.0:
        raise ValueError(f"amount must be positive, got {amount}")
    if len(delays) < 2:
        raise ValueError(f"discounting fits require at least 2 data points, got {len(delays)}")
    d = np.array(delays, dtype=np.float64)
    v = np.array(values, dtype=np.float64)
    if np.any(d < 0.0):
        raise ValueError("delays must be non-negative")
    require_distinct(
        d,
        2,
        fit="discounting fit",
        predictor="delays",
        purpose="to fit a discounting curve",
    )
    return d, v


def _validate_points(
    predictors: Sequence[float],
    values: Sequence[float],
    amount: float,
    *,
    predictor: str,
) -> tuple[np.ndarray, np.ndarray]:
    if len(predictors) != len(values):
        raise ValueError(
            f"{predictor} and values must have the same length "
            f"(got {len(predictors)} and {len(values)})"
        )
    if not (math.isfinite(amount) and amount > 0.0):
        raise ValueError(f"amount must be positive and finite, got {amount}")
    if len(predictors) < 2:
        raise ValueError(f"at least 2 data points are required, got {len(predictors)}")
    x = np.array(predictors, dtype=np.float64)
    v = np.array(values, dtype=np.float64)
    if not np.all(np.isfinite(v)):
        raise ValueError("values must be finite")
    return x, v


def fit_hyperbolic_discounting(
    delays: Sequence[float],
    values: Sequence[float],
    *,
    amount: float,
) -> HyperbolicDiscountingParameters:
    """Fit Mazur's (1987) hyperbolic discounting model ``V = A / (1 + k D)``.

    Parameters
    ----------
    delays : sequence of float
        Delays (non-negative, same units as ``k``'s inverse).
    values : sequence of float
        Subjective (indifference-point) values for each delay.
    amount : float
        Undiscounted amount ``A`` (strictly positive).

    Returns
    -------
    HyperbolicDiscountingParameters

    Raises
    ------
    ValueError
        On length mismatch, a non-positive amount, a negative delay, or
        fewer than 2 data points or 2 distinct delays.
    """
    d, v = _validate_inputs(delays, values, amount)

    popt, _ = curve_fit(
        lambda delay, k: _hyperbolic(delay, k, amount),
        d,
        v,
        p0=[0.01],
        maxfev=10_000,
    )
    k = float(popt[0])
    predicted = _hyperbolic(d, k, amount)
    return HyperbolicDiscountingParameters(
        k=k,
        r_squared=_r_squared(v, predicted),
        n=len(d),
    )


def fit_hyperboloid_discounting(
    delays: Sequence[float],
    values: Sequence[float],
    *,
    amount: float,
) -> HyperboloidDiscountingParameters:
    """Fit the Myerson & Green (1995) hyperboloid ``V = A / (1 + k D)^s``.

    Parameters
    ----------
    delays : sequence of float
        Delays (non-negative).
    values : sequence of float
        Subjective values for each delay.
    amount : float
        Undiscounted amount ``A`` (strictly positive).

    Returns
    -------
    HyperboloidDiscountingParameters

    Raises
    ------
    ValueError
        On length mismatch, a non-positive amount, a negative delay, or
        fewer than 2 data points or 2 distinct delays.
    """
    d, v = _validate_inputs(delays, values, amount)

    popt, _ = curve_fit(
        lambda delay, k, s: _hyperboloid(delay, k, s, amount),
        d,
        v,
        p0=[0.01, 1.0],
        maxfev=20_000,
    )
    k, s = float(popt[0]), float(popt[1])
    predicted = _hyperboloid(d, k, s, amount)
    return HyperboloidDiscountingParameters(
        k=k,
        s=s,
        r_squared=_r_squared(v, predicted),
        n=len(d),
    )


def fit_hyperbolic_probability_discounting(
    probabilities: Sequence[float],
    values: Sequence[float],
    *,
    amount: float,
) -> HyperbolicProbabilityDiscountingParameters:
    """Fit ``v = V / (1 + h * theta)`` with ``theta = (1 / p) - 1``.

    This is Equation 5 of Rachlin, Raineri, & Cross (1991); ``theta`` is the
    odds against receiving the reinforcer.

    Parameters
    ----------
    probabilities : sequence of float
        Probability of the reinforcer for each value, as a proportion
        strictly between 0 and 1. The odds against are undefined at 0. The
        source reports no treatment of 1, so 1 is rejected too.
    values : sequence of float
        Subjective (indifference-point) values for each probability.
    amount : float
        Amount ``V`` of the probabilistic reinforcer (strictly positive).

    Returns
    -------
    HyperbolicProbabilityDiscountingParameters

    Raises
    ------
    ValueError
        On length mismatch, a non-positive or non-finite amount, a
        probability outside the open interval (0, 1), a non-finite value, or
        fewer than 2 data points or 2 distinct probabilities.
    """
    p, v = _validate_points(probabilities, values, amount, predictor="probabilities")
    if not np.all((p > 0.0) & (p < 1.0)):
        raise ValueError("probabilities must be strictly between 0 and 1")
    if len(np.unique(p)) < 2:
        raise ValueError("probabilities must contain at least 2 distinct values")

    odds_against = (1.0 / p) - 1.0
    popt, _ = curve_fit(
        lambda theta, h: _hyperbolic(theta, h, amount),
        odds_against,
        v,
        p0=[1.0],
        maxfev=10_000,
    )
    h = float(popt[0])
    return HyperbolicProbabilityDiscountingParameters(
        h=h,
        r_squared=_r_squared(v, _hyperbolic(odds_against, h, amount)),
        n=len(p),
    )


def check_nonsystematic_discounting(
    delays: Sequence[float],
    values: Sequence[float],
    *,
    amount: float,
    criterion_1_threshold: float = 0.2,
    criterion_2_threshold: float = 0.1,
) -> NonsystematicDiscountingCheck:
    """Apply the criteria of Johnson & Bickel (2008) to indifference points.

    The authors call data nonsystematic when either of two criteria is met:

    1. From one delay to the next longer one, the value rises by more than
       ``criterion_1_threshold * amount``. A rise of exactly that size does
       not meet the criterion.
    2. The value at the longest delay is not lower than the value at the
       shortest delay by at least ``criterion_2_threshold * amount``. A fall
       of exactly that size does not meet the criterion.

    No point is removed, and nothing is decided about excluding the data.
    The authors chose 20% and 10% by inspecting data whose longest delay was
    25 years and note that other values, or only one of the criteria, may
    suit other experiments; with short delays, little discounting can be
    valid.

    Parameters
    ----------
    delays : sequence of float
        Delays (non-negative, all distinct, in any order). For probability
        discounting, pass the odds against, ``(1 / p) - 1``.
    values : sequence of float
        Subjective (indifference-point) values for each delay.
    amount : float
        Undiscounted amount (strictly positive).
    criterion_1_threshold : float, optional
        Largest accepted rise between neighboring delays, as a proportion of
        ``amount`` from 0 to 1.
    criterion_2_threshold : float, optional
        Smallest expected fall, as a proportion of ``amount`` from 0 to 1.

    Returns
    -------
    NonsystematicDiscountingCheck

    Raises
    ------
    ValueError
        On length mismatch, a non-positive or non-finite amount, a negative,
        repeated, or non-finite delay, a non-finite value, fewer than 2 data
        points, or a threshold outside 0 to 1.
    """
    d, v = _validate_points(delays, values, amount, predictor="delays")
    if not np.all(np.isfinite(d)):
        raise ValueError("delays must be finite")
    if np.any(d < 0.0):
        raise ValueError("delays must be non-negative")
    if len(np.unique(d)) < len(d):
        raise ValueError("delays must be distinct")
    if not 0.0 <= criterion_1_threshold <= 1.0:
        raise ValueError(f"criterion_1_threshold must be from 0 to 1, got {criterion_1_threshold}")
    if not 0.0 <= criterion_2_threshold <= 1.0:
        raise ValueError(f"criterion_2_threshold must be from 0 to 1, got {criterion_2_threshold}")

    # A change equal to a threshold can come out slightly off in binary
    # floating point (0.9 - 0.7 > 0.2, 0.9 - 0.8 < 0.1).
    tolerance = 1e-9 * amount
    rise = float(np.max(np.diff(v[np.argsort(d)])))
    accepted = criterion_1_threshold * amount
    rises = rise > accepted and not math.isclose(rise, accepted, abs_tol=tolerance)

    fall = float(v[np.argmin(d)] - v[np.argmax(d)])
    required = criterion_2_threshold * amount
    reaches = fall >= required or math.isclose(fall, required, abs_tol=tolerance)
    return NonsystematicDiscountingCheck(criterion_1=rises, criterion_2=not reaches)
