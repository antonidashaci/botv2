"""Dashboard integration placeholders."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from botv2.core.pnl_tracker import PnLTracker
from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class DashboardPublisher:
    """Publishes metrics to an external dashboard."""

    endpoint: str | None = None

    def publish(self, tracker: PnLTracker) -> None:
        data = {
            "realized_return": tracker.realized_return(),
            "average_return": tracker.average_return(),
            "history": tracker.as_list(),
        }
        logger.debug("Dashboard update: %s", data)
        # Placeholder for integration with dashboards like Grafana, etc.
