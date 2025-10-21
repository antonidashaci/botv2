"""Robust retry and backoff logic."""
from __future__ import annotations

import asyncio
import random
from typing import Any, Awaitable, Callable, Type


class RetryPolicy:
    """Generic retry policy with exponential backoff and jitter."""

    def __init__(
        self,
        retries: int = 5,
        base_delay: float = 0.2,
        max_delay: float = 5.0,
        jitter: float = 0.1,
        retriable_exceptions: tuple[Type[BaseException], ...] = (Exception,),
    ) -> None:
        self.retries = retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter = jitter
        self.retriable_exceptions = retriable_exceptions

    async def call(self, func: Callable[..., Awaitable[Any]], *args: Any, **kwargs: Any) -> Any:
        """Execute the callable under the retry policy."""

        attempt = 0
        while True:
            try:
                return await func(*args, **kwargs)
            except self.retriable_exceptions as exc:  # pragma: no cover - depends on runtime failures
                attempt += 1
                if attempt > self.retries:
                    raise
                delay = min(self.max_delay, self.base_delay * (2 ** (attempt - 1)))
                delay += random.uniform(0, self.jitter)
                await asyncio.sleep(delay)


async def resilient_call(
    policy: RetryPolicy,
    func: Callable[..., Awaitable[Any]],
    *args: Any,
    **kwargs: Any,
) -> Any:
    """Helper to execute a function using a retry policy."""

    return await policy.call(func, *args, **kwargs)
