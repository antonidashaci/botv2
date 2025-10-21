"""Real-time PnL tracking."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Deque, Iterable

from collections import deque


@dataclass
class PnLTracker:
    """Maintains rolling PnL statistics."""

    window: int = 100
    history: Deque[float] = field(default_factory=lambda: deque(maxlen=100))

    def update(self, value: float) -> None:
        self.history.append(value)

    def realized_return(self) -> float:
        if len(self.history) < 2:
            return 0.0
        start = self.history[0]
        end = self.history[-1]
        if start == 0:
            return 0.0
        return (end - start) / start

    def average_return(self) -> float:
        if len(self.history) <= 1:
            return 0.0
        returns = [self.history[i + 1] - self.history[i] for i in range(len(self.history) - 1)]
        return sum(returns) / len(returns)

    def as_list(self) -> list[float]:
        return list(self.history)
