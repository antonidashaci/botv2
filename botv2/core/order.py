"""Order dataclasses and helpers."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"


@dataclass
class OrderRequest:
    """Represents an order request."""

    symbol: str
    side: OrderSide
    size: float
    price: float | None
    type: OrderType = OrderType.LIMIT

    def to_payload(self) -> Dict[str, str]:
        payload = {
            "symbol": self.symbol,
            "side": self.side.value,
            "orderType": self.type.value,
            "size": f"{self.size:.8f}",
        }
        if self.type == OrderType.LIMIT and self.price is not None:
            payload["price"] = f"{self.price:.8f}"
        return payload
