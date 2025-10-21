"""Backtesting and simulation tools."""

from .engine import BacktestEngine, BacktestResult, MarketSnapshot
from .replay import ReplayBitgetClient
from .simulation import generate_synthetic_market, run_mock_simulation

__all__ = [
    "BacktestEngine",
    "BacktestResult",
    "MarketSnapshot",
    "ReplayBitgetClient",
    "generate_synthetic_market",
    "run_mock_simulation",
]
