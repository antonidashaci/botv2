"""Entry point for the Botv2 trading bot."""
from __future__ import annotations

import asyncio
import signal
from contextlib import AsyncExitStack

from botv2.config import BotConfig, load_config_from_env
from botv2.core.portfolio import Portfolio
from botv2.core.risk_management import RiskManager
from botv2.core.pnl_tracker import PnLTracker
from botv2.core.trading_engine import TradingEngine
from botv2.infrastructure.circuit_breaker import CircuitBreaker
from botv2.infrastructure.self_healing import SelfHealingManager
from botv2.monitoring.alerting import AlertingService
from botv2.monitoring.dashboard import DashboardPublisher
from botv2.services.bitget_client import BitgetClient
from botv2.services.sentiment import SocialSentimentAnalyzer
from botv2.services.social_scraper import SocialScraper
from botv2.strategies.base import StrategyContext
from botv2.strategies.continuous import ContinuousTradingStrategy
from botv2.strategies.new_listing import ListingMeta, NewListingStrategy
from botv2.utils import async_utils
from botv2.utils.logging_config import configure_logging, get_logger

logger = get_logger(__name__)


async def bootstrap(config: BotConfig) -> None:
    configure_logging(config.logging)
    alerting = AlertingService()
    dashboard = DashboardPublisher()
    risk_manager = RiskManager(config.risk)
    portfolio = Portfolio(balance=100_000.0)
    circuit_breaker = CircuitBreaker()
    self_healing = SelfHealingManager()
    pnl_tracker = PnLTracker()
    risk_manager.update_portfolio(portfolio.balance)
    pnl_tracker.update(portfolio.balance)

    async with AsyncExitStack() as stack:
        client = await stack.enter_async_context(BitgetClient(config.api))
        social_scraper = SocialScraper(
            sources=list(config.social.twitter_handles)
            + list(config.social.reddit_subreddits)
            + list(config.social.telegram_channels)
        )
        sentiment_analyzer = SocialSentimentAnalyzer(social_scraper)
        listing_meta = ListingMeta(listing_time=0.0, symbol="BTCUSDT")

        strategies = [
            ContinuousTradingStrategy(
                client,
                StrategyContext(
                    symbol="BTCUSDT",
                    base_currency=config.trading.base_quote,
                    min_notional=config.trading.min_order_notional,
                ),
                risk_manager,
            ),
            NewListingStrategy(
                client,
                StrategyContext(
                    symbol="BTCUSDT",
                    base_currency=config.trading.base_quote,
                    min_notional=config.trading.min_order_notional,
                ),
                listing_meta,
                sentiment_analyzer,
                risk_manager,
            ),
        ]

        engine = TradingEngine(
            client=client,
            risk_manager=risk_manager,
            portfolio=portfolio,
            strategies=strategies,
            pnl_tracker=pnl_tracker,
            circuit_breaker=circuit_breaker,
        )

        tasks = [
            asyncio.create_task(
                self_healing.ensure_running("sentiment_stream", sentiment_analyzer.run),
                name="sentiment_stream_guard",
            ),
            asyncio.create_task(
                self_healing.ensure_running("trading_engine", engine.run),
                name="trading_engine_guard",
            ),
        ]

        for sig in (signal.SIGINT, signal.SIGTERM):
            asyncio.get_event_loop().add_signal_handler(sig, lambda s=sig: asyncio.create_task(async_utils.shutdown(asyncio.get_event_loop(), s.name)))

        try:
            await asyncio.gather(*tasks)
        finally:
            await async_utils.cancel_tasks(tasks)
            dashboard.publish(pnl_tracker)
            alerting.notify("Trading bot stopped")


def run() -> None:
    config = load_config_from_env()
    asyncio.run(bootstrap(config))


if __name__ == "__main__":
    run()
