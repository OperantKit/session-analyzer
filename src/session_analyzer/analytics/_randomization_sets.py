"""Sets of admissible assignments for the tests in :mod:`.randomization_test`.

A set can list all its assignments or draw from them uniformly. Each is an
array with one assignment per row. A row holds

- phase designs: the 0-based indices at which a new phase begins;
- alternating designs: for each session, whether it is under B;
- multiple baselines: for each series, the 0-based index at which B begins.
"""

from __future__ import annotations

import math
import operator
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import combinations, groupby, permutations, product
from typing import Any, Protocol

import numpy as np
import numpy.typing as npt

_Ints = npt.NDArray[np.int64]
_Bools = npt.NDArray[np.bool_]


class _Scheme(Protocol):
    @property
    def name(self) -> str: ...
    @property
    def size(self) -> int: ...
    def all(self) -> npt.NDArray[Any]: ...
    def draw(self, k: int, rng: np.random.Generator) -> npt.NDArray[Any]:
        """``k`` assignments, uniformly and with replacement."""


@dataclass(frozen=True)
class _MinLength:
    """Every phase has at least ``shortest`` sessions.

    The assignments correspond one to one to the ways of choosing
    ``n_changes`` out of ``slots`` positions: taking ``shortest - 1`` sessions
    out of every phase leaves phases of at least one session.
    """

    n_changes: int
    shortest: int
    slots: int
    name: str = "min_phase_length"

    @classmethod
    def checked(cls, min_phase_length: Any, changes: tuple[int, ...], n: int) -> _MinLength:
        shortest = _as_int(min_phase_length, "min_phase_length", 1)
        lengths = [j - i for i, j in zip((0, *changes), (*changes, n), strict=True)]
        if min(lengths) < shortest:
            raise ValueError(
                f"the observed phases have {lengths} sessions; one is shorter than "
                f"min_phase_length={shortest}, so the design was not drawn from this set"
            )
        phases = len(lengths)
        return cls(len(changes), shortest, n - phases * shortest + phases - 1)

    @property
    def size(self) -> int:
        return math.comb(self.slots, self.n_changes)

    def _changes(self, chosen: _Ints) -> _Ints:
        order = np.arange(self.n_changes, dtype=np.int64)
        return chosen - order + (order + 1) * self.shortest

    def all(self) -> _Ints:
        chosen = np.array(list(combinations(range(self.slots), self.n_changes)), dtype=np.int64)
        return self._changes(chosen)

    def draw(self, k: int, rng: np.random.Generator) -> _Ints:
        chosen = np.array(
            [rng.choice(self.slots, self.n_changes, replace=False) for _ in range(k)],
            dtype=np.int64,
        )
        return self._changes(np.sort(chosen, axis=1))


@dataclass(frozen=True)
class _StartPoints:
    """B begins at one of the listed sessions."""

    starts: tuple[int, ...]
    name: str = "start_points"

    @classmethod
    def checked(cls, start_points: Sequence[int], changes: tuple[int, ...], n: int) -> _StartPoints:
        if len(changes) != 1:
            raise ValueError(
                f"start_points needs a design with two phases (AB), got {len(changes) + 1} phases"
            )
        return cls(_start_indices(start_points, changes[0], n))

    @property
    def size(self) -> int:
        return len(self.starts)

    def all(self) -> _Ints:
        return np.array(self.starts, dtype=np.int64)[:, None]

    def draw(self, k: int, rng: np.random.Generator) -> _Ints:
        return rng.choice(np.array(self.starts, dtype=np.int64), size=k)[:, None]


@dataclass(frozen=True)
class _Complete:
    """Every order of the observed conditions."""

    observed: tuple[bool, ...]
    name: str = "complete"

    @property
    def size(self) -> int:
        return math.comb(len(self.observed), sum(self.observed))

    def all(self) -> _Bools:
        n = len(self.observed)
        chosen = np.array(list(combinations(range(n), sum(self.observed))), dtype=np.int64)
        rows = np.zeros((len(chosen), n), dtype=np.bool_)
        np.put_along_axis(rows, chosen, True, axis=1)
        return rows

    def draw(self, k: int, rng: np.random.Generator) -> _Bools:
        return rng.permuted(np.tile(np.array(self.observed), (k, 1)), axis=1)


