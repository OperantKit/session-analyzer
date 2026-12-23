"""Tests for partial-interval, whole-interval and momentary time-sampling records.

The inputs are made-up streams small enough to score by hand. The published
values are the mean errors of one-zero (partial-interval) sampling in
Brereton, Tuke & Fernandez (2022), Table 1. The streams that reproduce them
are generated here from the conditions the article describes.
"""

from __future__ import annotations

import math
import random

import pytest

from session_analyzer.analytics.discontinuous_recording import (
    IntervalRecord,
    record_intervals,
)

T, F = True, False


def _random_stream(rng: random.Random, observation_time: float) -> list[tuple[float, float]]:
    """Alternate exponential gaps and bouts until the observation ends."""
    mean_bout, mean_gap = rng.choice([(1.0, 5.0), (8.0, 8.0), (30.0, 3.0)])
    events: list[tuple[float, float]] = []
    t = rng.expovariate(1 / mean_gap)
    while t < observation_time:
        end = t + rng.expovariate(1 / mean_bout)
        events.append((t, end))
        t = end + rng.expovariate(1 / mean_gap)
    return events


# --------------------------------------------------------------------------
# Hand-scored streams
# --------------------------------------------------------------------------


@pytest.mark.unit
def test_no_behavior_scores_nothing() -> None:
    r = record_intervals([], 50.0, 10.0)
    assert r.partial == r.whole == r.momentary == (F,) * 5
    assert (r.event_count, r.true_proportion) == (0, 0.0)
    assert (r.partial_proportion, r.whole_proportion, r.momentary_proportion) == (0, 0, 0)
    assert r.error("partial") == 0.0
    assert r.relative_error("partial") is None


@pytest.mark.unit
def test_behavior_throughout_scores_every_interval() -> None:
    r = record_intervals([(0.0, 50.0)], 50.0, 10.0)
    assert r.partial == r.whole == r.momentary == (T,) * 5
    assert (r.event_count, r.true_proportion) == (1, 1.0)
    assert [r.error(m) for m in ("partial", "whole", "momentary")] == [0.0, 0.0, 0.0]


@pytest.mark.unit
def test_many_short_events() -> None:
    # One second in each interval; only the one ending at 30 meets a sample time.
    r = record_intervals([(2, 3), (12, 13), (29, 30), (34, 35), (47, 48)], 50, 10)
    assert r.partial == (T, T, T, T, T)
    assert r.whole == (F, F, F, F, F)
    assert r.momentary == (F, F, T, F, F)
    assert r.event_count == 5
    assert r.true_proportion == pytest.approx(0.1)
    assert r.error("partial") == pytest.approx(0.9)
    assert r.error("whole") == pytest.approx(-0.1)
    assert r.error("momentary") == pytest.approx(0.1)
    assert r.relative_error("partial") == pytest.approx(9.0)


@pytest.mark.unit
def test_few_long_events() -> None:
    # 5-25 covers interval 2; 38-50 covers interval 5.
    r = record_intervals([(5, 25), (38, 50)], 50, 10)
    assert r.partial == (T, T, T, T, T)
    assert r.whole == (F, T, F, F, T)
    assert r.momentary == (T, T, F, T, T)
    assert r.true_proportion == pytest.approx(0.64)
    assert (r.partial_proportion, r.whole_proportion, r.momentary_proportion) == (1.0, 0.4, 0.8)
    assert r.error("partial") == pytest.approx(0.36)
    assert r.error("whole") == pytest.approx(-0.24)
    assert r.error("momentary") == pytest.approx(0.16)
    assert r.relative_error("whole") == pytest.approx(-0.375)


@pytest.mark.unit
def test_count_error_reads_scored_intervals_as_a_count() -> None:
    # Six events in two intervals.
    events = [(1, 2), (3, 4), (5, 6), (11, 12), (13, 14), (15, 16)]
    r = record_intervals(events, 50, 10)
    assert r.event_count == 6
    assert r.count_error("partial") == 2 - 6
    assert r.count_error("whole") == r.count_error("momentary") == -6


