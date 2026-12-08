# Free Crypto API for Python – CoinLore SDK

[![PyPI version](https://img.shields.io/pypi/v/coinlore-crypto-api.svg)](https://pypi.org/project/coinlore-crypto-api/)
[![Python versions](https://img.shields.io/pypi/pyversions/coinlore-crypto-api.svg)](https://pypi.org/project/coinlore-crypto-api/)
[![Tests](https://github.com/coinlore/coinlore-crypto-api-python/actions/workflows/tests.yml/badge.svg)](https://github.com/coinlore/coinlore-crypto-api-python/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/coinlore/coinlore-crypto-api-python/blob/main/LICENSE)
[![API v2](https://img.shields.io/badge/API-v2-orange.svg)](https://www.coinlore.com/cryptocurrency-data-api)
[![API key: not required](https://img.shields.io/badge/API%20key-not%20required-brightgreen.svg)](https://www.coinlore.com/cryptocurrency-data-api)

**Free Crypto API for Python. 15,000+ cryptocurrencies. 26 endpoints. No API key or registration required for public API access.**

The official Python SDK for the free [CoinLore Cryptocurrency API](https://www.coinlore.com/cryptocurrency-data-api) (v2). Access live cryptocurrency prices, historical market data, market capitalization, trading volume and advanced crypto analytics for 15,000+ cryptocurrencies.

[API documentation](https://www.coinlore.com/cryptocurrency-data-api) · [MCP server for AI assistants](https://www.coinlore.com/crypto-mcp-server) · [CoinLore website](https://www.coinlore.com) · [Changelog](https://github.com/coinlore/coinlore-crypto-api-python/blob/main/CHANGELOG.md) · [Report an issue](https://github.com/coinlore/coinlore-crypto-api-python/issues)

## Installation

```bash
pip install coinlore-crypto-api
```

Requires Python 3.10 or later. Tested on Python 3.10 to 3.14.

## Quick start

```python
from coinlore_crypto_api import Coinlore

client = Coinlore()

# Get Bitcoin and Ethereum prices
prices = client.price(["bitcoin", "ethereum"])
print(prices["data"]["bitcoin"]["prices"]["USD"])   # '48277.551052632'

# Get historical Bitcoin prices: the last 30 daily candles
print(client.ohlcv(90, limit=30))

# Get technical analysis
print(client.technicals(90))
```

No API key or configuration required.

Every method returns the API's JSON as a dict with `data` and, for most routes, `meta`, which holds sync times, pagination and sources. Coins can be named by slug or symbol in `price()`, `search()`, `compare()` and `convert()`. Other methods take CoinLore's numeric coin ID (Bitcoin is `90`, Ethereum `80`), which `price()` and `search()` return.

Prices, market caps, volumes, supplies and percentage changes arrive as decimal strings, exactly as the API reports them. Counts, ranks, scores and analytics such as returns, volatility and indicator values are JSON numbers. Use `to_decimal()` to do arithmetic on the decimal strings:

```python
from coinlore_crypto_api import to_decimal

btc = client.ticker(90)["data"][0]
to_decimal(btc["price_usd"])   # Decimal('48277.551052632')
```

> This SDK supports CoinLore API v2. The existing [v1 SDK](https://github.com/coinlore/Python-Cryptocurrency-API-CoinLore) (`pip install coinlore`) remains available, and both packages can be installed side by side.

## Features

- **Live cryptocurrency prices**: Bitcoin, Ethereum, Solana and thousands of altcoins, in USD, BTC and 10+ fiat currencies.
- **Historical market data**: daily OHLCV candles, price history and sparklines.
- **Technical analysis**: RSI, indicators and daily technical ratings.
- **Price predictions**: short-term and long-term model-based forecasts.
- **Exchange data**: trading pairs, volumes, liquidity ratings and market information.
- **Crypto market analytics**: market dominance, the Fear & Greed Index, sectors, performance comparisons and cryptocurrency screening.
- **Zero runtime dependencies**: Python 3.10+ standard library only. If `certifi` is installed, the client uses its CA certificates.
- **Decimal precision**: keep the exact values the API reports with Python's `Decimal`.
- **Reliable requests**: automatic retries, structured exceptions and pagination iterators.

## Endpoint coverage

| Category | Features |
| --- | --- |
| Cryptocurrency prices | Live quotes, market caps, trading volumes, prices in 10+ fiat currencies, conversion |
| Historical data | Daily OHLCV candles, intraday prices for the last 24 hours, sparklines |
| Technical analysis | RSI, MACD, moving averages and daily technical ratings |
| Price predictions | Short-term and long-term forecasts |
| Market analytics | Fear & Greed Index, market dominance, top gainers and losers |
| Research tools | Screener, coin comparisons, performance and volatility |
| Exchange data | Trading pairs, liquidity ratings, exchange information |
| Asset discovery | Search by name, symbol or contract address, sectors, asset directory |

## Use cases

- Cryptocurrency portfolio trackers and dashboards
- Trading bots and quantitative research
- Cryptocurrency price alerts and market monitoring
- Financial data analysis with Pandas, NumPy and Jupyter
- AI agents and cryptocurrency research applications
- Historical price analysis and strategy backtesting
- Cryptocurrency screeners and market research tools
- Crypto websites and financial applications

## AI assistants (MCP)

Working with an AI assistant or agent instead of code? The free [CoinLore MCP server](https://www.coinlore.com/crypto-mcp-server) connects Claude, Cursor, VS Code and other Model Context Protocol clients to the same market data, with 27 read-only tools and no API key. Add this server URL to your client:

```
https://mcp.coinlore.com/mcp
```

See the [MCP server documentation](https://www.coinlore.com/crypto-mcp-server) for setup in each client.

## Examples

```python
# Prices by slug, symbol or ID, in several currencies
client.price(["bitcoin", "eth", 90], vs=["usd", "eur"], include=["change_24h"])

# Full quotes: price, market cap, volume, supply and 1h/24h/7d changes
client.ticker([90, 80])

# Find a coin by name or token contract address
client.search("solana")
client.search("0xdac17f958d2ee523a2206206994597c13d831ec7")

# Every coin's quote, 100 per request
for quote in client.iter_tickers():
    print(quote["rank"], quote["symbol"], quote["price_usd"])

# Daily candles, newest first, and the last 24 hours of prices
client.ohlcv(90, limit=30)
client.history(90, interval="30m")

# Coin details, markets, technicals, forecast and liquidity
client.coin_info(90)
client.markets(90)
client.technicals(90)       # daily rating: strong_buy ... strong_sell
client.forecast(90)         # model projections, not guaranteed prices
client.liquidity(90)        # rating and data quality

# Compare coins and convert amounts
client.compare([90, "ethereum"], days=90)
client.convert("bitcoin", "EUR", "0.25")

# Market overview
client.global_market()
client.fear_and_greed()
client.movers(sort="24h")

# Oversold large caps with a bullish rating
for coin in client.iter_screener(max_rsi=30, min_market_cap=1_000_000_000, rating="bullish"):
    print(coin["symbol"], coin["rsi_14"])
```

## Methods

| Method | Route |
| --- | --- |
| `price(ids, vs=None, include=None)` | `/api/v2/price/` |
| `search(query, include_market=False)` | `/api/v2/search/` |
| `assets()` | `/api/v2/assets/` |
| `ticker(ids, currency=None, currencies=None)` | `/api/v2/ticker/` |
| `tickers(start=0, limit=100, ...)`, `iter_tickers(page_size=100, ...)` | `/api/v2/tickers/` |
| `coin_info(coin_id)` | `/api/v2/coin/info/` |
| `ohlcv(coin_id, limit=None)` | `/api/v2/coin/ohlcv/` |
| `history(coin_id, interval=None, limit=None)` | `/api/v2/coin/history/` |
| `sparklines(ids, period=None)` | `/api/v2/sparklines/` |
| `markets(coin_id)` | `/api/v2/coin/markets/` |
| `technicals(coin_id, interval=None)` | `/api/v2/coin/technicals/` |
| `forecast(coin_id)` | `/api/v2/coin/forecast/` |
| `liquidity(coin_id)` | `/api/v2/coin/liquidity/` |
| `performance(coin_id)` | `/api/v2/performance/` |
| `social_stats(coin_id)` | `/api/v2/coin/social_stats/` |
| `compare(ids, days=None)` | `/api/v2/compare/` |
| `currencies()` | `/api/v2/currencies/` |
| `convert(from_, to, amount=None)` | `/api/v2/convert/` |
| `sectors()` | `/api/v2/sectors/` |
| `sector(sector_id, start=0, limit=100)`, `iter_sector(sector_id)` | `/api/v2/sector/` |
| `exchanges()` | `/api/v2/exchanges/` |
| `exchange(exchange_id)` | `/api/v2/exchange/` |
| `global_market()` | `/api/v2/global/` |
| `fear_and_greed()` | `/api/v2/fear-and-greed/` |
| `movers(sort=None)` | `/api/v2/movers/` |
| `screener(...)`, `iter_screener(page_size=100, ...)` | `/api/v2/screener/` |

Lists can be given as Python lists or comma-separated strings. Numbers can be `int`, `float`, `Decimal` or strings. Pass `Decimal` or strings for exact amounts.

`get(path, **params)` calls any v2 route, including ones added after this release. `get_csv(path, **params)` returns CSV text from routes that support it (`price`, `tickers`, `coin/ohlcv`, `coin/history`):

```python
client.get("coin/info", id=90)
csv_text = client.get_csv("coin/ohlcv", coin=90, limit=365)
```

## Errors

```python
from coinlore_crypto_api import Coinlore, NotFoundError, CoinloreError

client = Coinlore()
try:
    client.forecast(12345)
except NotFoundError as error:
    print(error.code)  # coin_not_found or forecast_not_available
except CoinloreError as error:
    print("Request failed:", error)
```

| Exception | When |
| --- | --- |
| `InvalidParameterError` | HTTP 400, a missing or invalid parameter |
| `NotFoundError` | HTTP 404: unknown coin, exchange or sector, or no data such as `technicals_not_available` |
| `RateLimitError` | HTTP 429 |
| `DataUnavailableError` | HTTP 503, data temporarily unavailable |
| `ServerError` | Other HTTP 5xx |
| `APIError` | Base of the above; has `status`, `code`, `message` and `body` |
| `CoinloreConnectionError` | The API could not be reached or did not answer in time |
| `CoinloreError` | Base of every exception here |

Connection errors and HTTP 429, 502, 503 and 504 responses are retried twice with backoff, following `Retry-After` when sent. Other errors are raised at once.

## Data freshness and fair use

Prices are refreshed every few minutes, not tick by tick, and responses can be cached briefly on the way to you. Quote responses include `meta["synced_at"]`, the time of the price snapshot they come from. Daily data such as OHLCV candles, technical ratings and forecasts update once a day.

The public API has no monthly request quotas. Fair-use and rate limits may apply: keep to around one request per second, cache results you reuse, and avoid polling the same route more often than the data changes. Requests that hit a rate limit raise `RateLimitError` after the client's automatic retries.

## Options

```python
client = Coinlore(
    base_url="https://api.coinlore.net",  # the default
    timeout=10.0,          # seconds per request
    max_retries=2,         # 0 disables retries
    user_agent="my-app/1.0",
)
```

Requests go to the official API host, `https://api.coinlore.net`. Change `base_url` only to route requests through your own proxy or mirror.

If requests fail with `CERTIFICATE_VERIFY_FAILED`, your Python has no trusted CA certificates. This is common with python.org builds on macOS. Run `pip install certifi`, which the client uses automatically when it is installed, or run the *Install Certificates* command that comes with your Python.

## Development

```bash
pip install -e .                                       # the package, editable
python -m unittest discover -s tests                   # offline tests
COINLORE_LIVE=1 python -m unittest tests.test_live     # calls the real API
```

## License

MIT
