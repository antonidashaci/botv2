"""Backtesting engine for strategy evaluation."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping

from botv2.core.order import OrderRequest, OrderSide
from botv2.core.portfolio import Portfolio
from botv2.core.risk_management import RiskManager
from botv2.strategies.base import Strategy


@dataclass
class MarketSnapshot:
    """Point-in-time market information for one or more symbols."""

    timestamp: float
    prices: Mapping[str, float]
    orderbooks: Mapping[str, Mapping[str, List[List[float]]]] = field(default_factory=dict)


@dataclass
class BacktestResult:
    """Summary of a backtest run."""

    orders: List[OrderRequest]
    final_nav: float


class MarketDataClient:
    """Interface for providing market data to strategies during simulation."""

    def apply_snapshot(self, snapshot: MarketSnapshot) -> None:
        raise NotImplementedError


class BacktestEngine:
    """Runs strategies on historical data and applies simulated executions."""

    def __init__(
        self,
        portfolio: Portfolio,
        risk_manager: RiskManager,
        client: MarketDataClient,
        fee_pct: float = 0.0,
    ) -> None:
        self.portfolio = portfolio
        self.risk_manager = risk_manager
        self.client = client
        self.fee_pct = fee_pct

    async def run(self, strategies: Iterable[Strategy], market_data: Iterable[MarketSnapshot]) -> BacktestResult:
        executed_orders: List[OrderRequest] = []
        current_prices: Dict[str, float] = {}
        for snapshot in market_data:
            self.client.apply_snapshot(snapshot)
            current_prices = dict(snapshot.prices)
            nav = self.portfolio.net_asset_value(current_prices)
            self.risk_manager.update_portfolio(nav)
            executed_orders.extend(self._handle_protective_exits(current_prices))
            for strategy in strategies:
                signal = await strategy.generate_signal()
                if signal:
                    executed_orders.append(self._execute_order(signal, current_prices))
        final_nav = self.portfolio.net_asset_value(current_prices)
        return BacktestResult(orders=executed_orders, final_nav=final_nav)

    def _handle_protective_exits(self, prices: Mapping[str, float]) -> List[OrderRequest]:
        exits: List[OrderRequest] = []
        for symbol, price in prices.items():
            exit_order = self.risk_manager.check_exit_conditions(symbol, price)
            if exit_order:
                exits.append(self._execute_order(exit_order, prices))
        return exits

    def _execute_order(self, order: OrderRequest, prices: Mapping[str, float]) -> OrderRequest:
        price = order.price or prices.get(order.symbol, 0.0)
        if price == 0:
            return order
        self.portfolio.apply_order_fill(order, price)
        fee = price * order.size * self.fee_pct
        if fee:
            self.portfolio.balance -= fee
        if order.side == OrderSide.BUY:
            self.risk_manager.register_position(order, price)
        else:
            position = self.risk_manager.get_position(order.symbol)
            if position and order.size < position.size:
                self.risk_manager.reduce_position(order.symbol, order.size)
            else:
                self.risk_manager.close_position(order.symbol)
        return order
