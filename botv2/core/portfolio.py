"""Portfolio accounting and PnL tracking."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict

from botv2.core.order import OrderRequest, OrderSide


@dataclass
class PositionState:
    """State for an open position."""

    size: float
    entry_price: float
    realized_pnl: float = 0.0


@dataclass
class Portfolio:
    """Simple portfolio tracker."""

    balance: float
    positions: Dict[str, PositionState] = field(default_factory=dict)

    def apply_order_fill(self, order: OrderRequest, fill_price: float) -> None:
        if order.side == OrderSide.BUY:
            cost = fill_price * order.size
            self.balance -= cost
            position = self.positions.get(order.symbol)
            if position:
                total_size = position.size + order.size
                avg_price = (
                    position.entry_price * position.size + fill_price * order.size
                ) / total_size
                position.size = total_size
                position.entry_price = avg_price
            else:
                self.positions[order.symbol] = PositionState(size=order.size, entry_price=fill_price)
        else:
            position = self.positions.get(order.symbol)
            if not position:
                return
            sold_size = min(order.size, position.size)
            proceeds = fill_price * sold_size
            pnl = (fill_price - position.entry_price) * sold_size
            position.realized_pnl += pnl
            self.balance += proceeds
            if sold_size >= position.size:
                del self.positions[order.symbol]
            else:
                position.size -= sold_size

    def net_asset_value(self, market_prices: Dict[str, float]) -> float:
        value = self.balance
        for symbol, position in self.positions.items():
            price = market_prices.get(symbol, position.entry_price)
            value += price * position.size
        return value
