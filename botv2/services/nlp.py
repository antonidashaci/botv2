"""Natural language processing utilities for sentiment analysis."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable


@dataclass
class SentimentScores:
    """Simple sentiment score container."""

    positive: float
    negative: float
    neutral: float

    @property
    def compound(self) -> float:
        """Compute a compound sentiment score."""

        total = self.positive + self.negative + self.neutral
        if total == 0:
            return 0.0
        return (self.positive - self.negative) / total


class SimpleSentimentModel:
    """Placeholder sentiment analysis model."""

    positive_words = {"pump", "moon", "bull", "up"}
    negative_words = {"dump", "bear", "down", "rug"}

    def score(self, text: str) -> SentimentScores:
        words = text.lower().split()
        pos = sum(1 for word in words if word in self.positive_words)
        neg = sum(1 for word in words if word in self.negative_words)
        neu = max(len(words) - (pos + neg), 0)
        norm = math.sqrt(len(words)) or 1.0
        return SentimentScores(positive=pos / norm, negative=neg / norm, neutral=neu / norm)

    def aggregate(self, texts: Iterable[str]) -> SentimentScores:
        pos = neg = neu = 0.0
        count = 0
        for text in texts:
            score = self.score(text)
            pos += score.positive
            neg += score.negative
            neu += score.neutral
            count += 1
        if count == 0:
            return SentimentScores(0.0, 0.0, 0.0)
        return SentimentScores(pos / count, neg / count, neu / count)
