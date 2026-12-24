"""Measures of discrimination-reversal learning with discrete trials.

In a reversal procedure one alternative has the higher probability of
reinforcement, and the two alternatives swap within the session, for example
after eight consecutive choices of the richer one. Two functions read the
trial-by-trial record:

- :func:`analyze_reversals` -- reversals per 100 completed trials, and for each
  phase between reversals the errors, split into perseverative errors
  (before the first correct choice after the reversal) and reacquisition
  errors (the rest), the division Beale (1970) describes from Eimas (1967).
- :func:`analyze_win_stay_lose_shift` -- the proportion of reinforced choices
  followed by the same choice, and of non-reinforced choices followed by a
  different one.

A choice is *correct* when it is of the richer alternative at that trial,
whether or not it was reinforced. A trial without a choice is an omission and
is given as ``None``.

:func:`~session_analyzer.analytics.stay_switch.analyze_stay_switch` counts
changeovers without regard to the preceding outcome.

What the sources leave open
---------------------------
The definitions divide by *all* reinforced (or non-reinforced) choices and do
not say what to do when the next trial has no choice, or when a reversal falls
between the two trials. The defaults follow the definitions as written: such
choices stay in the denominator. ``no_next_choice`` and ``across_reversals``
select the alternatives; report the setting with the result.

References
----------
Bari, A., Theobald, D. E., Caprioli, D., Mar, A. C., Aidoo-Micah, A.,
    Dalley, J. W., & Robbins, T. W. (2010). Serotonin modulates sensitivity to
    reward and negative feedback in a probabilistic reversal learning task in
    rats. *Neuropsychopharmacology*, *35*(6), 1290-1301.
    https://doi.org/10.1038/npp.2009.233

Beale, I. L. (1970). The effects of amount of training per reversal on
    successive reversals of a color discrimination. *Journal of the
    Experimental Analysis of Behavior*, *14*(3), 345-352.
    https://doi.org/10.1901/jeab.1970.14-345

Dalton, G. L., Wang, N. Y., Phillips, A. G., & Floresco, S. B. (2016).
    Multifaceted contributions by different regions of the orbitofrontal and
    medial prefrontal cortex to probabilistic reversal learning. *Journal of
    Neuroscience*, *36*(6), 1996-2006.
    https://doi.org/10.1523/JNEUROSCI.3366-15.2016

Verharen, J. P. H., den Ouden, H. E. M., Adan, R. A. H., & Vanderschuren,
    L. J. M. J. (2020). Modulation of value-based decision making behavior by
    subregions of the rat prefrontal cortex. *Psychopharmacology*, *237*(5),
    1267-1280. https://doi.org/10.1007/s00213-020-05454-7
"""

from __future__ import annotations

from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from typing import Literal

NoNextChoice = Literal["count", "drop", "skip"]
PreviousChoice = Literal["all", "correct", "incorrect"]


@dataclass(frozen=True)
class ReversalPhase:
    """Trials between two reversals (the first phase is the initial discrimination).

    Attributes
    ----------
    richer_side : Hashable
        Alternative with the higher probability of reinforcement.
    first_trial : int
        Index (from 0) of the first trial of the phase.
    completed : bool
        True when a reversal ended the phase, False when the session did.
    n_correct, n_errors : int
        Choices of the richer alternative, and of any other. In a completed
        phase ``n_errors`` is the number of errors to criterion (Dalton et
        al., 2016).
    n_omissions : int
        Trials without a choice.
    perseverative_errors : int or None
        Errors before the first correct choice of the phase. Omissions among
        them are neither errors nor the end of the run. If the session ended
        before a correct choice, all errors of the phase. ``None`` in the
        first phase, which no reversal precedes.
    reacquisition_errors : int or None
        ``n_errors - perseverative_errors``. ``None`` in the first phase.
    """

    richer_side: Hashable
    first_trial: int
    completed: bool
    n_correct: int
    n_errors: int
    n_omissions: int
    perseverative_errors: int | None
    reacquisition_errors: int | None


@dataclass(frozen=True)
class ReversalMetrics:
    """Reversals and errors of one session.

    Attributes
    ----------
    n_trials : int
        All trials, omissions included.
    n_omissions : int
    n_reversals : int
        Changes of the richer alternative between consecutive trials. A
        reversal that is due after the last trial does not appear in the
        record and is not counted.
    reversals_per_100_trials : float or None
        ``100 * n_reversals / (n_trials - n_omissions)`` (Dalton et al., 2016);
        ``None`` when every trial is an omission.
    phases : tuple of ReversalPhase
        ``n_reversals + 1`` phases in order.
    """

    n_trials: int
    n_omissions: int
    n_reversals: int
    reversals_per_100_trials: float | None
    phases: tuple[ReversalPhase, ...]


