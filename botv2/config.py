"""Global configuration handling for the Botv2 trading platform."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class APISettings:
    """Configuration values for Bitget API access."""

    api_key: str
    api_secret: str
    passphrase: str
    rest_base_url: str = "https://api.bitget.com"
    ws_base_url: str = "wss://ws.bitget.com/spot/v1/stream"


@dataclass
class RiskSettings:
    """Parameters that shape the risk management policy."""

    max_portfolio_drawdown: float = 0.1
    max_position_size_pct: float = 0.05
    stop_loss_pct: float = 0.02
    take_profit_pct: float = 0.04
    trailing_stop_pct: float = 0.015
    volatility_threshold: float = 0.15


@dataclass
class TradingSettings:
    """Execution parameters for trading strategies."""

    target_daily_return_pct: float = 0.05
    base_quote: str = "USDT"
    min_order_notional: float = 10.0
    refresh_interval_seconds: float = 0.2
    enable_backtesting: bool = False


@dataclass
class SocialSettings:
    """Settings for social media analytics."""

    twitter_handles: tuple[str, ...] = ("@BitgetGlobal",)
    reddit_subreddits: tuple[str, ...] = ("r/CryptoCurrency",)
    telegram_channels: tuple[str, ...] = ("https://t.me/BitgetGlobal",)
    sentiment_window_minutes: int = 15


@dataclass
class BacktestingSettings:
    """Configuration for backtesting and simulation."""

    data_path: Path = Path("data/backtesting")
    initial_balance: float = 10_000.0
    transaction_fee_pct: float = 0.001


@dataclass
class LoggingSettings:
    """Logging and monitoring configuration."""

    level: str = "INFO"
    json_format: bool = False
    log_dir: Path = Path("logs")
    enable_remote: bool = False
    remote_url: Optional[str] = None


@dataclass
class SecuritySettings:
    """Security configuration for protecting secrets and infrastructure."""

    encryption_key_env: str = "BOTV2_ENCRYPTION_KEY"
    firewall_enabled: bool = True
    ids_enabled: bool = True


@dataclass
class BotConfig:
    """Aggregate configuration for the trading bot."""

    api: APISettings
    risk: RiskSettings = field(default_factory=RiskSettings)
    trading: TradingSettings = field(default_factory=TradingSettings)
    social: SocialSettings = field(default_factory=SocialSettings)
    backtesting: BacktestingSettings = field(default_factory=BacktestingSettings)
    logging: LoggingSettings = field(default_factory=LoggingSettings)
    security: SecuritySettings = field(default_factory=SecuritySettings)


def load_config_from_env() -> BotConfig:
    """Construct the configuration object from environment variables."""

    missing = [
        key for key in ("BITGET_API_KEY", "BITGET_API_SECRET", "BITGET_PASSPHRASE") if key not in os.environ
    ]
    if missing:
        raise EnvironmentError(f"Missing required environment variables: {', '.join(missing)}")

    api = APISettings(
        api_key=os.environ["BITGET_API_KEY"],
        api_secret=os.environ["BITGET_API_SECRET"],
        passphrase=os.environ["BITGET_PASSPHRASE"],
        rest_base_url=os.environ.get("BITGET_REST_URL", APISettings.rest_base_url),
        ws_base_url=os.environ.get("BITGET_WS_URL", APISettings.ws_base_url),
    )

    risk_overrides = _load_json_env("BOTV2_RISK_OVERRIDES")
    trading_overrides = _load_json_env("BOTV2_TRADING_OVERRIDES")

    return BotConfig(
        api=api,
        risk=_merge_dataclass(RiskSettings(), risk_overrides),
        trading=_merge_dataclass(TradingSettings(), trading_overrides),
    )


def _load_json_env(env_var: str) -> Dict[str, Any]:
    """Load JSON configuration overrides from an environment variable."""

    raw = os.environ.get(env_var)
    if not raw:
        return {}
    return json.loads(raw)


def _merge_dataclass(instance: Any, overrides: Dict[str, Any]):
    """Return a new dataclass instance with overrides applied."""

    if not overrides:
        return instance
    data = {**instance.__dict__, **overrides}
    return type(instance)(**data)
