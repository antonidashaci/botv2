import asyncio

from botv2.config import RiskSettings
from botv2.core.order import OrderRequest, OrderSide, OrderType
from botv2.core.pnl_tracker import PnLTracker
from botv2.core.portfolio import Portfolio
from botv2.core.risk_management import RiskManager
from botv2.core.trading_engine import TradingEngine
from botv2.infrastructure.circuit_breaker import CircuitBreaker


class DummyClient:
    def __init__(self, response_price: str | None = "100", ticker_price: str = "100"):
        self.last_payload = None
        self.response_price = response_price
        self.ticker_price = ticker_price

    async def place_order(self, payload):
        self.last_payload = payload
        data = {}
        if self.response_price is not None:
            data["price"] = self.response_price
        return {"data": data}

    async def get_ticker(self, symbol):
        return {"data": [{"last": self.ticker_price}]}


def test_execute_updates_state():
    client = DummyClient()
    risk_manager = RiskManager(RiskSettings())
    risk_manager.update_portfolio(1000)
    portfolio = Portfolio(balance=1000)
    tracker = PnLTracker()
    tracker.update(1000)
    engine = TradingEngine(
        client=client,
        risk_manager=risk_manager,
        portfolio=portfolio,
        strategies=[],
        pnl_tracker=tracker,
        circuit_breaker=CircuitBreaker(),
    )

    order = OrderRequest(symbol="BTCUSDT", side=OrderSide.BUY, size=1.0, price=100.0)
    asyncio.run(engine.execute(order))

    assert "BTCUSDT" in portfolio.positions
    assert tracker.history[-1] != 0


def test_execute_uses_ticker_for_market_orders():
    client = DummyClient(response_price=None, ticker_price="101")
    risk_manager = RiskManager(RiskSettings())
    risk_manager.update_portfolio(1000)
    portfolio = Portfolio(balance=1000)
    tracker = PnLTracker()
    tracker.update(1000)
    engine = TradingEngine(
        client=client,
        risk_manager=risk_manager,
        portfolio=portfolio,
        strategies=[],
        pnl_tracker=tracker,
        circuit_breaker=CircuitBreaker(),
    )

    order = OrderRequest(symbol="ETHUSDT", side=OrderSide.BUY, size=1.0, price=None, type=OrderType.MARKET)
    asyncio.run(engine.execute(order))

    assert "ETHUSDT" in portfolio.positions
    assert client.last_payload["orderType"] == "market"


def test_evaluate_risk_exits_triggers_order():
    client = DummyClient(response_price="100", ticker_price="100")
    risk_manager = RiskManager(RiskSettings())
    risk_manager.update_portfolio(1000)
    portfolio = Portfolio(balance=1000)
    tracker = PnLTracker()
    tracker.update(1000)
    engine = TradingEngine(
        client=client,
        risk_manager=risk_manager,
        portfolio=portfolio,
        strategies=[],
        pnl_tracker=tracker,
        circuit_breaker=CircuitBreaker(),
    )

    buy_order = OrderRequest(symbol="SOLUSDT", side=OrderSide.BUY, size=1.0, price=100.0)
    asyncio.run(engine.execute(buy_order))
    client.response_price = "90"
    client.ticker_price = "90"

    asyncio.run(engine._evaluate_risk_exits())

    assert client.last_payload is not None
    assert client.last_payload["side"] == "sell"
    assert risk_manager.get_position("SOLUSDT") is None
