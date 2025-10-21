import pytest

from botv2.config import RiskSettings
from botv2.core.order import OrderRequest, OrderSide, OrderType
from botv2.core.risk_management import RiskManager


@pytest.fixture
def risk_manager():
    manager = RiskManager(
        RiskSettings(
            max_position_size_pct=0.1,
            stop_loss_pct=0.05,
            take_profit_pct=0.1,
            trailing_stop_pct=0.02,
        )
    )
    manager.update_portfolio(10000)
    return manager


def test_dynamic_position_size(risk_manager):
    size = risk_manager.dynamic_position_size(symbol_price=100)
    assert pytest.approx(size) == 10.0


def test_register_and_exit_conditions(risk_manager):
    order = OrderRequest(symbol="BTCUSDT", side=OrderSide.BUY, size=1.0, price=100)
    risk_manager.register_position(order, fill_price=100)
    exit_order = risk_manager.check_exit_conditions("BTCUSDT", price=94.9)
    assert exit_order is not None
    assert exit_order.side == OrderSide.SELL
    assert exit_order.type == OrderType.MARKET
    assert pytest.approx(exit_order.price) == 94.9


def test_reduce_position_handles_partial_exit(risk_manager):
    order = OrderRequest(symbol="ETHUSDT", side=OrderSide.BUY, size=2.0, price=200)
    risk_manager.register_position(order, fill_price=200)
    risk_manager.reduce_position("ETHUSDT", size=1.0)
    position = risk_manager.get_position("ETHUSDT")
    assert position is not None
    assert pytest.approx(position.size) == 1.0


def test_reduce_position_closes_when_size_exhausted(risk_manager):
    order = OrderRequest(symbol="SOLUSDT", side=OrderSide.BUY, size=1.0, price=50)
    risk_manager.register_position(order, fill_price=50)
    risk_manager.reduce_position("SOLUSDT", size=1.0)
    assert risk_manager.get_position("SOLUSDT") is None


def test_circuit_breaker_trigger_on_drawdown(risk_manager):
    for value in range(10000, 8000, -200):
        risk_manager.update_portfolio(value)
    assert risk_manager.should_trigger_circuit_breaker() is True
