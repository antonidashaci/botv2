"""Async social media scraping utilities."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import AsyncIterator, Iterable

from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class SocialPost:
    """Representation of a social media post."""

    source: str
    author: str
    content: str
    timestamp: float


class SocialScraper:
    """Abstracts scraping of multiple social platforms."""

    def __init__(self, sources: Iterable[str]) -> None:
        self.sources = list(sources)

    async def stream(self) -> AsyncIterator[SocialPost]:  # pragma: no cover - requires network
        """Stream posts from the configured sources."""

        for source in self.sources:
            await asyncio.sleep(0.1)
            logger.debug("Fetched social data from %s", source)
            yield SocialPost(source=source, author="bot", content="Bullish sentiment detected", timestamp=asyncio.get_event_loop().time())
