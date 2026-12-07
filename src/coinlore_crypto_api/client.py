"""Client for the Coinlore cryptocurrency API v2 (https://www.coinlore.com/cryptocurrency-data-api)."""

from __future__ import annotations

import json
import random
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal
from typing import Any, Callable, Dict, Iterable, Iterator, Mapping, Optional, Union

from ._version import __version__
from .errors import CoinloreConnectionError, CoinloreError, error_for_status

DEFAULT_BASE_URL = "https://api.coinlore.net"

Response = Dict[str, Any]
CoinId = Union[int, str]
Ids = Union[CoinId, Iterable[CoinId]]
Number = Union[int, float, Decimal, str]

# Statuses worth retrying: the request is safe to repeat and the cause is usually brief.
_RETRY_STATUSES = frozenset({429, 502, 503, 504})


class Coinlore:
    """Client for the Coinlore API v2.

    Every method returns the decoded JSON response: a dict with ``data`` and,
    for most routes, ``meta``. Prices, volumes, supplies and percentage changes
    are decimal strings, exactly as the API sends them, so no precision is lost.
    Use :func:`coinlore_crypto_api.to_decimal` to turn one into a :class:`~decimal.Decimal`.

    >>> from coinlore_crypto_api import Coinlore
    >>> client = Coinlore()
    >>> client.ticker(90)["data"][0]["price_usd"]  # doctest: +SKIP
    '48277.551052632'

    :param base_url: API host, without a trailing ``/api/v2``.
    :param timeout: Seconds to wait for each response.
    :param max_retries: Extra attempts after a connection error or an HTTP 429,
        502, 503 or 504 response. Set 0 to disable retries.
    :param api_key: Optional key, sent as ``X-API-Key``. The public API needs none.
    :param user_agent: Text added to the ``User-Agent`` header, such as your
        application's name.
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        *,
        timeout: float = 10.0,
        max_retries: int = 2,
        api_key: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self.api_key = api_key
        agent = f"coinlore-crypto-api-python/{__version__}"
        self.user_agent = f"{agent} {user_agent}" if user_agent else agent
        self._ssl_context = _ssl_context()
        # Replaceable for tests; same signature as urllib.request.urlopen.
        self._urlopen: Callable[..., Any] = urllib.request.urlopen
        self._sleep: Callable[[float], None] = time.sleep

    def __repr__(self) -> str:
        return f"Coinlore(base_url={self.base_url!r})"

    # ------------------------------------------------------------------ coins and quotes

    def price(self, ids: Ids, vs: Optional[Ids] = None, include: Optional[Ids] = None) -> Response:
        """Prices for up to 100 coins by ID, slug or symbol.

        ``data`` is keyed by each identifier as given. Unknown identifiers are
        listed in ``meta["not_found"]`` instead of raising.

        :param vs: Up to 10 currency codes, default USD. ``btc`` is supported.
        :param include: Any of ``market_cap``, ``volume_24h`` and ``change_24h``.
        """
        return self.get("price", ids=ids, vs=vs, include=include)

    def search(self, query: str, include_market: bool = False) -> Response:
        """Coins matching a name, symbol, slug or token contract address,
        best match first (up to 20).

        :param include_market: Add ``price_usd`` and ``percent_change_24h``.
        """
        return self.get("search", q=query, include="market" if include_market else None)

    def assets(self) -> Response:
        """The asset directory."""
        return self.get("assets")

    def ticker(self, ids: Ids, currency: Optional[str] = None, currencies: Optional[Ids] = None) -> Response:
        """Quotes for up to 100 coin IDs, in request order.

        :param currency: Add ``price``, ``market_cap`` and ``volume_24h`` in this
            currency, such as ``"EUR"``.
        :param currencies: Add a ``prices`` object for up to 10 currencies.
            Use either ``currency`` or ``currencies``.
        """
        return self.get("ticker", id=ids, currency=currency, currencies=currencies)

    def tickers(
        self,
        start: int = 0,
        limit: int = 100,
        currency: Optional[str] = None,
        currencies: Optional[Ids] = None,
    ) -> Response:
        """One page of quotes for all coins, by rank. ``limit`` is 1-100.
        ``meta["next_start"]`` is the next page's ``start``, or ``None`` at the end."""
        return self.get("tickers", start=start, limit=limit, currency=currency, currencies=currencies)

    def iter_tickers(
        self,
        page_size: int = 100,
        currency: Optional[str] = None,
        currencies: Optional[Ids] = None,
    ) -> Iterator[Dict[str, Any]]:
        """Every coin's quote, fetching pages as needed."""
        return self._paginate(
            lambda start: self.tickers(start, page_size, currency=currency, currencies=currencies)
        )

    def coin_info(self, coin_id: CoinId) -> Response:
        """Coin details, links, supply, price milestones, sectors and contracts."""
        return self.get("coin/info", id=coin_id)

    def ohlcv(self, coin_id: CoinId, limit: Optional[int] = None) -> Response:
        """Daily USD candles, newest first. ``limit`` is 1-365 (default 365)."""
        return self.get("coin/ohlcv", coin=coin_id, limit=limit)

    def history(self, coin_id: CoinId, interval: Optional[str] = None, limit: Optional[int] = None) -> Response:
        """USD prices over the last 24 hours, oldest first.

        :param interval: ``"1h"`` (default, up to 24 points) or ``"30m"`` (up to 48).
        """
        return self.get("coin/history", id=coin_id, interval=interval, limit=limit)

    def sparklines(self, ids: Ids, period: Optional[str] = None) -> Response:
        """Chart-ready USD price series for up to 20 coins.

        :param period: ``"24h"``, ``"7d"`` (default), ``"30d"``, ``"90d"`` or ``"1y"``.
        """
        return self.get("sparklines", ids=ids, period=period)

    def markets(self, coin_id: CoinId) -> Response:
        """Up to 50 markets for a coin, highest USD volume first."""
        return self.get("coin/markets", id=coin_id)

    def technicals(self, coin_id: CoinId, interval: Optional[str] = None) -> Response:
        """The daily technical rating, signal counts and indicators.

        Raises :class:`NotFoundError` with code ``technicals_not_available``
        when the coin has no current snapshot.
        """
        return _wrapped(self.get("coin/technicals", id=coin_id, interval=interval))

    def forecast(self, coin_id: CoinId) -> Response:
        """Model price projections: tomorrow, 7 days and coming years.

        Forecasts are model output, not guaranteed prices. Raises
        :class:`NotFoundError` with code ``forecast_not_available`` when the coin
        has none.
        """
        return self.get("coin/forecast", id=coin_id)

    def liquidity(self, coin_id: CoinId) -> Response:
        """Liquidity rating, active exchange and market counts, and data quality."""
        return self.get("coin/liquidity", id=coin_id)

    def performance(self, coin_id: CoinId) -> Response:
        """7d, 30d, 90d, 1y and YTD returns, ATH drawdown and 30-day volatility."""
        return _wrapped(self.get("performance", id=coin_id))

    def social_stats(self, coin_id: CoinId) -> Response:
        """Reddit and Twitter statistics."""
        return self.get("coin/social_stats", id=coin_id)

    def compare(self, ids: Ids, days: Optional[int] = None) -> Response:
        """Compare 2 to 5 coins: returns, volatility, drawdown, correlation and
        a normalized chart. ``days`` is 7-365 (default 90)."""
        return self.get("compare", ids=ids, days=days)

    # ------------------------------------------------------------------ currencies

    def currencies(self) -> Response:
        """Supported currency codes and their rates per USD."""
        return self.get("currencies")

    def convert(self, from_: CoinId, to: CoinId, amount: Optional[Number] = None) -> Response:
        """Convert an amount of a coin to another coin or a fiat currency.

        :param from_: Coin ID or slug.
        :param to: Coin ID, slug, or a currency code from :meth:`currencies`.
        :param amount: Positive amount, default 1. Pass a string or
            :class:`~decimal.Decimal` to keep exact precision.
        """
        return self.get("convert", **{"from": from_, "to": to, "amount": amount})

    # ------------------------------------------------------------------ sectors

    def sectors(self) -> Response:
        """Every sector with its member count, market cap, volume and change."""
        return self.get("sectors")

    def sector(self, sector_id: str, start: int = 0, limit: int = 100) -> Response:
        """One page of a sector's member quotes, by market cap. ``limit`` is 1-100."""
        return self.get("sector", id=sector_id, start=start, limit=limit)

    def iter_sector(self, sector_id: str, page_size: int = 100) -> Iterator[Dict[str, Any]]:
        """Every member quote of a sector, fetching pages as needed."""
        return self._paginate(lambda start: self.sector(sector_id, start, page_size))

    # ------------------------------------------------------------------ exchanges

    def exchanges(self) -> Response:
        """The exchange directory."""
        return self.get("exchanges")

    def exchange(self, exchange_id: CoinId) -> Response:
        """Exchange details and up to 100 trading pairs."""
        return self.get("exchange", id=exchange_id)

    # ------------------------------------------------------------------ market overview

    def global_market(self) -> Response:
        """Total market cap and volume, dominance and 24-hour changes."""
        return self.get("global")

    def fear_and_greed(self) -> Response:
        """The Crypto Fear & Greed Index (0-100) from alternative.me."""
        return self.get("fear-and-greed")

    def movers(self, sort: Optional[str] = None) -> Response:
        """Up to 20 biggest winners and losers. ``sort`` is ``"1h"``, ``"24h"``
        (default) or ``"7d"``."""
        return self.get("movers", sort=sort)

    def screener(
        self,
        *,
        min_rsi: Optional[Number] = None,
        max_rsi: Optional[Number] = None,
        min_volume: Optional[Number] = None,
        min_market_cap: Optional[Number] = None,
        category: Optional[str] = None,
        rating: Optional[str] = None,
        sort: Optional[str] = None,
        order: Optional[str] = None,
        start: int = 0,
        limit: int = 20,
    ) -> Response:
        """Coins matching every given filter. Bounds are inclusive.

        :param category: Sector slug from :meth:`sectors`.
        :param rating: ``bullish``, ``bearish``, or an exact daily rating such
            as ``neutral`` or ``strong_buy``.
        :param sort: ``market_cap`` (default), ``volume``, ``volume_change`` or ``rsi``.
        :param order: ``desc`` (default) or ``asc``.
        """
        return self.get(
            "screener",
            min_rsi=min_rsi,
            max_rsi=max_rsi,
            min_volume=min_volume,
            min_market_cap=min_market_cap,
            category=category,
            rating=rating,
            sort=sort,
            order=order,
            start=start,
            limit=limit,
        )

    def iter_screener(self, page_size: int = 100, **filters: Any) -> Iterator[Dict[str, Any]]:
        """Every coin matching the filters of :meth:`screener`, fetching pages as needed."""
        return self._paginate(lambda start: self.screener(start=start, limit=page_size, **filters))

    # ------------------------------------------------------------------ raw access

    def get(self, path: str, **params: Any) -> Response:
        """GET any v2 route and return its decoded JSON.

        ``path`` is relative to ``/api/v2/``, such as ``"coin/info"``. Lists are
        sent comma-separated and ``None`` values are left out, so this also
        works for routes added after this release.
        """
        body = self._request(path, params)
        try:
            data = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise CoinloreError(f"The API returned invalid JSON for {path}") from exc
        if not isinstance(data, dict):
            raise CoinloreError(f"The API returned unexpected JSON for {path}")
        return data

    def get_csv(self, path: str, **params: Any) -> str:
        """GET a route as CSV text. Supported by ``price``, ``tickers``,
        ``coin/ohlcv`` and ``coin/history``.

        >>> client.get_csv("coin/ohlcv", coin=90, limit=30)  # doctest: +SKIP
        """
        params["format"] = "csv"
        return self._request(path, params).decode("utf-8")

    # ------------------------------------------------------------------ internals

    def _paginate(self, fetch: Callable[[int], Response]) -> Iterator[Dict[str, Any]]:
        start: Optional[int] = 0
        while start is not None:
            page = fetch(start)
            yield from page.get("data") or []
            next_start = (page.get("meta") or {}).get("next_start")
            # Guard against a page that would not move forward.
            start = next_start if isinstance(next_start, int) and next_start > start else None

    def _url(self, path: str, params: Mapping[str, Any]) -> str:
        query = {}
        for key, value in params.items():
            encoded = _encode_param(value)
            if encoded is not None:
                query[key] = encoded
        url = f"{self.base_url}/api/v2/{path.strip('/')}/"
        if query:
            url += "?" + urllib.parse.urlencode(query, safe=",")
        return url

    def _request(self, path: str, params: Mapping[str, Any]) -> bytes:
        url = self._url(path, params)
        headers = {"Accept": "application/json, text/csv", "User-Agent": self.user_agent}
        if self.api_key:
            headers["X-API-Key"] = self.api_key

        attempt = 0
        while True:
            request = urllib.request.Request(url, headers=headers, method="GET")
            options: Dict[str, Any] = {"timeout": self.timeout}
            if self._ssl_context is not None:
                options["context"] = self._ssl_context
            try:
                with self._urlopen(request, **options) as response:
                    return response.read()
            except urllib.error.HTTPError as exc:
                body = _read_error_body(exc)
                if exc.code in _RETRY_STATUSES and attempt < self.max_retries:
                    self._sleep(_retry_delay(attempt, exc.headers.get("Retry-After") if exc.headers else None))
                    attempt += 1
                    continue
                raise _api_error(exc.code, body) from None
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                reason = getattr(exc, "reason", exc)
                if isinstance(reason, ssl.SSLCertVerificationError):
                    # Retrying cannot fix a missing CA bundle, so fail at once.
                    raise CoinloreConnectionError(
                        f"Could not verify the TLS certificate of {self.base_url}: {reason}. "
                        "Your Python has no trusted CA certificates: run `pip install certifi`, "
                        "or on macOS run the Install Certificates command of your Python install."
                    ) from exc
                if attempt < self.max_retries:
                    self._sleep(_retry_delay(attempt, None))
                    attempt += 1
                    continue
                raise CoinloreConnectionError(f"Could not reach {self.base_url}: {reason}") from exc


