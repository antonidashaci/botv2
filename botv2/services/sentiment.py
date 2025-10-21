"""Sentiment analysis pipeline."""
from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass
from typing import Deque, Iterable, List

from botv2.services.nlp import SentimentScores, SimpleSentimentModel
from botv2.services.social_scraper import SocialPost, SocialScraper
from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class SentimentSnapshot:
    """Aggregated sentiment snapshot."""

    score: SentimentScores
    samples: int


class SocialSentimentAnalyzer:
    """Combines scraping and NLP to produce actionable sentiment data."""

    def __init__(self, scraper: SocialScraper, window_size: int = 50) -> None:
        self.scraper = scraper
        self.window_size = window_size
        self.model = SimpleSentimentModel()
        self._buffer: Deque[SocialPost] = deque(maxlen=window_size)

    async def run(self) -> None:  # pragma: no cover - infinite loop
        async for post in self.scraper.stream():
            self._buffer.append(post)
            snapshot = self.snapshot()
            logger.debug("Updated sentiment snapshot: %s", snapshot)

    def snapshot(self) -> SentimentSnapshot:
        texts: List[str] = [post.content for post in self._buffer]
        score = self.model.aggregate(texts)
        return SentimentSnapshot(score=score, samples=len(texts))

    def sentiment_signal(self) -> float:
        snapshot = self.snapshot()
        logger.debug("Sentiment signal compound score: %s", snapshot.score.compound)
        return snapshot.score.compound

    def bootstrap(self, posts: Iterable[SocialPost]) -> None:
        for post in posts:
            self._buffer.append(post)
