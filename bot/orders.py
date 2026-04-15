"""
Order placement logic and result formatting.

Separates business logic from CLI and HTTP layers.
"""

from typing import Optional

from bot.client import BinanceFuturesClient, BinanceAPIError, BinanceNetworkError
from bot.logging_config import get_logger
from bot.validators import validate_all

logger = get_logger("orders")


# ── Result display ────────────────────────────────────────────────────────────

def _print_divider(char: str = "─", width: int = 56) -> None:
    print(char * width)


def print_order_request(params: dict) -> None:
    """Pretty-print the order request summary to stdout."""
    _print_divider("═")
    print("  ORDER REQUEST SUMMARY")
    _print_divider()
    print(f"  Symbol     : {params['symbol']}")
    print(f"  Side       : {params['side']}")
    print(f"  Type       : {params['order_type']}")
    print(f"  Quantity   : {params['quantity']}")
    if params.get("price"):
        print(f"  Price      : {params['price']}")
    if params.get("stop_price"):
        print(f"  Stop Price : {params['stop_price']}")
    _print_divider()


def print_order_response(response: dict) -> None:
    """Pretty-print the Binance order response to stdout."""
    print("  ORDER RESPONSE")
    _print_divider()
    print(f"  Order ID   : {response.get('orderId', 'N/A')}")
    print(f"  Status     : {response.get('status', 'N/A')}")
    print(f"  Symbol     : {response.get('symbol', 'N/A')}")
    print(f"  Side       : {response.get('side', 'N/A')}")
    print(f"  Type       : {response.get('type', 'N/A')}")
    print(f"  Orig Qty   : {response.get('origQty', 'N/A')}")
    print(f"  Exec Qty   : {response.get('executedQty', 'N/A')}")

    avg_price = response.get("avgPrice") or response.get("price") or "N/A"
    print(f"  Avg Price  : {avg_price}")

    if response.get("stopPrice"):
        print(f"  Stop Price : {response['stopPrice']}")

    print(f"  Time (ms)  : {response.get('updateTime', 'N/A')}")
    _print_divider("═")


# ── Core order function ───────────────────────────────────────────────────────

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
    dry_run: bool = False,
) -> bool:
    """
    Validate inputs, display request summary, place the order, display response.

    Returns True on success, False on any error.

    Parameters
    ----------
    dry_run : if True, skip actual API call (useful for testing validation only).
    """
    # 1. Validate
    try:
        params = validate_all(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\n  ❌  Validation Error: {exc}\n")
        return False

    # 2. Show request summary
    print()
    print_order_request(params)

    if dry_run:
        print("  ⚠️  DRY RUN — no order sent to the exchange.\n")
        logger.info("Dry-run mode: order not sent.")
        return True

    # 3. Place order
    try:
        response = client.place_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params.get("price"),
            stop_price=params.get("stop_price"),
        )
    except BinanceAPIError as exc:
        logger.error("API error while placing order: %s", exc)
        print(f"  ❌  API Error [{exc.code}]: {exc.message}\n")
        return False
    except BinanceNetworkError as exc:
        logger.error("Network error: %s", exc)
        print(f"  ❌  Network Error: {exc}\n")
        return False
    except Exception as exc:
        logger.exception("Unexpected error: %s", exc)
        print(f"  ❌  Unexpected Error: {exc}\n")
        return False

    # 4. Show response
    print_order_response(response)
    print("  ✅  Order placed successfully!\n")
    return True
