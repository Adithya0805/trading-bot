"""
Binance Futures Testnet REST client.

Wraps all HTTP communication with:
  - HMAC-SHA256 request signing
  - Timestamped requests
  - Structured logging of every request / response / error
  - Typed exception hierarchy
"""

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import get_logger

logger = get_logger("client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


# ── Custom exceptions ─────────────────────────────────────────────────────────

class BinanceClientError(Exception):
    """Base exception for all client-layer errors."""


class BinanceAPIError(BinanceClientError):
    """Raised when the Binance API returns an error response (non-2xx or error body)."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error [{code}]: {message}")


class BinanceNetworkError(BinanceClientError):
    """Raised on network/connectivity failures."""


# ── Client ────────────────────────────────────────────────────────────────────

class BinanceFuturesClient:
    """
    Lightweight Binance USDT-M Futures Testnet client.

    Usage:
        client = BinanceFuturesClient(api_key="...", api_secret="...")
        response = client.place_order(symbol="BTCUSDT", side="BUY", ...)
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = 10,
    ):
        if not api_key or not api_secret:
            raise BinanceClientError("API key and secret must not be empty.")

        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info("BinanceFuturesClient initialised — base_url=%s", self.base_url)

    # ── Signing ───────────────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append server timestamp and HMAC-SHA256 signature to params dict."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    # ── HTTP helpers ──────────────────────────────────────────────────────────

    def _post(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Sign and POST to a private endpoint. Returns parsed JSON."""
        signed = self._sign(params)
        url = f"{self.base_url}{endpoint}"

        logger.debug("POST %s | params=%s", url, {k: v for k, v in signed.items() if k != "signature"})

        try:
            resp = self._session.post(url, data=signed, timeout=self.timeout)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error on POST %s: %s", url, exc)
            raise BinanceNetworkError(f"Connection failed: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Timeout on POST %s", url)
            raise BinanceNetworkError("Request timed out.") from exc

        return self._handle_response(resp, url)

    def _get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """GET a public or signed endpoint. Returns parsed JSON."""
        params = params or {}
        url = f"{self.base_url}{endpoint}"

        logger.debug("GET %s | params=%s", url, params)

        try:
            resp = self._session.get(url, params=params, timeout=self.timeout)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error on GET %s: %s", url, exc)
            raise BinanceNetworkError(f"Connection failed: {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error("Timeout on GET %s", url)
            raise BinanceNetworkError("Request timed out.")

        return self._handle_response(resp, url)

    @staticmethod
    def _handle_response(resp: requests.Response, url: str) -> Any:
        """Parse response; raise BinanceAPIError on Binance-level errors."""
        logger.debug("Response %s | status=%d | body=%s", url, resp.status_code, resp.text[:500])

        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response from %s: %s", url, resp.text[:200])
            raise BinanceAPIError(-1, f"Non-JSON response: {resp.text[:200]}")

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            logger.error("API error from %s: code=%s msg=%s", url, data.get("code"), data.get("msg"))
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        resp.raise_for_status()
        return data

    # ── Public API ────────────────────────────────────────────────────────────

    def ping(self) -> bool:
        """Test connectivity to the testnet. Returns True if reachable."""
        try:
            self._get("/fapi/v1/ping")
            logger.info("Ping successful — testnet reachable.")
            return True
        except BinanceClientError:
            return False

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds."""
        data = self._get("/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self, symbol: str) -> Dict[str, Any]:
        """Return exchange info for a single symbol."""
        data = self._get("/fapi/v1/exchangeInfo", {"symbol": symbol})
        return data

    # ── Order placement ───────────────────────────────────────────────────────

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
    ) -> Dict[str, Any]:
        """
        Place a new order on Binance Futures Testnet.

        Parameters
        ----------
        symbol       : e.g. "BTCUSDT"
        side         : "BUY" | "SELL"
        order_type   : "MARKET" | "LIMIT" | "STOP_MARKET"
        quantity     : order quantity as string
        price        : required for LIMIT
        stop_price   : required for STOP_MARKET
        time_in_force: "GTC" | "IOC" | "FOK"  (LIMIT only)
        reduce_only  : whether this is a reduce-only order
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type in ("STOP_MARKET", "STOP"):
            params["stopPrice"] = stop_price
            if order_type == "STOP" and price:
                params["price"] = price
                params["timeInForce"] = time_in_force

        if reduce_only:
            params["reduceOnly"] = "true"

        logger.info(
            "Placing order | symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            symbol, side, order_type, quantity, price, stop_price,
        )

        response = self._post("/fapi/v1/order", params)
        logger.info("Order placed successfully | orderId=%s status=%s", response.get("orderId"), response.get("status"))
        return response
