"""Tests for the backtesting utilities."""
import asyncio

import pytest

from botv2.backtesting.engine import BacktestEngine, MarketSnapshot
from botv2.backtesting.replay import ReplayBitgetClient
from botv2.backtesting.simulation import generate_synthetic_market
from botv2.config import RiskSettings
from botv2.core.order import OrderRequest, OrderSide, OrderType
from botv2.core.portfolio import Portfolio
from botv2.core.risk_management import RiskManager


class SequenceStrategy:
    """Strategy stub that replays a sequence of orders."""

    def __init__(self, orders):
        self._orders = iter(orders)

    async def generate_signal(self):
        try:
            return next(self._orders)
        except StopIteration:
            return None


def test_engine_executes_orders_and_updates_nav():
    snapshots = [
        MarketSnapshot(timestamp=0.0, prices={"BTCUSDT": 100.0}, orderbooks={}),
        MarketSnapshot(timestamp=1.0, prices={"BTCUSDT": 110.0}, orderbooks={}),
    ]
    orders = [
        OrderRequest(symbol="BTCUSDT", side=OrderSide.BUY, size=1.0, price=100.0, type=OrderType.LIMIT),
        OrderRequest(symbol="BTCUSDT", side=OrderSide.SELL, size=1.0, price=110.0, type=OrderType.LIMIT),
    ]
    strategy = SequenceStrategy(orders)
    portfolio = Portfolio(balance=1_000.0)
    custom_risk = RiskSettings(stop_loss_pct=0.5, take_profit_pct=0.5, trailing_stop_pct=0.5)
    risk_manager = RiskManager(custom_risk)
    client = ReplayBitgetClient()
    engine = BacktestEngine(portfolio, risk_manager, client)

    result = asyncio.run(engine.run([strategy], snapshots))

    assert len(result.orders) == 2
    assert result.final_nav == pytest.approx(1_010.0)
    assert risk_manager.get_position("BTCUSDT") is None


def test_generate_synthetic_market_creates_orderbooks():
    snapshots = generate_synthetic_market(["BTCUSDT"], steps=5, start_price=100.0)
    assert len(snapshots) == 5
    first = snapshots[0]
    assert "BTCUSDT" in first.prices
    book = first.orderbooks["BTCUSDT"]
    assert book["bids"] and book["asks"]
