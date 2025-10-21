"""Circuit breaker implementation for the trading bot."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Callable

from botv2.utils.logging_config import get_logger


@dataclass
class CircuitBreakerState:
    """Represents the state of the circuit breaker."""

    failure_count: int = 0
    last_failure_time: float = 0.0
    open_until: float = 0.0


class CircuitBreaker:
    """Circuit breaker with async support."""

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        on_trip: Callable[[str], None] | None = None,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.state = CircuitBreakerState()
        self.on_trip = on_trip or (lambda msg: logger.warning(msg))

    async def call(self, func: Callable[..., asyncio.Future], *args, **kwargs):
        """Execute and monitor a coroutine under the breaker."""

        if self.is_open:
            raise RuntimeError("Circuit breaker is open; aborting execution")
        try:
            result = await func(*args, **kwargs)
        except Exception as exc:
            self._record_failure(str(exc))
            raise
        else:
            self._reset()
            return result

    @property
    def is_open(self) -> bool:
        """Return whether the circuit breaker is open."""

        now = time.time()
        if self.state.open_until and now < self.state.open_until:
            return True
        if self.state.open_until and now >= self.state.open_until:
            self._reset()
        return False

    def _record_failure(self, reason: str) -> None:
        self.state.failure_count += 1
        self.state.last_failure_time = time.time()
        if self.state.failure_count >= self.failure_threshold:
            self.state.open_until = time.time() + self.recovery_timeout
            self.on_trip(f"Circuit breaker tripped: {reason}")

    def _reset(self) -> None:
        self.state = CircuitBreakerState()


logger = get_logger(__name__)