def to_decimal(value: Any) -> Optional[Decimal]:
    """Turn an API decimal string (or number) into a :class:`~decimal.Decimal`.

    Returns ``None`` for ``None`` and for values that are not numbers.

    >>> to_decimal("48277.551052632")
    Decimal('48277.551052632')
    >>> to_decimal(None) is None
    True
    """
    if value is None or isinstance(value, bool):
        return None
    try:
        result = Decimal(str(value))
    except ArithmeticError:
        return None
    return result if result.is_finite() else None


def _ssl_context() -> Optional[ssl.SSLContext]:
    # Some Python installs (python.org builds on macOS) ship without CA certificates.
    # Use certifi's bundle when it is installed; otherwise Python's default applies.
    try:
        import certifi
    except ImportError:
        return None
    return ssl.create_default_context(cafile=certifi.where())


def _wrapped(body: Response) -> Response:
    # /coin/technicals/ and /performance/ return their fields at the top level, unlike
    # every other v2 route. Wrap them so every method returns the same shape, and keep
    # working if the API starts wrapping them itself.
    return body if "data" in body else {"data": body}


def _encode_param(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float, Decimal)):
        return _plain_number(value)
    if isinstance(value, str):
        return value
    if isinstance(value, Iterable):
        parts = [_encode_param(item) for item in value]
        return ",".join(part for part in parts if part is not None)
    return str(value)


