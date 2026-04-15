"""
Logging configuration for the trading bot.
Outputs structured logs to both console and a rotating log file.
"""

import logging
import logging.handlers
import os
from datetime import datetime

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")


def setup_logging(level: str = "INFO") -> logging.Logger:
    """
    Configure root logger with:
      - Console handler  (WARNING+ only, human-readable)
      - Rotating file handler (DEBUG+, full structured detail)
    """
    os.makedirs(LOG_DIR, exist_ok=True)

    numeric_level = getattr(logging, level.upper(), logging.INFO)

    root = logging.getLogger("trading_bot")
    root.setLevel(logging.DEBUG)  # capture everything; handlers filter

    # ── File handler ──────────────────────────────────────────────────────────
    file_fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_fmt)

    # ── Console handler ───────────────────────────────────────────────────────
    console_fmt = logging.Formatter(
        fmt="%(levelname)-8s %(message)s",
    )
    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(console_fmt)

    if not root.handlers:
        root.addHandler(file_handler)
        root.addHandler(console_handler)

    root.info("=" * 60)
    root.info("Trading Bot session started — %s", datetime.utcnow().isoformat())
    root.info("Log file: %s", os.path.abspath(LOG_FILE))
    root.info("=" * 60)

    return root


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the 'trading_bot' namespace."""
    return logging.getLogger(f"trading_bot.{name}")
