"""Tests for psychometric-function fitting."""

from __future__ import annotations

import numpy as np
import pytest

from session_analyzer.analytics.psychometric import (
    PsychometricFit,
    fit_psychometric,
)


@pytest.mark.unit
def test_logit_recovers_known_threshold_and_slope() -> None:
    rng = np.random.default_rng(1)
    mu_true, sigma_true = 5.0, 1.5
    stimuli = list(np.linspace(-2.0, 12.0, 15))
    n_total = [200] * len(stimuli)
    p_true = 1.0 / (1.0 + np.exp(-(np.array(stimuli) - mu_true) / sigma_true))
    n_correct = list(rng.binomial(n_total, p_true))

    result = fit_psychometric(stimuli, n_correct, n_total, link="logit")

    assert isinstance(result, PsychometricFit)
    assert result.mu == pytest.approx(mu_true, abs=0.3)
    assert result.sigma == pytest.approx(sigma_true, abs=0.3)


@pytest.mark.unit
def test_probit_recovers_known_threshold_and_slope() -> None:
    rng = np.random.default_rng(2)
    from scipy.stats import norm
    mu_true, sigma_true = 0.0, 2.0
    stimuli = list(np.linspace(-6.0, 6.0, 13))
    n_total = [200] * len(stimuli)
    p_true = norm.cdf((np.array(stimuli) - mu_true) / sigma_true)
    n_correct = list(rng.binomial(n_total, p_true))

    result = fit_psychometric(stimuli, n_correct, n_total, link="probit")

    assert result.mu == pytest.approx(mu_true, abs=0.3)
    assert result.sigma == pytest.approx(sigma_true, abs=0.3)


@pytest.mark.unit
def test_2afc_design_with_gamma_half() -> None:
    rng = np.random.default_rng(3)
    mu_true, sigma_true = 4.0, 1.0
    stimuli = list(np.linspace(0.0, 8.0, 9))
    n_total = [400] * len(stimuli)
    inner = 1.0 / (1.0 + np.exp(-(np.array(stimuli) - mu_true) / sigma_true))
    p_true = 0.5 + 0.5 * inner
    n_correct = list(rng.binomial(n_total, p_true))

    result = fit_psychometric(
        stimuli, n_correct, n_total, link="logit", gamma=0.5
    )
    assert result.gamma == 0.5
    assert result.mu == pytest.approx(mu_true, abs=0.3)


@pytest.mark.unit
def test_fit_lapse_recovers_upper_asymptote_shortfall() -> None:
    rng = np.random.default_rng(4)
    mu_true, sigma_true, lapse_true = 0.0, 1.0, 0.05
    stimuli = list(np.linspace(-5.0, 5.0, 21))
    n_total = [800] * len(stimuli)
    inner = 1.0 / (1.0 + np.exp(-(np.array(stimuli) - mu_true) / sigma_true))
    p_true = (1.0 - lapse_true) * inner
    n_correct = list(rng.binomial(n_total, p_true))

    result = fit_psychometric(
        stimuli, n_correct, n_total, link="logit", fit_lapse=True
    )
    assert result.lapse == pytest.approx(lapse_true, abs=0.02)


@pytest.mark.unit
def test_raises_on_invalid_link() -> None:
    with pytest.raises(ValueError, match="link"):
        fit_psychometric([1.0, 2.0, 3.0], [1, 2, 3], [10, 10, 10], link="bad")  # type: ignore[arg-type]


@pytest.mark.unit
def test_raises_on_length_mismatch() -> None:
    with pytest.raises(ValueError, match="same length"):
        fit_psychometric([1.0, 2.0], [1, 2, 3], [10, 10, 10])


@pytest.mark.unit
def test_raises_on_invalid_counts() -> None:
    with pytest.raises(ValueError, match="n_correct"):
        fit_psychometric([1.0, 2.0, 3.0], [11, 5, 5], [10, 10, 10])


# ---------------------------------------------------------------------------
# Reference implementation (S-166).
#
# With gamma = 0 and lapse = 0 the model is a binomial GLM,
# P = F(b0 + b1 x), with mu = -b0 / b1 and sigma = 1 / b1 (F = logistic for
# "logit", standard normal CDF for "probit"). Expected values are the
# maximum-likelihood estimates from statsmodels 0.15.0
# ``GLM(family=Binomial(link=Logit() | Probit()))`` on the data below; the
# log-likelihood excludes the binomial coefficients, as fit_psychometric
# does. psignifit 4 is not used: it reports Bayesian posterior estimates,
# which are a different estimator.
# ---------------------------------------------------------------------------

_X = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
_NC = [3, 8, 17, 26, 33, 37]
_NT = [40] * 6


@pytest.mark.unit
@pytest.mark.parametrize(
    ("link", "mu", "sigma", "ll"),
    [
        ("logit", 3.3895720954, 1.0102627427, -113.1267719610),
        ("probit", 3.3972464501, 1.7184697055, -113.1360968426),
    ],
)
@pytest.mark.reference(
    module="psychometric",
    verdict="reference-implementation",
    source="Wichmann & Hill (2001)",
)
def test_matches_statsmodels_binomial_glm(
    link: str, mu: float, sigma: float, ll: float
) -> None:
    """Relative tolerance 1e-6 (Nelder-Mead vs IRLS convergence)."""
    fit = fit_psychometric(_X, _NC, _NT, link=link)  # type: ignore[arg-type]
    assert fit.mu == pytest.approx(mu, rel=1e-6)
    assert fit.sigma == pytest.approx(sigma, rel=1e-6)
    assert fit.log_likelihood == pytest.approx(ll, rel=1e-9)


@pytest.mark.unit
@pytest.mark.parametrize("link", ["logit", "probit"])
@pytest.mark.parametrize(
    ("stimuli", "n_correct", "fit_lapse", "message"),
    [
        (
            [2.0] * 3,
            [3, 5, 8],
            False,
            "2 distinct stimulus levels to identify its 2 parameters; got 1",
        ),
        (
            [2.0] * 3,
            [3, 5, 8],
            True,
            "3 distinct stimulus levels to identify its 3 parameters; got 1",
        ),
        (
            [2.0, 2.0, 4.0, 4.0],
            [3, 4, 8, 9],
            True,
            "3 distinct stimulus levels to identify its 3 parameters; got 2",
        ),
    ],
)
def test_raises_when_stimulus_levels_do_not_identify_the_parameters(
    link: str, stimuli: list[float], n_correct: list[int], fit_lapse: bool, message: str
) -> None:
    with pytest.raises(ValueError, match=rf"psychometric fit requires at least {message}$"):
        fit_psychometric(
            stimuli, n_correct, [10] * len(stimuli), link=link, fit_lapse=fit_lapse  # type: ignore[arg-type]
        )


@pytest.mark.unit
def test_without_lapse_accepts_two_distinct_stimulus_levels() -> None:
    """Two levels pin the logit line: 7/20 correct at 2 and 17/20 at 4."""
    fit = fit_psychometric([2.0, 2.0, 4.0, 4.0], [3, 4, 8, 9], [10] * 4)
    low, high = np.log(7 / 13), np.log(17 / 3)
    sigma = 2.0 / (high - low)
    assert fit.sigma == pytest.approx(sigma, rel=1e-5)
    assert fit.mu == pytest.approx(2.0 - sigma * low, rel=1e-5)
