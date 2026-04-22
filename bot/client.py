"""
Binance Futures Testnet client wrapper.

Handles all HTTP communication with the Binance Futures Testnet REST API,
including request signing, error translation, and structured logging of every
request/response pair.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

from fastapi import params
from fastapi import params
import requests

from bot.logging_config import get_logger

logger = get_logger("client")

BASE_URL = "https://testnet.binancefuture.com"  # Binance Futures Testnet base URL
RECV_WINDOW = 5000  # ms tolerance for timestamp drift


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-2xx response or error payload."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.

    Parameters
    ----------
    api_key : str
        Your Binance Futures Testnet API key.
    api_secret : str
        Your Binance Futures Testnet API secret.
    timeout : int
        HTTP request timeout in seconds (default 10).
    """

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised (base_url=%s)", BASE_URL)

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Return Binance server time as a Unix timestamp in milliseconds."""
        data = self._get("/fapi/v1/time", signed=False)
        return data["serverTime"]

    def get_exchange_info(self, symbol: str | None = None) -> dict[str, Any]:
        """Fetch exchange info, optionally filtered to a single symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol.upper()
        return self._get("/fapi/v1/exchangeInfo", params=params, signed=False)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        stop_price: float | None = None,
        time_in_force: str = "GTC",
    ) -> dict[str, Any]:
        """
        Place a new order on Binance Futures Testnet.

        Parameters
        ----------
        symbol        : Trading pair, e.g. "BTCUSDT"
        side          : "BUY" or "SELL"
        order_type    : "MARKET", "LIMIT", or "STOP"  (STOP_LIMIT maps to STOP)
        quantity      : Order quantity
        price         : Limit price (required for LIMIT / STOP_LIMIT)
        stop_price    : Trigger price (required for STOP_LIMIT)
        time_in_force : "GTC" (default) | "IOC" | "FOK"
        """
        params: dict[str, Any] = {
            "symbol": symbol.upper(),
            "side": side.upper(),
            "quantity": quantity,
        }

        # Map our internal order_type names to Binance API names
        api_order_type = order_type.upper()
        if api_order_type == "STOP_LIMIT":
            api_order_type = "STOP"

        params["type"] = api_order_type

        if api_order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = price
            params["timeInForce"] = time_in_force

        elif api_order_type == "STOP":
            if price is None or stop_price is None:
                raise ValueError(
                    "Both price and stop_price are required for STOP_LIMIT orders."
                )
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = time_in_force

        logger.info(
            "Placing order | symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            params["symbol"],
            params["side"],
            params["type"],
            quantity,
            price,
            stop_price,
        )
        if api_order_type == "STOP":
            response = self._post("/fapi/v1/order", params=params)
        else:
         response = self._post("/fapi/v1/order", params=params)
        logger.info(
            "Order placed   | orderId=%s status=%s executedQty=%s avgPrice=%s",
            response.get("orderId"),
            response.get("status"),
            response.get("executedQty"),
            response.get("avgPrice"),
        )
        return response

    # ------------------------------------------------------------------
    # Private HTTP helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        """Add timestamp + HMAC-SHA256 signature to a params dict."""
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        signed: bool = True,
    ) -> dict[str, Any]:
        params = dict(params or {})
        if signed:
            params = self._sign(params)

        url = BASE_URL + path
        logger.debug("GET %s | params=%s", url, self._redact(params))

        try:
            resp = self._session.get(url, params=params, timeout=self._timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on GET %s: %s", path, exc)
            raise

        return self._handle_response(resp)

    def _post(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        params = dict(params or {})
        params = self._sign(params)

        url = BASE_URL + path
        logger.debug("POST %s | body=%s", url, self._redact(params))

        try:
            resp = self._session.post(url, data=params, timeout=self._timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on POST %s: %s", path, exc)
            raise

        return self._handle_response(resp)

    @staticmethod
    def _handle_response(resp: requests.Response) -> dict[str, Any]:
        logger.debug(
            "Response HTTP %s | body=%s", resp.status_code, resp.text[:500]
        )
        try:
            data = resp.json()
        except ValueError:
            resp.raise_for_status()
            raise BinanceAPIError(-1, f"Non-JSON response: {resp.text[:200]}")

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            # Binance error envelope: {"code": -XXXX, "msg": "..."}
            if data["code"] < 0:
                raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        resp.raise_for_status()
        return data  # type: ignore[return-value]

    @staticmethod
    def _redact(params: dict[str, Any]) -> dict[str, Any]:
        """Return a copy of params with the signature hidden for logging."""
        return {k: ("***" if k == "signature" else v) for k, v in params.items()}
