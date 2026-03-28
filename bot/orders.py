from decimal import Decimal
from typing import Optional

from .client import BinanceClient, BinanceAPIError
from .logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


def _format_decimal(value: Optional[Decimal]) -> Optional[str]:
    """Convert Decimal to string without trailing zeros for API submission."""
    if value is None:
        return None
    return f"{value:f}".rstrip("0").rstrip(".")


def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Decimal,
) -> dict:
    """Place a MARKET order on Binance Futures."""
    params = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": _format_decimal(quantity),
    }
    logger.info(f"Placing MARKET order: {params}")
    try:
        response = client.new_order(**params)
        logger.info(f"MARKET order placed successfully. orderId={response.get('orderId')}")
        return response
    except BinanceAPIError:
        raise
    except Exception as exc:
        logger.error(f"Unexpected error placing MARKET order: {exc}")
        raise


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    time_in_force: str = "GTC",
) -> dict:
    """Place a LIMIT order on Binance Futures."""
    params = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": _format_decimal(quantity),
        "price": _format_decimal(price),
        "timeInForce": time_in_force,
    }
    logger.info(f"Placing LIMIT order: {params}")
    try:
        response = client.new_order(**params)
        logger.info(f"LIMIT order placed successfully. orderId={response.get('orderId')}")
        return response
    except BinanceAPIError:
        raise
    except Exception as exc:
        logger.error(f"Unexpected error placing LIMIT order: {exc}")
        raise


def place_stop_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    stop_price: Decimal,
) -> dict:
    """Place a STOP_MARKET order (bonus order type) on Binance Futures."""
    params = {
        "symbol": symbol,
        "side": side,
        "type": "STOP_MARKET",
        "quantity": _format_decimal(quantity),
        "stopPrice": _format_decimal(stop_price),
    }
    logger.info(f"Placing STOP_MARKET order: {params}")
    try:
        response = client.new_order(**params)
        logger.info(f"STOP_MARKET order placed successfully. orderId={response.get('orderId')}")
        return response
    except BinanceAPIError:
        raise
    except Exception as exc:
        logger.error(f"Unexpected error placing STOP_MARKET order: {exc}")
        raise


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
    stop_price: Optional[Decimal] = None,
    time_in_force: str = "GTC",
) -> dict:
    """Dispatch to the correct order function based on order_type."""
    if order_type == "MARKET":
        return place_market_order(client, symbol, side, quantity)
    elif order_type == "LIMIT":
        return place_limit_order(client, symbol, side, quantity, price, time_in_force)
    elif order_type == "STOP_MARKET":
        return place_stop_market_order(client, symbol, side, quantity, stop_price)
    else:
        raise ValueError(f"Unsupported order type: {order_type}")