def _plain_number(value: Union[int, float, Decimal]) -> str:
    # The API accepts plain decimals only, so never send exponents such as 1e-05.
    if isinstance(value, int):
        return str(value)
    number = Decimal(repr(value)) if isinstance(value, float) else value
    if not number.is_finite():
        raise ValueError(f"Cannot send {value!r} to the API")
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _read_error_body(exc: urllib.error.HTTPError) -> bytes:
    try:
        return exc.read()
    except Exception:  # The body is optional; the status alone is enough.
        return b""
    finally:
        exc.close()


def _api_error(status: int, body: bytes) -> CoinloreError:
    decoded: Any = None
    code: Optional[str] = None
    message = f"HTTP {status}"
    try:
        decoded = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        pass
    error = decoded.get("error") if isinstance(decoded, dict) else None
    if isinstance(error, dict):
        code = error.get("code") if isinstance(error.get("code"), str) else None
        if isinstance(error.get("message"), str):
            message = error["message"]
    return error_for_status(status, code, message, decoded)


def _retry_delay(attempt: int, retry_after: Optional[str]) -> float:
    if retry_after:
        try:
            return min(30.0, max(0.0, float(retry_after)))
        except ValueError:
            pass
    return min(8.0, 0.5 * 2**attempt) * (0.5 + random.random() / 2)
