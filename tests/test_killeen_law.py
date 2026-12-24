"""Tests for Killeen (1994) MPR fitting."""

from __future__ import annotations

import numpy as np
import pytest

from session_analyzer.analytics.killeen_law import (
    KilleenLawParameters,
    fit_killeen_law,
)


def _killeen(r: float, k: float, a: float, delta: float) -> float:
    return (k * a * r) / (a * r * delta + 1.0)


@pytest.mark.unit
def test_recovers_known_parameters_with_delta_fixed() -> None:
    k, a, delta = 2.0, 0.5, 0.02
    rs = [0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0]
    bs = [_killeen(r, k, a, delta) for r in rs]

    result = fit_killeen_law(rs, bs, delta=delta)

    assert isinstance(result, KilleenLawParameters)
    assert result.k == pytest.approx(k, rel=1e-3)
    assert result.a == pytest.approx(a, rel=1e-3)
    assert result.delta == pytest.approx(delta, abs=1e-12)
    assert result.r_squared > 0.999
    assert result.n == 7


@pytest.mark.unit
def test_predicts_monotonically_increasing_toward_asymptote() -> None:
    k, a, delta = 2.0, 1.0, 0.01
    asymptote = k / delta  # 200
    rs = [1.0, 5.0, 20.0, 100.0, 500.0]
    bs = [_killeen(r, k, a, delta) for r in rs]
    assert all(bs[i] < bs[i + 1] for i in range(len(bs) - 1))
    assert bs[-1] < asymptote


@pytest.mark.unit
def test_raises_on_non_positive_delta() -> None:
    with pytest.raises(ValueError, match="delta"):
        fit_killeen_law([1.0, 2.0, 3.0], [1.0, 2.0, 3.0], delta=0.0)


@pytest.mark.unit
def test_raises_on_length_mismatch() -> None:
    with pytest.raises(ValueError, match="same length"):
        fit_killeen_law([1.0, 2.0], [10.0], delta=0.05)


@pytest.mark.unit
def test_raises_on_insufficient_data() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        fit_killeen_law([1.0], [10.0], delta=0.05)


# ---------------------------------------------------------------------------
# Identifiability (Killeen, 1994; module docstring)
# ---------------------------------------------------------------------------
#
# B = k a R / (a R delta + 1) = beta R / (gamma R + 1) with beta = a k and
# gamma = a delta. Fitting with a different fixed delta must reproduce the
# same curve and the same beta and gamma; the asymptote is k / delta.


@pytest.mark.unit
@pytest.mark.reference(
    module="killeen_law",
    verdict="not-retrieved",
    source="Killeen (1994)",
)
def test_wrong_delta_recovers_same_beta_and_gamma() -> None:
    k, a, delta = 100.0, 0.5, 0.01
    rates = np.array([0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 100.0])
    responses = k * a * rates / (a * rates * delta + 1.0)
    for fixed_delta in (0.01, 0.02, 0.005):
        fit = fit_killeen_law(list(rates), list(responses), delta=fixed_delta)
        assert fit.a * fit.k == pytest.approx(a * k, rel=1e-5)
        assert fit.a * fit.delta == pytest.approx(a * delta, rel=1e-5)
        assert fit.k / fit.delta == pytest.approx(k / delta, rel=1e-5)
        assert fit.r_squared == pytest.approx(1.0, abs=1e-9)


@pytest.mark.unit
@pytest.mark.parametrize("rate", [10.0, 0.0])
def test_raises_when_reinforcement_rate_never_varies(rate: float) -> None:
    with pytest.raises(
        ValueError,
        match=r"Killeen MPR fit requires at least 2 distinct reinforcement rates "
        r"to identify its 2 parameters; got 1 after filtering",
    ):
        fit_killeen_law([rate] * 3, [30.0, 40.0, 50.0], delta=0.3)


@pytest.mark.unit
def test_accepts_two_distinct_rates() -> None:
    k, a, delta = 2.0, 0.5, 0.02
    rs = [1.0, 1.0, 100.0, 100.0]
    fit = fit_killeen_law(rs, [_killeen(r, k, a, delta) for r in rs], delta=delta)
    assert fit.k == pytest.approx(k, rel=1e-4)
    assert fit.a == pytest.approx(a, rel=1e-4)
