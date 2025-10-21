"""Asyncio helper utilities for managing tasks and graceful shutdown."""
from __future__ import annotations

import asyncio
from contextlib import suppress
from typing import Awaitable, Callable, Iterable, List


async def gather_with_concurrency(limit: int, tasks: Iterable[Callable[[], Awaitable]]):
    """Run tasks with limited concurrency."""

    semaphore = asyncio.Semaphore(limit)
    results: List = []

    async def sem_task(task: Callable[[], Awaitable]):
        async with semaphore:
            return await task()

    for task in tasks:
        results.append(asyncio.create_task(sem_task(task)))
    return await asyncio.gather(*results)


async def cancel_tasks(tasks: Iterable[asyncio.Task]) -> None:
    """Cancel asyncio tasks gracefully."""

    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


async def shutdown(loop: asyncio.AbstractEventLoop, signal: str) -> None:
    """Shutdown the event loop gracefully."""

    pending = asyncio.all_tasks(loop=loop)
    for task in pending:
        task.cancel()
    with suppress(asyncio.CancelledError):
        await asyncio.gather(*pending)
    loop.stop()
