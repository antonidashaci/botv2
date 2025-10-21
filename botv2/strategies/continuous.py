"""Continuous high-frequency trading strategy."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Optional, TYPE_CHECKING

from botv2.core.order import OrderRequest, OrderSide, OrderType
from botv2.core.risk_management import RiskManager
from botv2.strategies.base import Strategy, StrategyContext
from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)

if TYPE_CHECKING:
    from botv2.services.bitget_client import BitgetClient
else:
    BitgetClient = Any


@dataclass
class IndicatorState:
    ema_fast: float = 0.0
    ema_slow: float = 0.0
    alpha_fast: float = 2 / (5 + 1)
    alpha_slow: float = 2 / (20 + 1)


class ContinuousTradingStrategy:
    """Applies momentum-based trading for established markets."""

    def __init__(self, client: BitgetClient, context: StrategyContext, risk_manager: RiskManager) -> None:
        self.client = client
        self.context = context
        self.risk_manager = risk_manager
        self.state = IndicatorState()
        self.last_price: Optional[float] = None

    async def generate_signal(self) -> OrderRequest | None:
        ticker = await self.client.get_ticker(self.context.symbol)
        price = float(ticker.get("data", [{}])[0].get("last", 0))
        if not price:
            return None
        self._update_indicators(price)
        if self.last_price is None:
            self.last_price = price
            return None
        drift = (price - self.last_price) / self.last_price
        if self.state.ema_fast > self.state.ema_slow and drift > 0.001:
            size = self._position_size(price)
            if size:
                logger.debug("Long signal generated for %s", self.context.symbol)
                return OrderRequest(
                    symbol=self.context.symbol,
                    side=OrderSide.BUY,
                    size=size,
                    price=price,
                    type=OrderType.LIMIT,
                )
        if self.state.ema_fast < self.state.ema_slow and drift < -0.001:
            position = self.risk_manager.get_position(self.context.symbol)
            if position:
                logger.debug("Short-term exit signal for %s", self.context.symbol)
                return OrderRequest(
                    symbol=self.context.symbol,
                    side=OrderSide.SELL,
                    size=position.size,
                    price=price,
                    type=OrderType.LIMIT,
                )
        self.last_price = price
        return None

    def _update_indicators(self, price: float) -> None:
        if self.state.ema_fast == 0:
            self.state.ema_fast = price
            self.state.ema_slow = price
        else:
            self.state.ema_fast = self.state.alpha_fast * price + (1 - self.state.alpha_fast) * self.state.ema_fast
            self.state.ema_slow = self.state.alpha_slow * price + (1 - self.state.alpha_slow) * self.state.ema_slow
        self.last_price = price

    def _position_size(self, price: float) -> float:
        raw_size = self.risk_manager.dynamic_position_size(price)
        if raw_size <= 0:
            return 0.0
        min_size = self.context.min_notional / price
        return max(raw_size, min_size)
