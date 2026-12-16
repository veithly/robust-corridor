"""Exact minimax transport on a finite corridor with bounded displacement errors."""

from collections import deque
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Ride:
    """One action, with inclusive adversarial displacement [lo, hi] and fixed fee."""
    lo: int
    hi: int
    fee: int = 0

    def __post_init__(self):
        if any(type(a) is not int for a in (self.lo, self.hi, self.fee)):
            raise TypeError("ride parameters must be integers")
        if self.lo > self.hi:
            raise ValueError("empty displacement interval")


Row = tuple[int | None, ...]


@dataclass(frozen=True)
class Policy:
    """Cost-to-go, zero-based action index, and one worst next cell for that action."""
    cost: tuple[Row, ...]
    action: tuple[Row, ...]
    worst: tuple[Row, ...]

    def stress_path(self, start: int) -> tuple[int, ...] | None:
        """Replay optimal play against a worst-case disturbance, or None if infeasible."""
        if type(start) is not int or not 0 <= start < len(self.cost[0]):
            raise ValueError("invalid start")
        if self.cost[0][start] is None:
            return None
        path = [start]
        for row in self.worst:
            path.append(row[path[-1]])
        return tuple(path)


def _windows(values: Row, ride: Ride):
    """Yield (origin, maximizing destination) for all fully feasible intervals."""
    width = len(values)
    span = ride.hi - ride.lo + 1
    if span > width:
        return
    best = deque()
    last_block = -1
    for right, value in enumerate(values):
        if value is None:
            last_block = right
            best.clear()
            continue
        left = right - span + 1
        while best and best[0] < left:
            best.popleft()
        # Keep the earlier cell when there are equal maxima.
        while best and values[best[-1]] < value:
            best.pop()
        best.append(right)
        x = right - ride.hi
        if left > last_block and 0 <= x < width:
            yield x, best[0]


def plan(tolls: Iterable[Iterable[int | None]],
         actions: Iterable[Iterable[Ride]]) -> Policy:
    """Solve all starts. A blocked cell or any off-corridor outcome is infeasible.

    Each stage: pay the current toll, choose an action, pay its fee, then observe
    the adversary's destination. The terminal cell's toll is charged as well.
    Ties favor the earliest action and then the lowest maximizing destination.
    """
    rows = tuple(tuple(row) for row in tolls)
    if not rows or not rows[0]:
        raise ValueError("a nonempty corridor is required")
    w = len(rows[0])
    if any(len(row) != w for row in rows):
        raise ValueError("corridor width must be constant")
    if any(v is not None and type(v) is not int for row in rows for v in row):
        raise TypeError("every toll must be an integer or None")
    stages = tuple(tuple(stage) for stage in actions)
    if len(stages) + 1 != len(rows):
        raise ValueError("expected one action list per transition")
    if any(not isinstance(a, Ride) for stage in stages for a in stage):
        raise TypeError("each action must be a Ride")
    costs = [rows[-1]]
    moves, responses = [], []
    for t in range(len(stages) - 1, -1, -1):
        fees, move, reply = [None] * w, [None] * w, [None] * w
        for index, ride in enumerate(stages[t]):
            for x, y in _windows(costs[-1], ride):
                if rows[t][x] is None:
                    continue
                candidate = rows[t][x] + ride.fee + costs[-1][y]
                if fees[x] is None or candidate < fees[x]:
                    fees[x], move[x], reply[x] = candidate, index, y
        costs.append(tuple(fees))
        moves.append(tuple(move))
        responses.append(tuple(reply))
    return Policy(tuple(reversed(costs)), tuple(reversed(moves)), tuple(reversed(responses)))