# --------------------------------------------------------------------------
# Interval edges
# --------------------------------------------------------------------------


@pytest.mark.unit
def test_event_filling_exactly_one_interval_stays_in_it() -> None:
    r = record_intervals([(10, 20)], 40, 10)
    assert r.partial == r.whole == r.momentary == (F, T, F, F)


@pytest.mark.unit
def test_event_starting_at_a_sample_time_is_not_yet_present() -> None:
    r = record_intervals([(10, 13)], 30, 10)
    assert r.partial == (F, T, F)
    assert r.momentary == (F, F, F)


@pytest.mark.unit
def test_touching_events_fill_an_interval_together() -> None:
    r = record_intervals([(10, 14), (14, 20)], 30, 10)
    assert r.whole == (F, T, F)
    assert r.event_count == 2


@pytest.mark.unit
def test_order_of_events_does_not_matter() -> None:
    events = [(38, 50), (14, 20), (5, 14)]
    assert record_intervals(iter(events), 50, 10) == record_intervals(sorted(events), 50, 10)


@pytest.mark.unit
def test_event_running_past_the_end_is_cut_there() -> None:
    cut, exact = (record_intervals([(25, end)], 30, 10) for end in (90, 30))
    assert cut == exact
    assert cut.momentary == (F, F, T)
    assert cut.true_proportion == pytest.approx(5 / 30)


@pytest.mark.unit
def test_event_beginning_at_the_end_is_cut_to_an_instant() -> None:
    assert record_intervals([(30, 40)], 30, 10) == record_intervals([(30, 30)], 30, 10)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("time", "partial"),
    [(0, (T, F, F)), (4, (T, F, F)), (10, (F, T, F)), (30, (F, F, T))],
)
def test_instantaneous_response(time: float, partial: tuple[bool, ...]) -> None:
    r = record_intervals([(time, time)], 30, 10)
    assert r.partial == partial
    assert r.whole == r.momentary == (F, F, F)
    assert (r.event_count, r.true_proportion) == (1, 0.0)


@pytest.mark.unit
def test_instantaneous_response_at_the_offset_of_an_event_keeps_its_interval() -> None:
    r = record_intervals([(5, 10), (10, 10)], 30, 10)
    assert r.partial == (T, T, F)
    assert r.momentary == (T, F, F)


@pytest.mark.unit
def test_edges_are_not_moved_by_floating_point() -> None:
    # 3 * 0.1 > 0.3 and 0.1 + 0.2 > 0.3 in binary floating point.
    r = record_intervals([(0.0, 0.1 + 0.2), (0.3, 0.6)], 0.9, 0.1)
    assert r.partial == r.whole == r.momentary == (T,) * 6 + (F,) * 3
    r = record_intervals([(0.3, 0.6)], 0.9, 0.1)
    assert r.partial == r.whole == r.momentary == (F,) * 3 + (T,) * 3 + (F,) * 3


@pytest.mark.unit
def test_touching_is_not_broken_by_floating_point() -> None:
    # Both events touch at 0.3, away from an interval edge.
    late, early = 0.1 + 0.2, 0.3
    for first_end, second_start in [(late, early), (early, late)]:
        r = record_intervals([(0.0, first_end), (second_start, 1.0)], 2, 1)
        assert r.whole == (T, F)
        assert r.event_count == 2


@pytest.mark.unit
@pytest.mark.parametrize("time", [0.3, 0.1 + 0.2])
def test_instantaneous_response_at_the_onset_of_an_event(time: float) -> None:
    r = record_intervals([(0.3, 0.7), (time, time)], 2, 1)
    assert r.partial == (T, F)
    assert r.event_count == 2


# --------------------------------------------------------------------------
# Relations that follow from the definitions
# --------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize("seed", range(50))
def test_whole_implies_momentary_implies_partial(seed: int) -> None:
    rng = random.Random(seed)
    length = rng.choice([1.0, 7.5, 20.0])
    r = record_intervals(_random_stream(rng, 300.0), 300.0, length)
    assert len(r.partial) == len(r.whole) == len(r.momentary) == 300 / length
    for p, w, m in zip(r.partial, r.whole, r.momentary, strict=True):
        assert w <= m <= p
    assert r.whole_proportion <= r.true_proportion + 1e-12
    assert r.true_proportion <= r.partial_proportion + 1e-12


