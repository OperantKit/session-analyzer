"""Choose which part of an OKL v1 log an analysis counts over.

A log may hold habituation before the session and a period after it, whose
responses are ordinary ``response`` lines. By default only the stretches in
which a schedule was in effect are used. Where a stretch starts and ends is
decided by :func:`session_recorder.schedule_sections` and
:func:`session_recorder.phase_sections`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from session_recorder import (
    EVENT_TYPE_STATE_CHANGE,
    ParsedRecord,
    SessionLog,
    iter_records,
    phase_sections,
    read_log,
    schedule_sections,
)

_PHASE_TYPES = ("phase_enter", "phase_exit")


class PhaseSelectionError(ValueError):
    """The requested phase is not in the log, or its sections overlap."""


@dataclass(frozen=True)
class LogSection:
    """A stretch of a log, with its times as recorded in the log.

    ``end`` is the time of the last record when the log does not say when
    the stretch ended.
    """

    start: float
    end: float
    records: list[ParsedRecord]


def select_sections(
    path: str | Path, *, phase: str | None = None, whole_log: bool = False
) -> list[LogSection]:
    """Return the sections of the log at ``path`` to analyze, in file order.

    - By default, the stretches in which a schedule was in effect; the whole
      log if it has no ``state_change`` line, and so does not say.
    - With ``phase``, each phase of that label, whether or not a schedule was
      in effect.
    - With ``whole_log``, everything from the first to the last record.

    A log without records gives an empty list, as does one that records
    ``state_change`` but no start of a schedule.
    """
    if phase is not None and whole_log:
        raise ValueError("phase and whole_log cannot be combined")
    if phase is not None:
        return _phases(read_log(path, on_unknown="warn"), phase)
    records = list(iter_records(path, on_unknown="warn"))
    # Without a ``state_change`` line the log does not say when a schedule was
    # in effect. ``read_log`` is not called on it: it rejects response lines
    # without an ``id``, which such logs could always have.
    if whole_log or not any(r.type == EVENT_TYPE_STATE_CHANGE for r in records):
        return _whole(records)
    return _schedules(records, read_log(path, on_unknown="skip"))


def place_end_to_end(sections: Sequence[LogSection]) -> list[tuple[LogSection, float]]:
    """Pair each section with what to subtract from its times.

    After the subtraction the first section starts at 0 and each later one
    where the previous one ended, so the time between sections takes no room.
    """
    placed: list[tuple[LogSection, float]] = []
    elapsed = 0.0
    for section in sections:
        placed.append((section, section.start - elapsed))
        elapsed += section.end - section.start
    return placed


def _whole(records: list[ParsedRecord]) -> list[LogSection]:
    if not records:
        return []
    times = [float(r.timestamp) for r in records]
    return [LogSection(times[0], max(times), records)]


def _phases(log: SessionLog, label: str) -> list[LogSection]:
    phases = phase_sections(log)
    found = [p for p in phases if p.label == label]
    if not found:
        labels = ", ".join(dict.fromkeys(p.label for p in phases))
        known = f"found: {labels}" if labels else "the log has no phases"
        raise PhaseSelectionError(f"no phase {label!r} ({known})")
    # Overlapping sections would count the records they share twice.
    depth = 0
    for marker in log.phase_markers:
        if marker.label != label:
            continue
        depth = depth + 1 if marker.kind == "enter" else max(depth - 1, 0)
        if depth > 1:
            raise PhaseSelectionError(f"phase {label!r} is entered again before it ends")
    return [
        LogSection(p.start_time, _end(p.end_time, p.start_time, p.raw_records), p.raw_records)
        for p in found
    ]


def _schedules(records: list[ParsedRecord], log: SessionLog) -> list[LogSection]:
    # ``raw_records`` leaves out the phase lines; take each stretch from the
    # full record sequence, so that a phase entered during the schedule can
    # still serve as a reference event.
    position = [i for i, r in enumerate(records) if r.type not in _PHASE_TYPES]
    index = {id(r): i for i, r in enumerate(log.raw_records)}
    out: list[LogSection] = []
    for s in schedule_sections(log):
        assert s.start_time is not None  # the log has state_change lines
        first = position[index[id(s.raw_records[0])]]
        last = position[index[id(s.raw_records[-1])]]
        stretch = records[first:] if s.end_time is None else records[first : last + 1]
        out.append(LogSection(s.start_time, _end(s.end_time, s.start_time, stretch), stretch))
    return out


def _end(end: float | None, start: float, records: Sequence[ParsedRecord]) -> float:
    if end is not None:
        return end
    return max((float(r.timestamp) for r in records), default=start)