@dataclass(frozen=True)
class WinStayLoseShift:
    """Win-stay and lose-shift proportions with their counts.

    Attributes
    ----------
    win_stay : float or None
        ``n_win_stay / n_win``; ``None`` when ``n_win`` is 0.
    lose_shift : float or None
        ``n_lose_shift / n_lose``; ``None`` when ``n_lose`` is 0.
    n_win, n_lose : int
        Reinforced and non-reinforced choices in the denominators.
    n_win_stay : int
        Reinforced choices followed by the same choice.
    n_lose_shift : int
        Non-reinforced choices followed by a different choice.
    """

    win_stay: float | None
    lose_shift: float | None
    n_win: int
    n_win_stay: int
    n_lose: int
    n_lose_shift: int


def _check_choices(choices: Sequence[Hashable | None]) -> None:
    if len(choices) == 0:
        raise ValueError("at least one trial is required")
    # NaN is unequal to itself and would otherwise be read as a choice.
    if any(c is not None and c != c for c in choices):
        raise ValueError("choices contains NaN; mark a trial without a choice with None")


def _check_richer_sides(
    choices: Sequence[Hashable | None], richer_sides: Sequence[Hashable]
) -> None:
    if len(choices) != len(richer_sides):
        raise ValueError(
            "choices and richer_sides must have the same length "
            f"(got {len(choices)} and {len(richer_sides)})"
        )
    if any(s is None or s != s for s in richer_sides):
        raise ValueError("richer_sides must name an alternative on every trial")
    sides = set(richer_sides)
    chosen = {c for c in choices if c is not None}
    if len(sides) > 1 and chosen and not chosen & sides:
        raise ValueError(
            "choices and richer_sides share no labels "
            f"(got {sorted(map(str, chosen))} and {sorted(map(str, sides))})"
        )


def _phase_starts(richer_sides: Sequence[Hashable]) -> list[int]:
    return [i for i in range(len(richer_sides)) if i == 0 or richer_sides[i] != richer_sides[i - 1]]


def analyze_reversals(
    choices: Sequence[Hashable | None],
    richer_sides: Sequence[Hashable],
) -> ReversalMetrics:
    """Count reversals and the errors of each phase between them.

    Parameters
    ----------
    choices : sequence of Hashable or None
        Chosen alternative per trial, ``None`` for an omission.
    richer_sides : sequence of Hashable
        Alternative with the higher probability of reinforcement on each
        trial, omissions included, in the same labels as ``choices``. A change
        from one trial to the next is a reversal.

    Returns
    -------
    ReversalMetrics

    Raises
    ------
    ValueError
        On empty input, a length mismatch, NaN, a trial without a richer
        alternative, or labels of ``choices`` that never occur in
        ``richer_sides`` although it names several alternatives.
    """
    _check_choices(choices)
    _check_richer_sides(choices, richer_sides)

    starts = _phase_starts(richer_sides)
    ends = [*starts[1:], len(choices)]
    phases: list[ReversalPhase] = []
    for k, (start, end) in enumerate(zip(starts, ends, strict=True)):
        side = richer_sides[start]
        made = [c for c in choices[start:end] if c is not None]
        n_correct = sum(1 for c in made if c == side)
        n_errors = len(made) - n_correct
        perseverative: int | None = None
        if k > 0:
            perseverative = next((i for i, c in enumerate(made) if c == side), len(made))
        phases.append(
            ReversalPhase(
                richer_side=side,
                first_trial=start,
                completed=k < len(starts) - 1,
                n_correct=n_correct,
                n_errors=n_errors,
                n_omissions=end - start - len(made),
                perseverative_errors=perseverative,
                reacquisition_errors=None if perseverative is None else n_errors - perseverative,
            )
        )

    n_trials = len(choices)
    n_omissions = sum(p.n_omissions for p in phases)
    n_reversals = len(phases) - 1
    n_completed = n_trials - n_omissions
    return ReversalMetrics(
        n_trials=n_trials,
        n_omissions=n_omissions,
        n_reversals=n_reversals,
        reversals_per_100_trials=100.0 * n_reversals / n_completed if n_completed else None,
        phases=tuple(phases),
    )


