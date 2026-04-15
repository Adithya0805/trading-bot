"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Supports two modes:
  1. Direct flags    — pass all arguments inline (scriptable / CI-friendly)
  2. Interactive     — guided prompts with validation feedback (bonus UX)

Usage examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.01
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT  --quantity 0.1 --price 3200
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000
  python cli.py --interactive
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient, BinanceClientError, BinanceNetworkError
from bot.logging_config import setup_logging, get_logger
from bot.orders import place_order
from bot.validators import (
    validate_symbol, validate_side, validate_order_type,
    validate_quantity, validate_price, validate_stop_price,
    VALID_ORDER_TYPES, VALID_SIDES,
)

load_dotenv()

# ── Logger setup ──────────────────────────────────────────────────────────────
logger = get_logger("cli")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _prompt(label: str, validator, *args, hint: str = "") -> str:
    """Interactive prompt with inline validation and re-ask on failure."""
    while True:
        suffix = f"  [{hint}]" if hint else ""
        try:
            raw = input(f"  {label}{suffix}: ").strip()
            return validator(raw, *args)
        except ValueError as exc:
            print(f"    ⚠  {exc}")


def _load_credentials() -> tuple[str, str]:
    """Load API credentials from environment. Abort with clear message if missing."""
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print("\n  ❌  Missing credentials.")
        print("  Set BINANCE_API_KEY and BINANCE_API_SECRET in a .env file or as environment variables.")
        print("  See README.md → Setup for instructions.\n")
        logger.error("API credentials not found in environment.")
        sys.exit(1)

    return api_key, api_secret


# ── Interactive mode ──────────────────────────────────────────────────────────

def interactive_mode(client: BinanceFuturesClient, dry_run: bool = False) -> None:
    """Guided prompt-based order placement with live input validation."""

    print("\n" + "═" * 56)
    print("   Binance Futures Testnet — Interactive Order Placer")
    print("═" * 56)
    print("  (Press Ctrl+C at any time to exit)\n")

    symbol = _prompt("Symbol", validate_symbol, hint="e.g. BTCUSDT")

    sides = " / ".join(sorted(VALID_SIDES))
    side = _prompt("Side", validate_side, hint=sides)

    types = " / ".join(sorted(VALID_ORDER_TYPES))
    order_type = _prompt("Order Type", validate_order_type, hint=types)

    quantity = _prompt("Quantity", validate_quantity, hint="e.g. 0.01")

    price = None
    stop_price = None

    if order_type == "LIMIT":
        price = _prompt("Limit Price", validate_price, order_type, hint="e.g. 60000")

    if order_type == "STOP_MARKET":
        stop_price = _prompt("Stop Price", validate_stop_price, order_type, hint="e.g. 58000")

    place_order(
        client=client,
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
        dry_run=dry_run,
    )


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
Examples:
  # Market buy
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

  # Limit sell
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3200

  # Stop-market sell (bonus order type)
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000

  # Dry-run (validate only, no API call)
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run

  # Interactive guided mode
  python cli.py --interactive
        """,
    )

    parser.add_argument("--symbol",    type=str, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side",      type=str, help="BUY or SELL")
    parser.add_argument("--type",      type=str, dest="order_type", help="MARKET | LIMIT | STOP_MARKET")
    parser.add_argument("--quantity",  type=str, help="Order quantity")
    parser.add_argument("--price",     type=str, default=None, help="Limit price (LIMIT orders)")
    parser.add_argument("--stop-price",type=str, default=None, dest="stop_price", help="Stop price (STOP_MARKET orders)")
    parser.add_argument("--dry-run",   action="store_true", help="Validate inputs only — do not send order")
    parser.add_argument("--interactive", "-i", action="store_true", help="Use guided interactive prompts")
    parser.add_argument("--log-level", type=str, default="INFO",
                        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        help="Console log verbosity (default: INFO)")

    return parser


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Initialise logging first
    setup_logging(level=args.log_level)
    logger.info("CLI args: %s", vars(args))

    # Load credentials
    api_key, api_secret = _load_credentials()

    # Build client
    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
    except BinanceClientError as exc:
        print(f"\n  ❌  Client initialisation failed: {exc}\n")
        sys.exit(1)

    # Connectivity check
    print("\n  Checking testnet connectivity…", end="", flush=True)
    try:
        ok = client.ping()
    except BinanceNetworkError as exc:
        print(f"\n  ❌  Cannot reach testnet: {exc}\n")
        logger.error("Connectivity check failed: %s", exc)
        sys.exit(1)

    if not ok:
        print("\n  ❌  Testnet unreachable. Check your internet connection.\n")
        sys.exit(1)

    print("  ✓\n")

    # Route to mode
    try:
        if args.interactive:
            interactive_mode(client, dry_run=args.dry_run)

        else:
            # Require all core flags in non-interactive mode
            missing = [
                flag for flag, val in [
                    ("--symbol", args.symbol),
                    ("--side", args.side),
                    ("--type", args.order_type),
                    ("--quantity", args.quantity),
                ]
                if not val
            ]
            if missing:
                parser.error(
                    f"The following arguments are required in non-interactive mode: "
                    f"{', '.join(missing)}\n"
                    f"Use --interactive for guided prompts."
                )

            success = place_order(
                client=client,
                symbol=args.symbol,
                side=args.side,
                order_type=args.order_type,
                quantity=args.quantity,
                price=args.price,
                stop_price=args.stop_price,
                dry_run=args.dry_run,
            )
            sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        print("\n\n  Session cancelled by user.\n")
        logger.info("Session cancelled by user (KeyboardInterrupt).")
        sys.exit(0)


if __name__ == "__main__":
    main()
