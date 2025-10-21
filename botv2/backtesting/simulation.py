"""Command-line entrypoints for running offline simulations."""
from __future__ import annotations

import argparse
import asyncio
import math
from dataclasses import dataclass
from typing import Iterable, List, Sequence

from botv2.backtesting.engine import BacktestEngine, MarketSnapshot
from botv2.backtesting.replay import ReplayBitgetClient
from botv2.config import BacktestingSettings, RiskSettings, TradingSettings
from botv2.core.portfolio import Portfolio
from botv2.core.risk_management import RiskManager
from botv2.core.order import OrderSide
from botv2.strategies.base import StrategyContext
from botv2.strategies.continuous import ContinuousTradingStrategy
from botv2.strategies.new_listing import ListingMeta, NewListingStrategy


@dataclass
class SentimentSequence:
    """Produces deterministic sentiment values for backtests."""

    values: Sequence[float]
    index: int = 0

    def sentiment_signal(self) -> float:
        if not self.values:
            return 0.0
        value = self.values[min(self.index, len(self.values) - 1)]
        self.index += 1
        return value


def generate_synthetic_market(symbols: Iterable[str], steps: int = 240, start_price: float = 100.0) -> List[MarketSnapshot]:
    """Create deterministic synthetic price data for demonstrations."""

    snapshots: List[MarketSnapshot] = []
    base_prices = {symbol: start_price for symbol in symbols}
    for step in range(steps):
        prices = {}
        orderbooks = {}
        for idx, symbol in enumerate(symbols):
            wave = math.sin((step + idx) / 12) * 0.0025
            trend = 0.0005 * step
            price = base_prices[symbol] * (1 + wave + trend)
            base_prices[symbol] = price
            prices[symbol] = round(price, 4)
            spread = prices[symbol] * 0.001
            orderbooks[symbol] = {
                "bids": [[prices[symbol] - spread, 2.5]],
                "asks": [[prices[symbol] + spread, 2.5]],
            }
        snapshots.append(MarketSnapshot(timestamp=float(step), prices=prices, orderbooks=orderbooks))
    return snapshots


async def run_mock_simulation(steps: int = 240, initial_balance: float | None = None) -> None:
    """Execute a full pipeline simulation using synthetic data."""

    trading = TradingSettings()
    risk = RiskSettings()
    backtesting = BacktestingSettings()
    if initial_balance is not None:
        backtesting.initial_balance = float(initial_balance)
    portfolio = Portfolio(balance=backtesting.initial_balance)
    client = ReplayBitgetClient()
    risk_manager = RiskManager(risk)
    engine = BacktestEngine(portfolio, risk_manager, client, fee_pct=backtesting.transaction_fee_pct)

    market_data = generate_synthetic_market(["BTCUSDT", "NEWCOINUSDT"], steps=steps, start_price=100.0)

    continuous_context = StrategyContext(
        symbol="BTCUSDT",
        base_currency=trading.base_quote,
        min_notional=trading.min_order_notional,
    )
    continuous_strategy = ContinuousTradingStrategy(client, continuous_context, risk_manager)

    listing_context = StrategyContext(
        symbol="NEWCOINUSDT",
        base_currency=trading.base_quote,
        min_notional=trading.min_order_notional,
    )
    sentiment_feed = SentimentSequence([0.6, 0.5, 0.1, -0.2])
    listing_strategy = NewListingStrategy(
        client=client,
        context=listing_context,
        listing_meta=ListingMeta(listing_time=0.0, symbol="NEWCOINUSDT"),
        sentiment=sentiment_feed,  # type: ignore[arg-type]
        risk_manager=risk_manager,
    )

    result = await engine.run([continuous_strategy, listing_strategy], market_data)
    print("Executed orders:")
    for order in result.orders:
        side = "BUY" if order.side == OrderSide.BUY else "SELL"
        print(f" - {order.symbol} {side} {order.size:.4f} @ {order.price or 0:.2f}")
    print(f"Final NAV: {result.final_nav:.2f} {trading.base_quote}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a mock trading simulation")
    parser.add_argument("--steps", type=int, default=240, help="Number of synthetic steps to replay")
    parser.add_argument(
        "--initial-balance",
        type=float,
        default=None,
        help="Starting USDT balance for the simulated portfolio",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    asyncio.run(run_mock_simulation(steps=args.steps, initial_balance=args.initial_balance))


if __name__ == "__main__":  # pragma: no cover - CLI entrypoint
    main()
