"""Self-healing routines for automatic recovery."""
from __future__ import annotations

import asyncio
from typing import Awaitable, Callable

from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)


class SelfHealingManager:
    """Automatic recovery routines to restart failing components."""

    def __init__(self, max_retries: int = 3) -> None:
        self.max_retries = max_retries

    async def ensure_running(self, name: str, factory: Callable[[], Awaitable[None]]) -> None:
        """Restart a coroutine-producing factory until it stabilises."""

        retries = 0
        while retries <= self.max_retries:
            try:
                await factory()
                logger.info("Component %s completed without errors", name)
                return
            except Exception as exc:  # pragma: no cover - depends on runtime
                retries += 1
                logger.exception("Component %s failed (attempt %s/%s)", name, retries, self.max_retries)
                await asyncio.sleep(min(5 * retries, 30))
        logger.error("Component %s exhausted retries and requires manual intervention", name)
