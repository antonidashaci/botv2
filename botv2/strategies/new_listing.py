"""Strategy for newly listed coins with precision entry/exit."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, TYPE_CHECKING

from botv2.core.order import OrderRequest, OrderSide, OrderType
from botv2.core.risk_management import RiskManager
from botv2.services.sentiment import SocialSentimentAnalyzer
from botv2.strategies.base import Strategy, StrategyContext
from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)

if TYPE_CHECKING:
    from botv2.services.bitget_client import BitgetClient
else:
    BitgetClient = Any


@dataclass
class ListingMeta:
    """Metadata about a new listing event."""

    listing_time: float
    symbol: str


class NewListingStrategy:
    """Aggressive yet risk-aware strategy for new listings."""

    def __init__(
        self,
        client: BitgetClient,
        context: StrategyContext,
        listing_meta: ListingMeta,
        sentiment: SocialSentimentAnalyzer,
        risk_manager: RiskManager,
    ) -> None:
        self.client = client
        self.context = context
        self.meta = listing_meta
        self.sentiment = sentiment
        self.risk_manager = risk_manager
        self._last_signal: Optional[OrderRequest] = None

    async def generate_signal(self) -> OrderRequest | None:
        orderbook = await self.client.get_orderbook(self.context.symbol, depth=20)
        bids = orderbook.get("data", {}).get("bids", [])
        asks = orderbook.get("data", {}).get("asks", [])
        if not bids or not asks:
            return None
        best_bid = float(bids[0][0])
        best_ask = float(asks[0][0])
        spread = (best_ask - best_bid) / best_bid if best_bid else 0
        sentiment_signal = self.sentiment.sentiment_signal()

        if spread > 0.02:
            logger.debug("Spread too wide for %s", self.context.symbol)
            return None

        if sentiment_signal > 0.2:
            logger.info("Positive sentiment detected for new listing %s", self.context.symbol)
            size = self._position_size(best_ask)
            if not size:
                return None
            self._last_signal = OrderRequest(
                symbol=self.context.symbol,
                side=OrderSide.BUY,
                size=size,
                price=best_ask,
                type=OrderType.LIMIT,
            )
            return self._last_signal
        if self._last_signal and sentiment_signal < -0.1:
            logger.info("Negative sentiment after entry for %s - scheduling exit", self.context.symbol)
            position = self.risk_manager.get_position(self.context.symbol)
            if not position:
                return None
            exit_order = OrderRequest(
                symbol=self.context.symbol,
                side=OrderSide.SELL,
                size=position.size,
                price=best_bid,
                type=OrderType.LIMIT,
            )
            self._last_signal = None
            return exit_order
        return None

    def _position_size(self, ask_price: float) -> float:
        raw_size = self.risk_manager.dynamic_position_size(ask_price)
        if raw_size <= 0:
            return 0.0
        min_size = self.context.min_notional / ask_price
        return max(raw_size, min_size)
