"""Bitget API client for REST and WebSocket interactions."""
from __future__ import annotations

import asyncio
import hmac
import json
import time
from hashlib import sha256
from typing import Any, AsyncGenerator, Dict, Optional

import aiohttp

from botv2.config import APISettings
from botv2.infrastructure.retry import RetryPolicy
from botv2.utils.logging_config import get_logger

logger = get_logger(__name__)


class BitgetClient:
    """High-level client for Bitget REST and WebSocket APIs."""

    def __init__(self, settings: APISettings, session: Optional[aiohttp.ClientSession] = None) -> None:
        self.settings = settings
        self._session = session or aiohttp.ClientSession()
        self._retry_policy = RetryPolicy()

    async def _rest_call(self, method: str, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.settings.rest_base_url}{path}"
        headers = self._signed_headers(method, path, params)
        params = params or {}

        async def _request():
            async with self._session.request(method, url, params=params, headers=headers, timeout=10) as resp:
                resp.raise_for_status()
                data = await resp.json()
                logger.debug("REST %s %s -> %s", method, path, data)
                return data

        return await self._retry_policy.call(_request)

    async def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Fetch ticker information for a symbol."""

        return await self._rest_call("GET", "/api/spot/v1/market/ticker", {"symbol": symbol})

    async def get_orderbook(self, symbol: str, depth: int = 50) -> Dict[str, Any]:
        """Fetch order book depth for a symbol."""

        return await self._rest_call("GET", "/api/spot/v1/market/depth", {"symbol": symbol, "limit": depth})

    async def place_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Place an order via the REST API."""

        return await self._rest_call("POST", "/api/spot/v1/trade/orders", payload)

    async def cancel_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Cancel an order via the REST API."""

        return await self._rest_call("POST", "/api/spot/v1/trade/cancel-order", payload)

    async def subscribe_trades(self, symbol: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Subscribe to trade updates via WebSocket."""

        payload = {
            "op": "subscribe",
            "args": [
                {
                    "instType": "SPOT",
                    "channel": "trade",
                    "instId": symbol,
                }
            ],
        }
        async for message in self._ws_stream(payload):
            yield message

    async def _ws_stream(self, payload: Dict[str, Any]) -> AsyncGenerator[Dict[str, Any], None]:
        session = self._session
        async with session.ws_connect(self.settings.ws_base_url, heartbeat=15) as ws:
            await ws.send_json(payload)
            async for msg in ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    data = json.loads(msg.data)
                    logger.debug("WS message: %s", data)
                    yield data
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    logger.error("WebSocket error: %s", ws.exception())
                    break

    def _signed_headers(self, method: str, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        timestamp = str(int(time.time() * 1000))
        query = ""
        if params:
            query = "?" + "&".join(f"{key}={value}" for key, value in sorted(params.items()))
        message = f"{timestamp}{method.upper()}{path}{query}"
        signature = hmac.new(self.settings.api_secret.encode(), message.encode(), sha256).hexdigest()
        return {
            "ACCESS-KEY": self.settings.api_key,
            "ACCESS-SIGN": signature,
            "ACCESS-PASSPHRASE": self.settings.passphrase,
            "ACCESS-TIMESTAMP": timestamp,
            "Content-Type": "application/json",
        }

    async def close(self) -> None:
        if not self._session.closed:
            await self._session.close()

    async def __aenter__(self) -> "BitgetClient":
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        await self.close()
