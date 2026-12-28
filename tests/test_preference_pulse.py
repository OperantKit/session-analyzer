"""Tests for the preference-pulse analysis (log P/N response ratio by
position or time since a reinforcer).

The generators below plant a known structure and check that the
analysis recovers it:

- an organism that picks a side independently on every response, at a
  constant preference, gives a flat pulse;
- an organism whose first ``n`` responses after a reinforcer go to the
  just-reinforced side with a planted log ratio gives that log ratio for
  exactly ``n`` positions and 0 afterwards;
- an organism that stays on a side (rare switches) but is not affected
  by reinforcers still gives a pulse -- the visit-structure artifact
  described by McLean et al. (2014) -- and the same computation started
  from non-reinforced responses removes it.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from session_analyzer.analytics.preference_pulse import (
    PreferencePulse,
    compute_preference_pulse,
    preference_pulse_from_records,
)

N_RESPONSES = 20_000
P_REINFORCE = 0.05
IRT = 0.5


def _flip(side: str) -> str:
    return "R" if side == "L" else "L"


def _independent(p_left: float, seed: int):
    """Every response picks L with ``p_left``; reinforcers ignore history."""
    rng = np.random.default_rng(seed)
    sides = ["L" if u < p_left else "R" for u in rng.random(N_RESPONSES)]
    times = [i * IRT for i in range(N_RESPONSES)]
    rf_sides, rf_times = [], []
    for s, t, u in zip(sides, times, rng.random(N_RESPONSES), strict=True):
        if u < P_REINFORCE:
            rf_sides.append(s)
            rf_times.append(t)
    return sides, times, rf_sides, rf_times


def _pulsed(length: int, magnitude: float, seed: int):
    """The first ``length`` responses after a reinforcer go to the
    just-reinforced side with log10(P/N) = ``magnitude``; otherwise
    indifferent."""
    rng = np.random.default_rng(seed)
    p_stay = 10**magnitude / (1 + 10**magnitude)
    sides, times, rf_sides, rf_times = [], [], [], []
    remaining = 0
    last_rf = "L"
    for i in range(N_RESPONSES):
        t = i * IRT
        if remaining > 0:
            s = last_rf if rng.random() < p_stay else _flip(last_rf)
            remaining -= 1
        else:
            s = "L" if rng.random() < 0.5 else "R"
        sides.append(s)
        times.append(t)
        if rng.random() < P_REINFORCE:
            rf_sides.append(s)
            rf_times.append(t)
            last_rf = s
            remaining = length
    return sides, times, rf_sides, rf_times


def _staying(p_switch: float, seed: int):
    """Switches side with ``p_switch`` per response; reinforcers have no
    local effect."""
    rng = np.random.default_rng(seed)
    side = "L"
    sides, times, rf_sides, rf_times = [], [], [], []
    for i in range(N_RESPONSES):
        if rng.random() < p_switch:
            side = _flip(side)
        t = i * IRT
        sides.append(side)
        times.append(t)
        if rng.random() < P_REINFORCE:
            rf_sides.append(side)
            rf_times.append(t)
    return sides, times, rf_sides, rf_times


def _values(pulse: PreferencePulse, upto: int) -> list[float]:
    by_pos = {p.index: p.log_ratio for p in pulse.points}
    return [by_pos[k] for k in range(1, upto + 1)]


# (a) constant preference, responses independent of reinforcers -> flat


@pytest.mark.parametrize("p_left", [0.5, 0.7])
def test_independent_organism_gives_flat_pulse(p_left: float) -> None:
    pulse = compute_preference_pulse(*_independent(p_left, seed=1), max_index=30)
    values = _values(pulse, 30)
    assert all(v is not None for v in values)
    assert max(values) - min(values) < 0.25
    if p_left == 0.5:
        assert all(abs(v) < 0.12 for v in values)


# (b) planted pulse: magnitude and length come back


@pytest.mark.parametrize(("length", "magnitude"), [(5, 0.6), (12, 0.3)])
def test_planted_pulse_is_recovered(length: int, magnitude: float) -> None:
    pulse = compute_preference_pulse(
        *_pulsed(length, magnitude, seed=2), max_index=length + 15
    )
    values = _values(pulse, length + 15)
    inside, outside = values[:length], values[length:]
    assert np.mean(inside) == pytest.approx(magnitude, abs=0.06)
    assert all(abs(v - magnitude) < 0.15 for v in inside)
    assert all(abs(v) < 0.12 for v in outside)
    # Recovered length: last position whose value exceeds half the magnitude.
    recovered = max(k for k, v in enumerate(values, start=1) if v > magnitude / 2)
    assert recovered == length


# Visit-structure artifact and the non-reinforced-response control


def test_staying_organism_gives_artifactual_pulse_removed_by_control() -> None:
    sides, times, rf_sides, rf_times = _staying(p_switch=0.1, seed=3)
    pulse = compute_preference_pulse(sides, times, rf_sides, rf_times, max_index=30)
    values = _values(pulse, 30)
    # Same side as the reinforcer on the next response with p ~ 0.9.
    assert values[0] == pytest.approx(math.log10(0.9 / 0.1), abs=0.12)
    assert abs(values[-1]) < 0.12

    # Control: start the same computation from non-reinforced responses.
    rf_set = set(rf_times)
    ctrl_sides = [s for s, t in zip(sides, times, strict=True) if t not in rf_set][::20]
    ctrl_times = [t for t in times if t not in rf_set][::20]
    control = compute_preference_pulse(
        sides, times, ctrl_sides, ctrl_times, max_index=30, stop_times=rf_times
    )
    residual = [a - b for a, b in zip(values, _values(control, 30), strict=True)]
    assert all(abs(r) < 0.15 for r in residual)


# Processing constants from the sources


@pytest.mark.reference(
    module="preference_pulse",
    verdict="definition",
    source="Krägeloh, Davison, & Elliffe (2005)",
)
def test_response_index_drops_positions_with_fewer_than_40_responses() -> None:
    # Two reinforcers, 3 responses after each -> only 2 responses per position.
    pulse = compute_preference_pulse(
        ["L", "L", "L", "L", "L", "L", "L", "L"],
        [0, 1, 2, 3, 4, 5, 6, 7],
        ["L", "L"],
        [0, 4],
    )
    assert pulse.min_count == 40
    assert all(p.log_ratio is None for p in pulse.points)
    assert pulse.points[0].n_p == 2 and pulse.points[0].n_n == 0


@pytest.mark.reference(
    module="preference_pulse",
    verdict="definition",
    source="Krägeloh, Davison, & Elliffe (2005)",
)
def test_window_ends_with_the_response_that_produces_the_next_reinforcer() -> None:
    # L reinforcer at t=0; L L L; the R response at t=4 produces an R
    # reinforcer; then R R R.
    sides = ["L", "L", "L", "L", "R", "R", "R", "R"]
    times = [0, 1, 2, 3, 4, 5, 6, 7]
    pulse = compute_preference_pulse(
        sides, times, ["L", "R"], [0, 4], max_index=5, min_count=1
    )
    counts = [(p.n_p, p.n_n) for p in pulse.points]
    # Positions 1-3: P after both reinforcers. Position 4: only the
    # producing R response after the L reinforcer (N). Position 5: none.
    assert counts == [(2, 0), (2, 0), (2, 0), (0, 1), (0, 0)]
    assert pulse.points[3].log_ratio == pytest.approx(-3.5)
    assert pulse.points[4].log_ratio is None


@pytest.mark.reference(
    module="preference_pulse",
    verdict="definition",
    source="Boutros, Elliffe, & Davison (2011)",
)
def test_exclusive_preference_is_plus_minus_3_5() -> None:
    sides = ["L"] * 50 + ["R"] * 50
    times = list(range(100))
    pulse = compute_preference_pulse(
        sides, times, ["L"], [-1], max_index=1, min_count=1
    )
    assert pulse.points[0].log_ratio == pytest.approx(3.5)
    pulse_n = compute_preference_pulse(
        sides, times, ["R"], [-1], max_index=1, min_count=1
    )
    assert pulse_n.points[0].log_ratio == pytest.approx(-3.5)


@pytest.mark.reference(
    module="preference_pulse",
    verdict="definition",
    source="Boutros, Elliffe, & Davison (2011)",
)
def test_time_index_uses_2s_bins_and_20_response_floor() -> None:
    sides, times, rf_sides, rf_times = _pulsed(length=8, magnitude=0.6, seed=4)
    pulse = compute_preference_pulse(
        sides, times, rf_sides, rf_times, index="time", max_index=10
    )
    assert pulse.index_kind == "time"
    assert pulse.bin_sec == 2.0
    assert pulse.min_count == 20
    by_bin = {p.index: p for p in pulse.points}
    # Responses at 0.5 s spacing: responses 1-3 after the reinforcer fall
    # in bin 0 ([0, 2) s), 4-7 in bin 1, and from response 9 on preference
    # is indifferent.
    assert by_bin[0].log_ratio == pytest.approx(0.6, abs=0.1)
    assert by_bin[1].log_ratio == pytest.approx(0.6, abs=0.1)
    assert abs(by_bin[4].log_ratio) < 0.12


def test_reinforcer_side_filter_separates_left_and_right() -> None:
    sides, times, rf_sides, rf_times = _pulsed(length=5, magnitude=0.6, seed=5)
    left = compute_preference_pulse(
        sides, times, rf_sides, rf_times, max_index=5, reinforcer_side="L"
    )
    assert left.n_events == rf_sides.count("L")


def test_from_records_reads_okl_operandum() -> None:
    sides, times, rf_sides, rf_times = _pulsed(length=5, magnitude=0.6, seed=6)
    index = {"L": 0, "R": 1}
    records: list[dict] = [{"type": "session_start", "timestamp": 0.0}]
    rf = iter(zip(rf_sides, rf_times, strict=True))
    nxt = next(rf, None)
    for s, t in zip(sides, times, strict=True):
        records.append({"type": "response", "timestamp": t, "operandum": index[s]})
        if nxt is not None and nxt[1] == t:
            records.append(
                {"type": "reinforcer_start", "timestamp": t, "operandum": index[nxt[0]]}
            )
            nxt = next(rf, None)
    direct = compute_preference_pulse(sides, times, rf_sides, rf_times, max_index=10)
    via_records = preference_pulse_from_records(records, max_index=10)
    assert [p.log_ratio for p in via_records.points] == pytest.approx(
        [p.log_ratio for p in direct.points]
    )


def test_rejects_length_mismatch() -> None:
    with pytest.raises(ValueError):
        compute_preference_pulse(["L"], [0.0, 1.0], [], [])
