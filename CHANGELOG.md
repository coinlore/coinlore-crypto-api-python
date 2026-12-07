# Changelog

## 1.0.0

First release, for the CoinLore API v2. Install with `pip install coinlore-crypto-api` and import `coinlore_crypto_api`. The v1 SDK (`pip install coinlore`) is a separate package for the v1 API, and both can be installed side by side.

- `Coinlore` client for every v2 route, including forecasts, liquidity, technicals, screener, compare, sectors and fear and greed.
- No dependencies; Python 3.10+.
- Typed exceptions for API error codes, retries for temporary failures, and iterators for paginated routes.
- `to_decimal()` for exact prices, and `get_csv()` for CSV output.
