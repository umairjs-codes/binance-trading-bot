# Binance Futures Testnet Trading Bot

A clean, well-structured Python CLI application for placing orders on the **Binance Futures Testnet (USDT-M)**.

---

## Features

- Place **MARKET** and **LIMIT** orders on Binance Futures Testnet
- Supports both **BUY** and **SELL** sides
- Bonus: **STOP_LIMIT** order type included
- Structured CLI via `argparse` with full input validation
- Clear output: request summary + response details (orderId, status, executedQty, avgPrice)
- Rotating log file (`logs/trading_bot.log`) capturing all requests, responses, and errors
- Layered code: separate `client`, `orders`, `validators`, and `cli` modules

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic + OrderResult dataclass
│   ├── validators.py      # Input validation helpers
│   └── logging_config.py  # Structured logging to console + rotating file
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Auto-created on first run
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Register on Binance Futures Testnet

1. Go to <https://testnet.binancefuture.com>
2. Log in with your GitHub account
3. Navigate to **API Management** and create a new API key pair
4. Copy your **API Key** and **Secret Key**

### 2. Clone / download this project

```bash
git clone <repo-url>
cd trading_bot
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> Python 3.8+ required. Only `requests` is needed — no heavy SDK dependencies.

### 4. Set your credentials

**Option A — Environment variables (recommended):**

```bash
export BINANCE_API_KEY="your_testnet_api_key_here"
export BINANCE_API_SECRET="your_testnet_api_secret_here"
```

On Windows (PowerShell):
```powershell
$env:BINANCE_API_KEY = "your_testnet_api_key_here"
$env:BINANCE_API_SECRET = "your_testnet_api_secret_here"
```

**Option B — CLI flags:**

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET ...
```

---

## How to Run

### Market Order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

**Expected output:**
```
──────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
  Symbol      : BTCUSDT
  Side        : BUY
  Order Type  : MARKET
  Quantity    : 0.001
──────────────────────────────────────────────────

──────────────────────────────────────────────────
  ORDER CONFIRMATION
──────────────────────────────────────────────────
  Order ID       : 3885314
  Client Order ID: web_abc123
  Symbol         : BTCUSDT
  Side           : BUY
  Type           : MARKET
  Original Qty   : 0.001
  Executed Qty   : 0.001
  Avg Price      : 65432.10
  Status         : FILLED
──────────────────────────────────────────────────

[SUCCESS] Order placed successfully on Binance Futures Testnet!
```

---

### Limit Order (SELL)

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3200
```

---

### Stop-Limit Order (BUY) — Bonus

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type STOP_LIMIT \
  --quantity 0.001 \
  --price 65000 \
  --stop-price 64500
```

> The order triggers when the market price hits `--stop-price`, then places a limit order at `--price`.

---

### View debug logs

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
```

All logs (including DEBUG) are always written to `logs/trading_bot.log`.

---

## Full CLI Reference

```
usage: trading_bot [-h] [--api-key KEY] [--api-secret SECRET]
                   --symbol SYMBOL --side {BUY,SELL}
                   --type {MARKET,LIMIT,STOP_LIMIT}
                   --quantity QUANTITY [--price PRICE]
                   [--stop-price STOP_PRICE]
                   [--log-level {DEBUG,INFO,WARNING,ERROR}]

Options:
  --symbol        Trading pair (e.g. BTCUSDT, ETHUSDT)
  --side          BUY or SELL
  --type          MARKET | LIMIT | STOP_LIMIT
  --quantity      Order quantity (e.g. 0.001)
  --price         Limit price — required for LIMIT and STOP_LIMIT
  --stop-price    Trigger price — required for STOP_LIMIT
  --log-level     Console verbosity (default: INFO)
  --api-key       Override $BINANCE_API_KEY
  --api-secret    Override $BINANCE_API_SECRET
```

---

## Logging

Logs are written to `logs/trading_bot.log` (auto-created). The file rotates at 5 MB and keeps 3 backups.

Each log entry includes:
- Timestamp
- Log level
- Module name
- Message (API request params, response body, errors)

API signatures are **redacted** (`***`) in logs for security.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing credentials | Clear error message, exit code 1 |
| Invalid symbol/side/type | Validation error with guidance, exit code 1 |
| Missing price for LIMIT | Validation error, exit code 1 |
| Binance API error (e.g. -1121 Invalid symbol) | Prints Binance error code + message, logs full response |
| Network timeout / connection refused | Exception caught, logged, exit code 1 |

---

## Assumptions

- All orders are placed on **Binance Futures Testnet** (`https://testnet.binancefuture.com`), not mainnet.
- The default `timeInForce` for LIMIT and STOP_LIMIT orders is `GTC` (Good Till Cancelled).
- Quantity precision should match the symbol's lot size. If Binance rejects the order with `-1111 Precision is over the maximum`, reduce decimal places on `--quantity`.
- The Testnet occasionally resets balances and order history; this is expected behaviour.
- No position management (open/close/cancel) is included — this bot only **places** new orders.

- STOP_LIMIT orders are not supported by the Binance Demo Trading environment
  (demo-fapi.binance.com). The feature is fully implemented in code but cannot
  be executed on this environment. It would work on the official testnet
  (testnet.binancefuture.com) which was unavailable at time of submission.

---

## Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP client for Binance REST API |

No third-party Binance SDK is used — all API calls are plain REST with HMAC-SHA256 signing.
