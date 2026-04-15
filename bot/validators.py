"""
Input validation for CLI arguments.
Raises ValueError with human-readable messages on bad input.
"""

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP"}

# Common Binance Futures USDT-M pairs (non-exhaustive guard list)
SYMBOL_SUFFIX = "USDT"


def validate_symbol(symbol: str) -> str:
    """Normalise and basic-check a futures symbol (e.g. BTCUSDT)."""
    symbol = symbol.strip().upper()
    if len(symbol) < 5:
        raise ValueError(
            f"Symbol '{symbol}' looks too short. "
            f"Expected format like BTCUSDT or ETHUSDT."
        )
    if not symbol.endswith(SYMBOL_SUFFIX):
        raise ValueError(
            f"Symbol '{symbol}' must end with 'USDT' for USDT-M futures."
        )
    return symbol


def validate_side(side: str) -> str:
    """Validate order side — must be BUY or SELL."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Side '{side}' is invalid. Choose from: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type — MARKET, LIMIT, or STOP_MARKET."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type '{order_type}' is invalid. "
            f"Choose from: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str) -> str:
    """Validate quantity — must be a positive number."""
    try:
        qty = Decimal(str(quantity))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0 (got {qty}).")
    # Return as string to pass cleanly to the API
    return str(qty)


def validate_price(price: Optional[str], order_type: str) -> Optional[str]:
    """Validate price — required for LIMIT only; ignored for MARKET and STOP_MARKET."""
    if order_type in ("MARKET", "STOP_MARKET"):
        return None

    # LIMIT needs a price
    if price is None or str(price).strip() == "":
        raise ValueError(
            f"Price is required for {order_type} orders."
        )
    try:
        p = Decimal(str(price))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be greater than 0 (got {p}).")
    return str(p)


def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[str]:
    """Validate stop price — only required for STOP_MARKET orders."""
    if order_type not in ("STOP_MARKET", "STOP"):
        return None
    if stop_price is None or str(stop_price).strip() == "":
        raise ValueError("Stop price is required for STOP_MARKET orders.")
    try:
        sp = Decimal(str(stop_price))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")
    if sp <= 0:
        raise ValueError(f"Stop price must be greater than 0 (got {sp}).")
    return str(sp)


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> dict:
    """
    Run all validators and return a clean dict of validated parameters.
    Raises ValueError on the first failure encountered.
    """
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, order_type.upper()),
        "stop_price": validate_stop_price(stop_price, order_type.upper()),
    }
