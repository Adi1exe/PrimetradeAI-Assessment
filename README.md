# Trading Bot — Binance Futures Testnet (USDT-M)

A clean, production-structured Python CLI for placing orders on the [Binance Futures Testnet](https://testnet.binancefuture.com).

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, requests, error handling)
│   ├── orders.py          # Order placement logic (MARKET, LIMIT, STOP_MARKET)
│   ├── validators.py      # Input validation with clear error messages
│   └── logging_config.py  # Structured logging to file + console
├── cli.py                 # CLI entry point (argparse)
├── logs/                  # Auto-created on first run
│   └── trading_bot_YYYYMMDD.log
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Visit [testnet.binancefuture.com](https://testnet.binancefuture.com) and log in with GitHub
2. Go to **API Management** → Generate a new key pair
3. Copy your **API Key** and **Secret Key**

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

> Python 3.8+ required. Only external dependency is `requests`.

### 3. Set Credentials

**Option A — environment variables (recommended):**
```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

**Option B — inline flags:**
```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET ...
```

---

## How to Run

### Market BUY
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Limit SELL
```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.05 --price 3200.00
```

### Stop-Market SELL (bonus order type)
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 63000
```

### Dry Run (validate without placing)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --dry-run
```

### All flags
```
--symbol        Trading pair (e.g., BTCUSDT, ETHUSDT)
--side          BUY or SELL
--type          MARKET | LIMIT | STOP_MARKET
--quantity      Order quantity
--price         Limit price (required for LIMIT)
--stop-price    Stop price (required for STOP_MARKET)
--tif           Time in force: GTC | IOC | FOK  (default: GTC, LIMIT only)
--dry-run       Validate and print summary without placing
--api-key       Overrides BINANCE_API_KEY env var
--api-secret    Overrides BINANCE_API_SECRET env var
```

---

## Sample Output

```
╔══════════════════════════════════════════════════╗
║        Binance Futures Testnet Trading Bot       ║
║              USDT-M Perpetuals                   ║
╚══════════════════════════════════════════════════╝

── Order Request Summary ──────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
───────────────────────────────────────────────

── Order Response ─────────────────────────────
  Order ID     : 4751839210
  Client OID   : web_xyz123abc
  Symbol       : BTCUSDT
  Side         : BUY
  Type         : MARKET
  Status       : FILLED
  Orig Qty     : 0.001
  Executed Qty : 0.001
  Avg Price    : 65432.10
  Time in Force: GTC
───────────────────────────────────────────────

✓ Order placed successfully! orderId=4751839210
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log`.

- **DEBUG** level: full API request params (signature masked) and raw response body
- **INFO** level: order placement events and success confirmations
- **ERROR** level: API errors, network failures, unexpected exceptions

Console output only shows WARNING and above (errors); detailed info lives in the log file.

---

## Assumptions

- Only USDT-M perpetual futures are supported (testnet endpoint: `/fapi/v1/`)
- Hedge Mode is **not** used; all orders use `positionSide=BOTH` (the default)
- For LIMIT orders, `timeInForce` defaults to `GTC` (Good Till Cancelled)
- `quantity` precision requirements vary by symbol; if Binance rejects with `-1111`, reduce decimal places
- No position management (open/close/query) — this bot only places new orders

---

## Bonus Feature

`STOP_MARKET` order type is supported as the third order type:

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 63000
```

This places a market sell that triggers when the price hits `--stop-price`, useful as a stop-loss.
