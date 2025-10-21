"""Risk management engine."""
from __future__ import annotations

import statistics
import time
from dataclasses import dataclass
from typing import Dict, Optional

from botv2.config import RiskSettings
from botv2.core.order import OrderRequest, OrderSide, OrderType
from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class Position:
    """Active position representation."""

    symbol: str
    size: float
    entry_price: float
    stop_loss: float
    take_profit: float
    trailing_stop: Optional[float] = None


class RiskManager:
    """Evaluate risk constraints and adjust orders accordingly."""

    def __init__(self, settings: RiskSettings) -> None:
        self.settings = settings
        self.positions: Dict[str, Position] = {}
        self.portfolio_value = 0.0
        self.pnl_history: list[float] = []
        self.volatility_window: list[float] = []
        self.last_circuit_breaker_trigger = 0.0

    def update_portfolio(self, value: float) -> None:
        self.portfolio_value = value
        self.pnl_history.append(value)
        self._update_volatility(value)

    def _update_volatility(self, value: float) -> None:
        self.volatility_window.append(value)
        if len(self.volatility_window) > 50:
            self.volatility_window.pop(0)

    def dynamic_position_size(self, symbol_price: float) -> float:
        """Calculate position size based on risk parameters."""

        max_notional = self.portfolio_value * self.settings.max_position_size_pct
        size = max_notional / symbol_price if symbol_price else 0.0
        logger.debug("Dynamic position size computed: %s", size)
        return max(size, 0.0)

    def register_position(self, order: OrderRequest, fill_price: float) -> None:
        stop_loss = fill_price * (1 - self.settings.stop_loss_pct)
        take_profit = fill_price * (1 + self.settings.take_profit_pct)
        trailing_stop = fill_price * (1 - self.settings.trailing_stop_pct)
        existing = self.positions.get(order.symbol)
        if existing:
            total_size = existing.size + order.size
            avg_entry = ((existing.entry_price * existing.size) + fill_price * order.size) / total_size
            stop_loss = avg_entry * (1 - self.settings.stop_loss_pct)
            take_profit = avg_entry * (1 + self.settings.take_profit_pct)
            trailing_stop = max(trailing_stop, existing.trailing_stop or 0)
            self.positions[order.symbol] = Position(
                symbol=order.symbol,
                size=total_size,
                entry_price=avg_entry,
                stop_loss=stop_loss,
                take_profit=take_profit,
                trailing_stop=trailing_stop,
            )
        else:
            self.positions[order.symbol] = Position(
                symbol=order.symbol,
                size=order.size,
                entry_price=fill_price,
                stop_loss=stop_loss,
                take_profit=take_profit,
                trailing_stop=trailing_stop,
            )
        logger.info("Registered position: %s", self.positions[order.symbol])

    def close_position(self, symbol: str) -> None:
        if symbol in self.positions:
            logger.info("Closing position for %s", symbol)
            del self.positions[symbol]

    def get_position(self, symbol: str) -> Optional[Position]:
        """Return a copy of the tracked position for a symbol."""

        position = self.positions.get(symbol)
        if not position:
            return None
        return Position(
            symbol=position.symbol,
            size=position.size,
            entry_price=position.entry_price,
            stop_loss=position.stop_loss,
            take_profit=position.take_profit,
            trailing_stop=position.trailing_stop,
        )

    def open_positions(self) -> Dict[str, Position]:
        """Return a snapshot of all open positions."""

        snapshot: Dict[str, Position] = {}
        for symbol, position in self.positions.items():
            snapshot[symbol] = Position(
                symbol=position.symbol,
                size=position.size,
                entry_price=position.entry_price,
                stop_loss=position.stop_loss,
                take_profit=position.take_profit,
                trailing_stop=position.trailing_stop,
            )
        return snapshot

    def reduce_position(self, symbol: str, size: float) -> None:
        position = self.positions.get(symbol)
        if not position:
            return
        if size >= position.size:
            self.close_position(symbol)
            return
        remaining = position.size - size
        position.size = remaining
        position.stop_loss = position.entry_price * (1 - self.settings.stop_loss_pct)
        position.take_profit = position.entry_price * (1 + self.settings.take_profit_pct)

    def check_exit_conditions(self, symbol: str, price: float) -> Optional[OrderRequest]:
        position = self.positions.get(symbol)
        if not position:
            return None
        if price <= position.stop_loss:
            logger.warning("Stop loss triggered for %s", symbol)
            return OrderRequest(
                symbol=symbol,
                side=OrderSide.SELL,
                size=position.size,
                price=price,
                type=OrderType.MARKET,
            )
        if price >= position.take_profit:
            logger.info("Take profit triggered for %s", symbol)
            return OrderRequest(
                symbol=symbol,
                side=OrderSide.SELL,
                size=position.size,
                price=price,
                type=OrderType.MARKET,
            )
        if position.trailing_stop and price > position.entry_price:
            new_trailing = price * (1 - self.settings.trailing_stop_pct)
            if new_trailing > (position.trailing_stop or 0):
                logger.debug("Updating trailing stop for %s", symbol)
                position.trailing_stop = new_trailing
        if position.trailing_stop and price <= position.trailing_stop:
            logger.warning("Trailing stop triggered for %s", symbol)
            return OrderRequest(
                symbol=symbol,
                side=OrderSide.SELL,
                size=position.size,
                price=price,
                type=OrderType.MARKET,
            )
        return None

    def should_trigger_circuit_breaker(self) -> bool:
        if len(self.pnl_history) < 10:
            return False
        max_value = max(self.pnl_history)
        if max_value == 0:
            return False
        drawdown = (max_value - self.pnl_history[-1]) / max_value
        if drawdown >= self.settings.max_portfolio_drawdown:
            now = time.time()
            if now - self.last_circuit_breaker_trigger > 60:
                self.last_circuit_breaker_trigger = now
                logger.error("Circuit breaker triggered due to drawdown: %.2f%%", drawdown * 100)
                return True
        if self.volatility_window and len(self.volatility_window) > 5:
            volatility = statistics.pstdev(self.volatility_window)
            if volatility >= self.settings.volatility_threshold:
                logger.error("Circuit breaker triggered due to volatility: %s", volatility)
                return True
        return False
