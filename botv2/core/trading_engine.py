"""Trading engine that coordinates strategies, risk and execution."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, TYPE_CHECKING

from botv2.core.order import OrderRequest, OrderSide
from botv2.core.portfolio import Portfolio
from botv2.core.risk_management import RiskManager
from botv2.core.pnl_tracker import PnLTracker
from botv2.infrastructure.circuit_breaker import CircuitBreaker
from botv2.strategies.base import Strategy
from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)

if TYPE_CHECKING:
    from botv2.services.bitget_client import BitgetClient
else:
    BitgetClient = Any


@dataclass
class ExecutionReport:
    """Summarises execution outcomes."""

    order: OrderRequest
    success: bool
    response: Dict | None = None


@dataclass
class TradingEngine:
    """Coordinates strategies, risk manager and portfolio."""

    client: BitgetClient
    risk_manager: RiskManager
    portfolio: Portfolio
    strategies: Iterable[Strategy]
    pnl_tracker: PnLTracker
    circuit_breaker: CircuitBreaker
    reports: List[ExecutionReport] = field(default_factory=list)
    market_prices: Dict[str, float] = field(default_factory=dict)

    async def run(self) -> None:  # pragma: no cover - infinite loop
        while True:
            if self.risk_manager.should_trigger_circuit_breaker() or self.circuit_breaker.is_open:
                logger.error("Circuit breaker active; halting trading loop temporarily")
                await asyncio.sleep(5)
                continue
            await self._evaluate_risk_exits()
            signals = await asyncio.gather(*(strategy.generate_signal() for strategy in self.strategies))
            for signal in filter(None, signals):
                await self.execute(signal)
            await asyncio.sleep(0.1)

    async def execute(self, order: OrderRequest) -> None:
        logger.info("Executing order: %s", order)
        try:
            pre_position = self.portfolio.positions.get(order.symbol)
            pre_size = pre_position.size if pre_position else 0.0
            response = await self.circuit_breaker.call(self.client.place_order, order.to_payload())
            self.reports.append(ExecutionReport(order=order, success=True, response=response))
            fill_price = await self._resolve_fill_price(order, response)
            if fill_price is not None:
                self.portfolio.apply_order_fill(order, fill_price)
                self.market_prices[order.symbol] = fill_price
                if order.side == OrderSide.BUY:
                    self.risk_manager.register_position(order, fill_price)
                else:
                    post_position = self.portfolio.positions.get(order.symbol)
                    if post_position:
                        sold_size = max(pre_size - post_position.size, 0.0)
                        self.risk_manager.reduce_position(order.symbol, sold_size)
                    else:
                        sold_size = pre_size or order.size
                        self.risk_manager.reduce_position(order.symbol, sold_size)
                nav = self.portfolio.net_asset_value(self.market_prices)
                self.risk_manager.update_portfolio(nav)
                self.pnl_tracker.update(nav)
            else:
                logger.warning("Unable to resolve fill price for %s", order.symbol)
        except Exception as exc:  # pragma: no cover
            logger.exception("Order execution failed: %s", exc)
            self.reports.append(ExecutionReport(order=order, success=False))

    async def _evaluate_risk_exits(self) -> None:
        if not self.risk_manager.positions:
            return
        for symbol in self.risk_manager.open_positions():
            try:
                ticker = await self.client.get_ticker(symbol)
            except Exception as exc:  # pragma: no cover - external dependency
                logger.warning("Failed to fetch ticker for %s: %s", symbol, exc)
                continue
            price = float(ticker.get("data", [{}])[0].get("last", 0))
            if not price:
                continue
            self.market_prices[symbol] = price
            exit_order = self.risk_manager.check_exit_conditions(symbol, price)
            if exit_order:
                await self.execute(exit_order)

    async def _resolve_fill_price(self, order: OrderRequest, response: Dict | None) -> float | None:
        fill_price = order.price
        if isinstance(response, dict):
            data = response.get("data", {})
            price_candidate = data.get("price")
            if price_candidate is not None:
                try:
                    fill_price = float(price_candidate)
                except (TypeError, ValueError):  # pragma: no cover - defensive
                    logger.debug("Non-numeric price in response: %s", price_candidate)
        if fill_price is not None:
            return fill_price
        cached = self.market_prices.get(order.symbol)
        if cached is not None:
            return cached
        try:
            ticker = await self.client.get_ticker(order.symbol)
        except Exception as exc:  # pragma: no cover - network error
            logger.warning("Failed to fetch ticker for %s: %s", order.symbol, exc)
            return None
        price = float(ticker.get("data", [{}])[0].get("last", 0))
        return price or None
