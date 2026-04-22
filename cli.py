#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
  # Market BUY
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit SELL
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000

  # Stop-Limit BUY  (bonus order type)
  python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 65000 --stop-price 64500

Environment variables (required):
  BINANCE_API_KEY     – your Testnet API key
  BINANCE_API_SECRET  – your Testnet API secret

  Or pass them via --api-key / --api-secret flags.
"""

from __future__ import annotations

import argparse
import os
import sys

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logging, get_logger
from bot.orders import place_order
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # --- Credentials (override env vars) ---
    creds = parser.add_argument_group("API credentials (env vars preferred)")
    creds.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY", ""),
        metavar="KEY",
        help="Binance Testnet API key (default: $BINANCE_API_KEY)",
    )
    creds.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET", ""),
        metavar="SECRET",
        help="Binance Testnet API secret (default: $BINANCE_API_SECRET)",
    )

    # --- Order parameters ---
    order = parser.add_argument_group("order parameters")
    order.add_argument(
        "--symbol", required=True, help="Trading pair symbol, e.g. BTCUSDT"
    )
    order.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    order.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT"],
        type=str.upper,
        help="Order type: MARKET, LIMIT, or STOP_LIMIT (bonus)",
    )
    order.add_argument(
        "--quantity", required=True, type=str, help="Order quantity (e.g. 0.001)"
    )
    order.add_argument(
        "--price",
        default=None,
        type=str,
        help="Limit price — required for LIMIT and STOP_LIMIT orders",
    )
    order.add_argument(
        "--stop-price",
        default=None,
        type=str,
        help="Stop/trigger price — required for STOP_LIMIT orders",
    )

    # --- Misc ---
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log level (default: INFO)",
    )

    return parser


def print_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    stop_price: float | None,
) -> None:
    lines = [
        "",
        "─" * 50,
        "  ORDER REQUEST SUMMARY",
        "─" * 50,
        f"  Symbol      : {symbol}",
        f"  Side        : {side}",
        f"  Order Type  : {order_type}",
        f"  Quantity    : {quantity}",
    ]
    if price is not None:
        lines.append(f"  Price       : {price}")
    if stop_price is not None:
        lines.append(f"  Stop Price  : {stop_price}")
    lines.append("─" * 50)
    print("\n".join(lines))


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # Set up logging as early as possible
    setup_logging(args.log_level)
    logger = get_logger("cli")

    # ── Validate credentials ──────────────────────────────────────────
    if not args.api_key or not args.api_secret:
        print(
            "\n[ERROR] API credentials are missing.\n"
            "Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables, "
            "or pass --api-key / --api-secret.\n",
            file=sys.stderr,
        )
        return 1

    # ── Validate inputs ───────────────────────────────────────────────
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        print(f"\n[ERROR] Invalid input: {exc}\n", file=sys.stderr)
        logger.error("Input validation failed: %s", exc)
        return 1

    # ── Print request summary ─────────────────────────────────────────
    print_request_summary(symbol, side, order_type, quantity, price, stop_price)

    # ── Place order ───────────────────────────────────────────────────
    client = BinanceClient(api_key=args.api_key, api_secret=args.api_secret)

    try:
        result = place_order(
            client=client,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except BinanceAPIError as exc:
        print(f"\n[FAILURE] Binance API error {exc.code}: {exc.message}\n", file=sys.stderr)
        logger.error("Order failed — BinanceAPIError %s: %s", exc.code, exc.message)
        return 1
    except Exception as exc:
        print(f"\n[FAILURE] Unexpected error: {exc}\n", file=sys.stderr)
        logger.exception("Unexpected error during order placement")
        return 1

    # ── Print response ────────────────────────────────────────────────
    print(result.summary())
    print("\n[SUCCESS] Order placed successfully on Binance Futures Testnet!\n")
    logger.info("CLI completed successfully for orderId=%s", result.order_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
