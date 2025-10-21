"""Replay helpers for feeding strategies with deterministic market data."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, MutableMapping

from botv2.backtesting.engine import MarketDataClient, MarketSnapshot


@dataclass
class ReplayState:
    """Holds the currently active snapshot for strategies."""

    prices: Mapping[str, float]
    orderbooks: Mapping[str, Mapping[str, List[List[float]]]]


class ReplayBitgetClient(MarketDataClient):
    """Minimal Bitget client replacement for simulations."""

    def __init__(self) -> None:
        self._state: ReplayState | None = None

    def apply_snapshot(self, snapshot: MarketSnapshot) -> None:
        orderbooks: MutableMapping[str, Mapping[str, List[List[float]]]] = {}
        for symbol, price in snapshot.prices.items():
            book = snapshot.orderbooks.get(symbol)
            if not book:
                orderbooks[symbol] = {
                    "bids": [[price * 0.999, 1.0]],
                    "asks": [[price * 1.001, 1.0]],
                }
            else:
                orderbooks[symbol] = book
        self._state = ReplayState(prices=dict(snapshot.prices), orderbooks=orderbooks)

    async def get_ticker(self, symbol: str) -> Dict[str, List[Dict[str, float]]]:
        if not self._state:
            raise RuntimeError("No market snapshot has been applied yet")
        price = float(self._state.prices.get(symbol, 0.0))
        return {"data": [{"symbol": symbol, "last": price}]}

    async def get_orderbook(self, symbol: str, depth: int = 20) -> Dict[str, Dict[str, List[List[float]]]]:
        if not self._state:
            raise RuntimeError("No market snapshot has been applied yet")
        book = self._state.orderbooks.get(symbol, {"bids": [], "asks": []})
        trimmed = {
            "bids": book.get("bids", [])[:depth],
            "asks": book.get("asks", [])[:depth],
        }
        return {"data": trimmed}

    async def place_order(self, payload: Mapping[str, float]) -> Dict[str, float]:  # pragma: no cover - not used
        return {"data": payload}

    async def cancel_order(self, payload: Mapping[str, float]) -> Dict[str, float]:  # pragma: no cover - not used
        return {"data": payload}

    async def subscribe_trades(self, symbol: str) -> Iterable[Dict[str, float]]:  # pragma: no cover - not used
        return []
