#!/usr/bin/env python3
"""
Trading Bot CLI — Binance Futures Testnet
"""

import argparse
import os
import sys

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logger
from bot.orders import place_order
from bot.validators import ValidationError, validate_all

logger = setup_logger("trading_bot.cli")

BANNER = """
╔══════════════════════════════════════════════════╗
║        Binance Futures Testnet Trading Bot       ║
║              USDT-M Perpetuals                   ║
╚══════════════════════════════════════════════════╝
"""


def print_order_summary(params: dict) -> None:
    print("\n── Order Request Summary ──────────────────────")
    print(f"  Symbol     : {params['symbol']}")
    print(f"  Side       : {params['side']}")
    print(f"  Type       : {params['order_type']}")
    print(f"  Quantity   : {params['quantity']}")
    if params.get("price"):
        print(f"  Price      : {params['price']}")
    if params.get("stop_price"):
        print(f"  Stop Price : {params['stop_price']}")
    print("───────────────────────────────────────────────\n")


def print_order_response(response: dict) -> None:
    print("\n── Order Response ─────────────────────────────")
    print(f"  Order ID     : {response.get('orderId', 'N/A')}")
    print(f"  Client OID   : {response.get('clientOrderId', 'N/A')}")
    print(f"  Symbol       : {response.get('symbol', 'N/A')}")
    print(f"  Side         : {response.get('side', 'N/A')}")
    print(f"  Type         : {response.get('type', 'N/A')}")
    print(f"  Status       : {response.get('status', 'N/A')}")
    print(f"  Orig Qty     : {response.get('origQty', 'N/A')}")
    print(f"  Executed Qty : {response.get('executedQty', 'N/A')}")

    avg_price = response.get("avgPrice")
    if avg_price and float(avg_price) > 0:
        print(f"  Avg Price    : {avg_price}")

    price = response.get("price")
    if price and float(price) > 0:
        print(f"  Limit Price  : {price}")

    stop_price = response.get("stopPrice")
    if stop_price and float(stop_price) > 0:
        print(f"  Stop Price   : {stop_price}")

    print(f"  Time in Force: {response.get('timeInForce', 'N/A')}")
    print("───────────────────────────────────────────────\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Market BUY:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  Limit SELL:
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3200.00

  Stop-Market BUY (bonus):
    python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 65000

Environment Variables:
  BINANCE_API_KEY     — your testnet API key
  BINANCE_API_SECRET  — your testnet API secret
        """,
    )

    # Credentials (env or flags)
    parser.add_argument(
        "--api-key",
        default=os.environ.get("BINANCE_API_KEY"),
        help="Binance Testnet API key (or set BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret",
        default=os.environ.get("BINANCE_API_SECRET"),
        help="Binance Testnet API secret (or set BINANCE_API_SECRET env var)",
    )

    # Order params
    parser.add_argument("--symbol", required=True, help="Trading pair (e.g., BTCUSDT)")
    parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL"], help="Order side"
    )
    parser.add_argument(
        "--type",
        required=True,
        dest="order_type",
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity")
    parser.add_argument("--price", default=None, help="Limit price (required for LIMIT orders)")
    parser.add_argument(
        "--stop-price", default=None, dest="stop_price",
        help="Stop price (required for STOP_MARKET orders)"
    )
    parser.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time in force for LIMIT orders (default: GTC)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate inputs and show summary without placing the order",
    )

    return parser


def main():
    print(BANNER)
    parser = build_parser()
    args = parser.parse_args()

    # ── Validate credentials ────────────────────────────────────────────────
    if not args.api_key or not args.api_secret:
        print("✗ Error: API key and secret are required.")
        print("  Set BINANCE_API_KEY / BINANCE_API_SECRET env vars, or use --api-key / --api-secret.")
        sys.exit(1)

    # ── Validate all order params ───────────────────────────────────────────
    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        print(f"✗ Validation Error: {exc}")
        logger.error(f"Validation failed: {exc}")
        sys.exit(1)

    print_order_summary(params)

    if args.dry_run:
        print("ℹ  DRY RUN — order not placed.")
        sys.exit(0)

    # ── Initialise client ───────────────────────────────────────────────────
    client = BinanceClient(api_key=args.api_key, api_secret=args.api_secret)

    if not client.ping():
        print("✗ Cannot reach Binance testnet. Check your internet connection.")
        sys.exit(1)

    # ── Place order ─────────────────────────────────────────────────────────
    try:
        response = place_order(
            client=client,
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params.get("price"),
            stop_price=params.get("stop_price"),
            time_in_force=args.tif,
        )
        print_order_response(response)
        print(f"✓ Order placed successfully! orderId={response.get('orderId')}")
        logger.info(f"Order completed: {response}")

    except BinanceAPIError as exc:
        print(f"✗ Binance API Error [{exc.code}]: {exc.message}")
        logger.error(f"BinanceAPIError: {exc}")
        sys.exit(1)
    except (ConnectionError, TimeoutError) as exc:
        print(f"✗ Network Error: {exc}")
        logger.error(f"Network error: {exc}")
        sys.exit(1)
    except Exception as exc:
        print(f"✗ Unexpected error: {exc}")
        logger.exception("Unexpected error in CLI")
        sys.exit(1)


if __name__ == "__main__":
    main()