def analyze_win_stay_lose_shift(
    choices: Sequence[Hashable | None],
    reinforced: Sequence[bool],
    richer_sides: Sequence[Hashable] | None = None,
    *,
    previous_choice: PreviousChoice = "all",
    no_next_choice: NoNextChoice = "count",
    across_reversals: bool = True,
) -> WinStayLoseShift:
    """Compute win-stay and lose-shift from consecutive trials.

    Win-stay is the number of reinforced choices followed by the same choice,
    divided by the number of reinforced choices. Lose-shift is the number of
    non-reinforced choices followed by a different choice, divided by the
    number of non-reinforced choices (Bari et al., 2010; Dalton et al., 2016;
    Verharen et al., 2020).

    Parameters
    ----------
    choices : sequence of Hashable or None
        Chosen alternative per trial, ``None`` for an omission. An omission is
        never a win or a loss itself.
    reinforced : sequence of bool
        Whether the choice of each trial was reinforced; False on omissions.
    richer_sides : sequence of Hashable, optional
        As in :func:`analyze_reversals`. Required when ``previous_choice`` is
        not ``"all"`` or ``across_reversals`` is False.
    previous_choice : {"all", "correct", "incorrect"}
        Which choices to take as the first trial of a pair. Bari et al. (2010)
        report all choices and correct ones; Dalton et al. (2016) report
        correct and incorrect ones separately.
    no_next_choice : {"count", "drop", "skip"}
        What to do with a choice whose next trial is an omission, or that is
        the last of the session. ``"count"`` keeps it in the denominator, as
        neither stay nor shift. ``"drop"`` leaves it out. ``"skip"`` compares
        it with the next choice after the omissions, and leaves it out if there
        is none.
    across_reversals : bool
        False leaves out pairs with a reversal between the two trials.

    Returns
    -------
    WinStayLoseShift

    Raises
    ------
    ValueError
        On empty input, a length mismatch, NaN, a reinforced omission, an
        unknown option, a missing ``richer_sides``, or the label mismatch
        described in :func:`analyze_reversals`.
    """
    if previous_choice not in ("all", "correct", "incorrect"):
        raise ValueError(
            f"previous_choice must be 'all', 'correct' or 'incorrect', got {previous_choice!r}"
        )
    if no_next_choice not in ("count", "drop", "skip"):
        raise ValueError(
            f"no_next_choice must be 'count', 'drop' or 'skip', got {no_next_choice!r}"
        )
    _check_choices(choices)
    if len(choices) != len(reinforced):
        raise ValueError(
            "choices and reinforced must have the same length "
            f"(got {len(choices)} and {len(reinforced)})"
        )
    if any(r not in (0, 1) for r in reinforced):
        raise ValueError("reinforced must contain only True and False")
    if any(c is None and r for c, r in zip(choices, reinforced, strict=True)):
        raise ValueError("an omission cannot be reinforced")

    phase_of = [0] * len(choices)
    if richer_sides is not None:
        _check_richer_sides(choices, richer_sides)
        starts = set(_phase_starts(richer_sides))
        phase = -1
        for i in range(len(choices)):
            phase += i in starts
            phase_of[i] = phase
    elif previous_choice != "all" or not across_reversals:
        raise ValueError(
            "richer_sides is required for previous_choice other than 'all' "
            "and for across_reversals=False"
        )

    n_win = n_win_stay = n_lose = n_lose_shift = 0
    for i, choice in enumerate(choices):
        if choice is None:
            continue
        if richer_sides is not None and previous_choice != "all":
            correct = choice == richer_sides[i]
            if correct != (previous_choice == "correct"):
                continue

        j = i + 1
        if no_next_choice == "skip":
            while j < len(choices) and choices[j] is None:
                j += 1
        has_next_trial = j < len(choices)
        following = choices[j] if has_next_trial else None
        if following is None and no_next_choice != "count":
            continue
        if has_next_trial and not across_reversals and phase_of[j] != phase_of[i]:
            continue

        if reinforced[i]:
            n_win += 1
            n_win_stay += following is not None and following == choice
        else:
            n_lose += 1
            n_lose_shift += following is not None and following != choice

    return WinStayLoseShift(
        win_stay=n_win_stay / n_win if n_win else None,
        lose_shift=n_lose_shift / n_lose if n_lose else None,
        n_win=n_win,
        n_win_stay=n_win_stay,
        n_lose=n_lose,
        n_lose_shift=n_lose_shift,
    )
