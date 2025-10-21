"""Base classes for strategies."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from botv2.core.order import OrderRequest


class Strategy(Protocol):
    """Strategy interface."""

    async def generate_signal(self) -> OrderRequest | None:
        ...


@dataclass
class StrategyContext:
    """Context provided to strategies."""

    symbol: str
    base_currency: str
    min_notional: float
