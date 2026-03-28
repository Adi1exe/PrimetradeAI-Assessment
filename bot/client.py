import hashlib
import hmac
import time
from typing import Any, Optional
from urllib.parse import urlencode

import requests

from .logging_config import setup_logger

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
logger = setup_logger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when Binance API returns an error response."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info(f"BinanceClient initialised. Base URL: {self.base_url}")

    def _sign(self, params: dict) -> dict:
        """Append HMAC-SHA256 signature to params."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        signed: bool = True,
    ) -> dict:
        url = f"{self.base_url}{endpoint}"
        params = params or {}

        if signed:
            params = self._sign(params)

        logger.debug(f"REQUEST  {method.upper()} {url} | params={self._safe_params(params)}")

        try:
            response = self.session.request(method, url, params=params, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            logger.error(f"Network error reaching {url}: {exc}")
            raise ConnectionError(f"Cannot connect to Binance testnet: {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error(f"Request timed out: {url}")
            raise TimeoutError("Request to Binance testnet timed out.")

        logger.debug(f"RESPONSE {response.status_code} | body={response.text[:500]}")

        data = response.json()

        # Binance error responses always carry a 'code' key (negative int)
        if isinstance(data, dict) and data.get("code", 0) < 0:
            logger.error(f"API error {data['code']}: {data.get('msg')}")
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        return data

    def _safe_params(self, params: dict) -> dict:
        """Return params with signature masked for log safety."""
        p = dict(params)
        if "signature" in p:
            p["signature"] = "***"
        return p

    def ping(self) -> bool:
        """Check connectivity to the testnet."""
        try:
            self._request("GET", "/fapi/v1/ping", signed=False)
            logger.info("Ping successful — testnet is reachable.")
            return True
        except Exception as exc:
            logger.warning(f"Ping failed: {exc}")
            return False

    def get_exchange_info(self, symbol: Optional[str] = None) -> dict:
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params, signed=False)

    def new_order(self, **kwargs) -> dict:
        """Place a new futures order. kwargs are passed directly as API params."""
        return self._request("POST", "/fapi/v1/order", params=kwargs)

    def get_order(self, symbol: str, order_id: int) -> dict:
        return self._request("GET", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id})

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        return self._request(
            "DELETE", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}
        )

    def get_account(self) -> dict:
        return self._request("GET", "/fapi/v2/account")
