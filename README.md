# Binance Futures Testnet Trading Bot

A clean Python CLI application for placing orders on [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com).

Supports **MARKET**, **LIMIT**, and **STOP_MARKET** orders with full input validation, structured logging, and both a direct CLI mode and a guided interactive mode.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py           # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py           # Order placement logic + formatted output
│   ├── validators.py       # Input validation (all rules in one place)
│   └── logging_config.py  # Rotating file + console logger setup
├── cli.py                  # CLI entry point (argparse + interactive mode)
├── logs/
│   ├── market_order_sample.log
│   └── limit_order_sample.log
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Create Testnet Account & API Keys

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (you can use your main Binance account or a GitHub account)
3. Navigate to **API Management** → generate a new key pair
4. Copy your **API Key** and **Secret Key**

### 2. Install Dependencies

```bash
# Python 3.10+ recommended
pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env`:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> ⚠️ Never commit `.env` to version control. Add it to `.gitignore`.

---

## How to Run

### Direct CLI Mode

```bash
# MARKET BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# LIMIT SELL
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3200

# STOP_MARKET SELL (bonus order type)
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000

# Dry-run (validate inputs only, no API call)
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run

# Verbose debug logging
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --log-level DEBUG
```

### Interactive Mode (Bonus UX)

```bash
python cli.py --interactive
```

You'll be guided through each field with live validation feedback:

```
════════════════════════════════════════════════════════
   Binance Futures Testnet — Interactive Order Placer
════════════════════════════════════════════════════════
  (Press Ctrl+C at any time to exit)

  Symbol  [e.g. BTCUSDT]: BTCUSDT
  Side  [BUY / SELL]: BUY
  Order Type  [LIMIT / MARKET / STOP_MARKET]: MARKET
  Quantity  [e.g. 0.01]: 0.01
```

### Full Help

```bash
python cli.py --help
```

---

## Sample Output

```
  Checking testnet connectivity…  ✓

════════════════════════════════════════════════════════
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.01
────────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────────
  Order ID   : 3565368
  Status     : FILLED
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Orig Qty   : 0.01
  Exec Qty   : 0.01
  Avg Price  : 62345.10
  Time (ms)  : 1744624803456
════════════════════════════════════════════════════════
  ✅  Order placed successfully!
```

---

## Logging

All API requests, responses, and errors are logged to `logs/trading_bot.log` (rotating, max 5 MB × 3 backups).

Console shows `INFO` and above by default. Use `--log-level DEBUG` to see raw HTTP payloads.

Log format:
```
2025-04-14T09:00:02 | INFO     | trading_bot.client | Placing order | symbol=BTCUSDT side=BUY type=MARKET qty=0.01
2025-04-14T09:00:03 | INFO     | trading_bot.client | Order placed successfully | orderId=3565368 status=FILLED
```

Sample log files are included in `logs/` for a MARKET order and a LIMIT order.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing API credentials | Clear message + exit |
| Testnet unreachable | Network error + exit |
| Invalid symbol / side / quantity | Validation error, no API call made |
| Binance API error (e.g. insufficient balance) | API error code + message displayed |
| Network timeout / connection failure | Graceful error message + logged |
| Unexpected exception | Full traceback logged to file, clean message to console |

---

## Assumptions

- Only **USDT-M** (linear) perpetual futures are supported (symbols must end with `USDT`).
- **LIMIT** orders use `timeInForce=GTC` by default.
- **STOP_MARKET** orders use `stopPrice` with no limit price (pure stop).
- Quantity and price precision are passed as-is; if Binance rejects due to tick/step size, the API error is surfaced clearly.
- The `.env` file approach is used for credentials instead of command-line flags to avoid secrets appearing in shell history.

---

## Bonus Features Implemented

- ✅ **STOP_MARKET** order type (third order type beyond MARKET and LIMIT)
- ✅ **Interactive mode** with guided prompts, live validation feedback, and re-ask on invalid input
- ✅ **Dry-run flag** for safe testing of validation logic without hitting the API

---

## Requirements

- Python 3.10+
- `requests` — HTTP client
- `python-dotenv` — `.env` file loading

See `requirements.txt` for pinned versions.
- STOP order type requires Binance Algo Order API endpoint 
  (/fapi/v1/order/algo) which is unavailable on the testnet. 
  The code supports STOP type structurally but testnet restricts it.
  For bonus order type, STOP_MARKET was implemented and validated.