"""Alerting module for anomalies and failures."""
from __future__ import annotations

from dataclasses import dataclass

from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class AlertingService:
    """Dispatch alerts to operators."""

    webhook_url: str | None = None

    def notify(self, message: str) -> None:
        logger.warning("ALERT: %s", message)
        # Hook for webhook/email/Slack integration.