@dataclass(frozen=True)
class _Blocks:
    """One session of each condition in every pair of sessions."""

    pairs: int
    name: str = "blocks"

    @classmethod
    def checked(cls, is_b: _Bools) -> _Blocks:
        if len(is_b) % 2:
            raise ValueError(f"blocks need an even number of sessions, got {len(is_b)}")
        same = np.flatnonzero(is_b[::2] == is_b[1::2])
        if len(same):
            first = 2 * int(same[0]) + 1
            raise ValueError(
                f"sessions {first} and {first + 1} are a pair under the same condition, so "
                "the sequence was not drawn in blocks"
            )
        return cls(len(is_b) // 2)

    @property
    def size(self) -> int:
        return int(2**self.pairs)

    def all(self) -> _Bools:
        return self._sequences(np.arange(self.size)[:, None] >> np.arange(self.pairs) & 1 == 1)

    def draw(self, k: int, rng: np.random.Generator) -> _Bools:
        return self._sequences(rng.integers(0, 2, (k, self.pairs)) == 1)

    @staticmethod
    def _sequences(b_first: _Bools) -> _Bools:
        return np.stack([b_first, ~b_first], axis=2).reshape(len(b_first), -1)


@dataclass(frozen=True)
class _Restricted:
    """At most ``longest`` sessions in a row under the same condition.

    A sequence is built run by run. ``counts[c][i][j]`` is the number of ways
    to place ``i`` remaining A and ``j`` remaining B sessions when the next run
    is of condition ``c`` (0 = A, 1 = B). The counts number the sequences from 0
    to ``size - 1``, and a draw picks a number.
    """

    longest: int
    n_a: int
    n_b: int
    counts: tuple[list[list[int]], list[list[int]]]
    name: str = "restricted"

    @classmethod
    def checked(cls, max_consecutive: Any, is_b: _Bools) -> _Restricted:
        longest = _as_int(max_consecutive, "max_consecutive", 1)
        observed = max(len(list(group)) for _, group in groupby(is_b.tolist()))
        if observed > longest:
            raise ValueError(
                f"the sequence has {observed} sessions in a row under one condition, more than "
                f"max_consecutive={longest}, so it was not drawn from this set"
            )
        n_b = int(is_b.sum())
        n_a = len(is_b) - n_b
        a_next = [[int(i == j == 0) for j in range(n_b + 1)] for i in range(n_a + 1)]
        b_next = [row.copy() for row in a_next]
        for i in range(n_a + 1):
            for j in range(n_b + 1):
                if i or j:
                    a_next[i][j] = sum(b_next[i - k][j] for k in range(1, min(longest, i) + 1))
                    b_next[i][j] = sum(a_next[i][j - k] for k in range(1, min(longest, j) + 1))
        return cls(longest, n_a, n_b, (a_next, b_next))

    @property
    def size(self) -> int:
        return self.counts[0][self.n_a][self.n_b] + self.counts[1][self.n_a][self.n_b]

    def _runs(self, condition: int, i: int, j: int) -> list[tuple[int, int, int, int]]:
        """(run length, A left, B left, ways to finish) for a run of ``condition``."""
        runs = []
        for k in range(1, min(self.longest, j if condition else i) + 1):
            left = (i, j - k) if condition else (i - k, j)
            ways = self.counts[1 - condition][left[0]][left[1]]
            if ways:
                runs.append((k, *left, ways))
        return runs

    def all(self) -> _Bools:
        rows: list[list[bool]] = []
        unfinished: list[tuple[list[bool], int, int, int]] = [
            ([], c, self.n_a, self.n_b) for c in (0, 1)
        ]
        while unfinished:
            row, condition, i, j = unfinished.pop()
            if not (i or j):
                rows.append(row)
                continue
            for k, left_a, left_b, _ in self._runs(condition, i, j):
                longer = row + [condition == 1] * k
                unfinished.append((longer, 1 - condition, left_a, left_b))
        return np.array(rows, dtype=np.bool_)

    def draw(self, k: int, rng: np.random.Generator) -> _Bools:
        return np.array([self._draw_one(rng) for _ in range(k)], dtype=np.bool_)

    def _draw_one(self, rng: np.random.Generator) -> list[bool]:
        # One integer below ``size`` names a sequence. The 16 extra bytes keep
        # the remainder uniform to one part in 2 ** 128.
        n_bytes = self.size.bit_length() // 8 + 16
        rank = int.from_bytes(rng.bytes(n_bytes), "big") % self.size
        i, j = self.n_a, self.n_b
        condition = 0
        if rank >= self.counts[0][i][j]:
            rank -= self.counts[0][i][j]
            condition = 1
        row: list[bool] = []
        while i or j:
            following = self.counts[1 - condition]
            for k in range(1, self.longest + 1):
                left_a, left_b = (i, j - k) if condition else (i - k, j)
                if rank < following[left_a][left_b]:
                    break
                rank -= following[left_a][left_b]
            row += [condition == 1] * k
            i, j, condition = left_a, left_b, 1 - condition
        return row


@dataclass(frozen=True)
class _Tiers:
    """One start from each list; with ``shuffled``, in any order over the series.

    Lists may share a start. An assignment that can be drawn in several ways is
    then listed that many times, which gives it its probability in the draw.
    """

    name: str
    starts: tuple[tuple[int, ...], ...]
    shuffled: bool

    @classmethod
    def checked(
        cls,
        scheme: str,
        start_points: Any,
        changes: list[tuple[int, ...]],
        lengths: list[int],
    ) -> _Tiers:
        if any(len(at) != 1 for at in changes):
            raise ValueError("every series needs two phases (AB)")
        if start_points is None:
            starts = tuple(changes)
        else:
            # A set has no order that could pair its lists with the series.
            ordered = isinstance(start_points, Iterable) and not isinstance(
                start_points, (set, frozenset)
            )
            lists = tuple(start_points) if ordered else ()
            if len(lists) != len(changes):
                raise ValueError("start_points needs one list for each series")
            starts = tuple(
                _start_indices(points, at, n)
                for points, (at,), n in zip(lists, changes, lengths, strict=True)
            )
        shuffled = scheme != "marascuilo_busk"
        if shuffled and len(set(lengths)) > 1:
            raise ValueError(f"{scheme} needs the same number of sessions in every series")
        return cls(scheme, starts, shuffled)

    @property
    def size(self) -> int:
        orders = math.factorial(len(self.starts)) if self.shuffled else 1
        return orders * math.prod(len(points) for points in self.starts)

    def all(self) -> _Ints:
        rows = np.array(list(product(*self.starts)), dtype=np.int64)
        if self.shuffled:
            orders = np.array(list(permutations(range(len(self.starts)))), dtype=np.int64)
            rows = rows[:, orders].reshape(-1, len(self.starts))
        return rows

    def draw(self, k: int, rng: np.random.Generator) -> _Ints:
        columns = [rng.choice(np.array(points, dtype=np.int64), k) for points in self.starts]
        rows = np.stack(columns, axis=1)
        return rng.permuted(rows, axis=1) if self.shuffled else rows


def _start_indices(start_points: Any, observed: int, n: int) -> tuple[int, ...]:
    """0-based start points; checks that B began at one of them."""
    if not isinstance(start_points, Iterable):
        raise ValueError(f"start_points must be a list of sessions, got {start_points!r}")
    points = tuple(_as_int(s, "start_points", 2) for s in start_points)
    if not points or len(set(points)) != len(points) or max(points) > n:
        raise ValueError(f"start_points must be distinct sessions from 2 to {n}")
    if observed + 1 not in points:
        raise ValueError(f"B began at session {observed + 1}, which is not one of start_points")
    return tuple(s - 1 for s in points)


def _as_int(value: Any, name: str, smallest: int) -> int:
    try:
        number = operator.index(value)
    except TypeError:
        number = None
    if number is None or isinstance(value, (bool, np.bool_)) or number < smallest:
        raise ValueError(f"{name} must be an integer of at least {smallest}, got {value!r}")
    return number