@pytest.mark.unit
@pytest.mark.parametrize("seed", range(20))
def test_equals_scoring_second_by_second(seed: int) -> None:
    # Whole-second events: score each interval from the list of its seconds.
    rng = random.Random(seed)
    cuts = sorted(rng.sample(range(121), 20))
    events = list(zip(cuts[::2], cuts[1::2], strict=True))
    on = [any(s <= t < e for s, e in events) for t in range(120)]
    blocks = [on[i : i + 5] for i in range(0, 120, 5)]
    r = record_intervals(events, 120, 5)
    assert r.partial == tuple(any(b) for b in blocks)
    assert r.whole == tuple(all(b) for b in blocks)
    assert r.momentary == tuple(b[-1] for b in blocks)
    assert r.true_proportion == pytest.approx(sum(on) / 120)


# --------------------------------------------------------------------------
# Published values
# --------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.reference(
    module="discontinuous_recording",
    verdict="published",
    source="Brereton, Tuke & Fernandez (2022), Table 1, one-zero sampling, 5 s and 50 s intervals",
)
@pytest.mark.parametrize(
    ("block", "interval", "mean_error"),
    [
        (3, 5, 0.667),
        (3, 50, 0.667),
        (30, 5, 0.133),
        (30, 50, 0.967),
        (300, 5, 0.013),
        (300, 50, 0.163),
    ],
)
def test_partial_interval_error_equals_brereton_table_1(
    block: int, interval: int, mean_error: float
) -> None:
    # One hour; a 1-s event at a random second of every `block` seconds. The
    # error does not depend on where in its block each event falls. The 500-s
    # column is left out: 3600 s is not a whole number of 500-s intervals.
    for seed in range(5):
        rng = random.Random(seed)
        onsets = [start + rng.randrange(block) for start in range(0, 3600, block)]
        r = record_intervals([(s, s + 1) for s in onsets], 3600, interval)
        assert r.error("partial") == pytest.approx(mean_error, abs=0.001)


# --------------------------------------------------------------------------
# Inputs that are refused
# --------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize(
    ("events", "message"),
    [
        ([(5, 4)], "offset"),
        ([(-1, 4)], "onset"),
        ([(31, 32)], "onset"),
        ([(0, 10), (9, 12)], "overlap"),
        ([(0, 10), (5, 5)], "overlap"),
        ([(25, 90), (30, 40)], "overlap"),
        ([(3, 7), (3, 3), (5, 6)], "overlap"),
        ([(0.3, 7), (0.1 + 0.2, 0.1 + 0.2), (5, 6)], "overlap"),
        ([(math.nan, 4)], "finite"),
        ([(0, math.inf)], "finite"),
    ],
)
def test_bad_events_raise(events: list[tuple[float, float]], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        record_intervals(events, 30, 10)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("observation_time", "interval_length"),
    [(0, 10), (-30, 10), (30, 0), (30, -10), (math.inf, 10), (30, math.nan)],
)
def test_bad_durations_raise(observation_time: float, interval_length: float) -> None:
    with pytest.raises(ValueError, match="positive and finite"):
        record_intervals([], observation_time, interval_length)


@pytest.mark.unit
@pytest.mark.parametrize(("observation_time", "interval_length"), [(35, 10), (5, 10), (1e-12, 10)])
def test_partial_last_interval_raises(observation_time: float, interval_length: float) -> None:
    with pytest.raises(ValueError, match="whole number of intervals"):
        record_intervals([], observation_time, interval_length)


@pytest.mark.unit
def test_unknown_method_raises() -> None:
    r: IntervalRecord = record_intervals([(1, 2)], 30, 10)
    for measure in (r.error, r.relative_error, r.count_error):
        with pytest.raises(ValueError, match="method"):
            measure("pir")  # type: ignore[arg-type]
