"""Checks that a fit's predictor can determine the fit's parameters."""

from __future__ import annotations

import numpy as np


def require_distinct(
    values: np.ndarray,
    minimum: int,
    *,
    fit: str,
    predictor: str,
    purpose: str,
    after_filtering: bool = False,
) -> None:
    """Raise ``ValueError`` when ``values`` has too few distinct entries.

    With fewer distinct predictor values than free parameters, many
    parameter sets fit equally well, and an optimizer returns whichever one
    its starting point leads to. Values are compared exactly.

    Parameters
    ----------
    values : np.ndarray
        Predictor values that enter the fit.
    minimum : int
        Number of distinct values required.
    fit, predictor, purpose : str
        Words of the message: ``"<fit> requires at least <minimum> distinct
        <predictor> <purpose>; got <count>"``.
    after_filtering : bool
        Whether the caller dropped invalid observations first; the message
        then says so.
    """
    count = int(np.unique(values).size)
    if count < minimum:
        suffix = " after filtering" if after_filtering else ""
        raise ValueError(
            f"{fit} requires at least {minimum} distinct {predictor} {purpose}; "
            f"got {count}{suffix}"
        )
