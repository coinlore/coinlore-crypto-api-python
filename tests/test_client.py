import io
import ssl
import json
import unittest
import urllib.error
import urllib.parse
from decimal import Decimal

from coinlore_crypto_api import (
    APIError,
    Coinlore,
    CoinloreConnectionError,
    CoinloreError,
    DataUnavailableError,
    InvalidParameterError,
    NotFoundError,
    RateLimitError,
    ServerError,
    __version__,
    to_decimal,
)


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class FakeTransport:
    """Stands in for urllib.request.urlopen and records each request."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request, timeout=None, **options):
        self.requests.append((request, timeout))
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        status, body = response
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        if isinstance(body, str):
            body = body.encode("utf-8")
        if status >= 400:
            raise urllib.error.HTTPError(request.full_url, status, "error", {}, io.BytesIO(body))
        return FakeResponse(body)

    def url(self, index=-1):
        return self.requests[index][0].full_url

    def query(self, index=-1):
        return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.url(index)).query))


def client_with(*responses, **options):
    client = Coinlore(**options)
    transport = FakeTransport(*responses)
    client._urlopen = transport
    client._sleep = lambda seconds: None
    return client, transport


def http_error(status, code=None, message="failed"):
    body = {"error": {"code": code, "message": message}} if code else "<html>Bad Gateway</html>"
    return (status, body)


class RequestTests(unittest.TestCase):
    def test_ticker_builds_url_and_returns_json(self):
        body = {"data": [{"id": "90", "price_usd": "48277.551052632"}], "meta": {"synced_at": None}}
        client, transport = client_with((200, body))
        self.assertEqual(client.ticker([90, 80], currencies=["EUR", "GBP"]), body)
        self.assertEqual(
            transport.url(), "https://api.coinlore.com/api/v2/ticker/?id=90,80&currencies=EUR,GBP"
        )

    def test_none_values_are_left_out(self):
        client, transport = client_with((200, {"data": []}))
        client.ohlcv(90)
        self.assertEqual(transport.url(), "https://api.coinlore.com/api/v2/coin/ohlcv/?coin=90")

    def test_route_paths_and_parameter_names(self):
        cases = [
            (lambda c: c.price("btc,eth", vs=["usd", "eur"], include=["market_cap"]), "price", {"ids": "btc,eth", "vs": "usd,eur", "include": "market_cap"}),
            (lambda c: c.search("bitcoin", include_market=True), "search", {"q": "bitcoin", "include": "market"}),
            (lambda c: c.history(90, interval="30m", limit=10), "coin/history", {"id": "90", "interval": "30m", "limit": "10"}),
            (lambda c: c.sparklines(["bitcoin", 80], period="30d"), "sparklines", {"ids": "bitcoin,80", "period": "30d"}),
            (lambda c: c.forecast(90), "coin/forecast", {"id": "90"}),
            (lambda c: c.liquidity(90), "coin/liquidity", {"id": "90"}),
            (lambda c: c.compare([90, "ethereum"], days=30), "compare", {"ids": "90,ethereum", "days": "30"}),
            (lambda c: c.convert("bitcoin", "EUR", "0.5"), "convert", {"from": "bitcoin", "to": "EUR", "amount": "0.5"}),
            (lambda c: c.sector("defi", start=100, limit=50), "sector", {"id": "defi", "start": "100", "limit": "50"}),
            (lambda c: c.exchange(5), "exchange", {"id": "5"}),
            (lambda c: c.global_market(), "global", {}),
            (lambda c: c.fear_and_greed(), "fear-and-greed", {}),
            (lambda c: c.movers(sort="7d"), "movers", {"sort": "7d"}),
            (lambda c: c.screener(max_rsi=30, rating="bullish"), "screener", {"max_rsi": "30", "rating": "bullish", "start": "0", "limit": "20"}),
        ]
        for call, path, query in cases:
            with self.subTest(path=path):
                client, transport = client_with((200, {"data": {}}))
                call(client)
                self.assertTrue(transport.url().startswith(f"https://api.coinlore.com/api/v2/{path}/"))
                self.assertEqual(transport.query(), query)

    def test_unwrapped_routes_are_wrapped(self):
        client, _ = client_with((200, {"id": "90", "rating": "sell"}), (200, {"data": {"id": "90"}}))
        self.assertEqual(client.technicals(90), {"data": {"id": "90", "rating": "sell"}})
        self.assertEqual(client.performance(90), {"data": {"id": "90"}})

    def test_numbers_are_sent_without_exponents(self):
        client, transport = client_with((200, {"data": {}}), (200, {"data": {}}), (200, {"data": {}}))
        client.convert(90, "usd", 0.00001)
        self.assertEqual(transport.query()["amount"], "0.00001")
        client.convert(90, "usd", Decimal("1.50"))
        self.assertEqual(transport.query()["amount"], "1.5")
        client.screener(min_volume=1e9)
        self.assertEqual(transport.query()["min_volume"], "1000000000")

    def test_headers(self):
        client, transport = client_with((200, {"data": {}}), user_agent="my-bot/2", api_key="secret")
        client.global_market()
        request = transport.requests[0][0]
        self.assertEqual(request.get_header("User-agent"), f"coinlore-crypto-api-python/{__version__} my-bot/2")
        self.assertEqual(request.get_header("X-api-key"), "secret")
        self.assertEqual(transport.requests[0][1], 10.0)

    def test_base_url_and_csv(self):
        client, transport = client_with((200, "time,open\r\n"), base_url="http://localhost:8080/")
        self.assertEqual(client.get_csv("coin/ohlcv", coin=90, limit=2), "time,open\r\n")
        self.assertEqual(transport.url(), "http://localhost:8080/api/v2/coin/ohlcv/?coin=90&limit=2&format=csv")


class ErrorTests(unittest.TestCase):
    def test_error_codes_map_to_exceptions(self):
        cases = [
            (400, "invalid_parameter", InvalidParameterError),
            (404, "coin_not_found", NotFoundError),
            (404, "forecast_not_available", NotFoundError),
            (405, "method_not_allowed", APIError),
            (500, "internal_error", ServerError),
        ]
        for status, code, cls in cases:
            with self.subTest(code=code):
                client, _ = client_with(http_error(status, code, "Nope."))
                with self.assertRaises(cls) as caught:
                    client.coin_info(1)
                self.assertEqual((caught.exception.status, caught.exception.code), (status, code))
                self.assertEqual(caught.exception.message, "Nope.")
                self.assertIsInstance(caught.exception, CoinloreError)

    def test_non_json_error_body(self):
        client, _ = client_with(http_error(502), http_error(502), http_error(502))
        with self.assertRaises(ServerError) as caught:
            client.global_market()
        self.assertEqual(caught.exception.code, None)
        self.assertEqual(caught.exception.message, "HTTP 502")

    def test_invalid_json_success_body(self):
        client, _ = client_with((200, "not json"))
        with self.assertRaises(CoinloreError):
            client.global_market()


class RetryTests(unittest.TestCase):
    def test_retries_then_succeeds(self):
        client, transport = client_with(
            http_error(503, "data_unavailable"), urllib.error.URLError("reset"), (200, {"data": {"ok": True}})
        )
        self.assertEqual(client.global_market(), {"data": {"ok": True}})
        self.assertEqual(len(transport.requests), 3)

    def test_gives_up_after_max_retries(self):
        client, transport = client_with(*[http_error(503, "data_unavailable")] * 3)
        with self.assertRaises(DataUnavailableError):
            client.global_market()
        self.assertEqual(len(transport.requests), 3)

    def test_retry_after_is_respected(self):
        client = Coinlore()
        waits = []
        client._sleep = waits.append
        calls = []

        def raise_with_header(request, timeout=None, **options):
            calls.append(request)
            if len(calls) == 1:
                raise urllib.error.HTTPError(request.full_url, 429, "error", {"Retry-After": "3"}, io.BytesIO(b"{}"))
            return FakeResponse(b'{"data": {}}')

        client._urlopen = raise_with_header
        client.global_market()
        self.assertEqual(waits, [3.0])

    def test_rate_limit_error_without_retries(self):
        client, _ = client_with(http_error(429, "rate_limited"), max_retries=0)
        with self.assertRaises(RateLimitError):
            client.global_market()

    def test_client_errors_are_not_retried(self):
        client, transport = client_with(http_error(404, "coin_not_found"))
        with self.assertRaises(NotFoundError):
            client.ticker(999999)
        self.assertEqual(len(transport.requests), 1)

    def test_certificate_errors_are_not_retried(self):
        error = urllib.error.URLError(ssl.SSLCertVerificationError("unable to get local issuer certificate"))
        client, transport = client_with(error, error, error)
        with self.assertRaises(CoinloreConnectionError) as caught:
            client.global_market()
        self.assertEqual(len(transport.requests), 1)
        self.assertIn("certifi", str(caught.exception))

    def test_connection_error(self):
        client, _ = client_with(*[TimeoutError("timed out")] * 3)
        with self.assertRaises(CoinloreConnectionError):
            client.global_market()


class PaginationTests(unittest.TestCase):
    def test_iter_tickers_follows_next_start(self):
        client, transport = client_with(
            (200, {"data": [{"id": "1"}, {"id": "2"}], "meta": {"next_start": 2}}),
            (200, {"data": [{"id": "3"}], "meta": {"next_start": None}}),
        )
        self.assertEqual([q["id"] for q in client.iter_tickers(page_size=2)], ["1", "2", "3"])
        self.assertEqual(transport.query(1), {"start": "2", "limit": "2"})

    def test_pagination_stops_if_next_start_does_not_advance(self):
        client, transport = client_with((200, {"data": [{"id": "1"}], "meta": {"next_start": 0}}))
        self.assertEqual(len(list(client.iter_screener(max_rsi=30))), 1)
        self.assertEqual(len(transport.requests), 1)

    def test_iter_sector(self):
        client, transport = client_with((200, {"data": [{"id": "5"}], "meta": {"next_start": None}}))
        self.assertEqual(list(client.iter_sector("defi")), [{"id": "5"}])
        self.assertEqual(transport.query(), {"id": "defi", "start": "0", "limit": "100"})


class DecimalTests(unittest.TestCase):
    def test_to_decimal(self):
        self.assertEqual(to_decimal("48277.551052632"), Decimal("48277.551052632"))
        self.assertEqual(to_decimal("3.4418712619083136e+17"), Decimal("3.4418712619083136e+17"))
        self.assertIsNone(to_decimal(None))
        self.assertIsNone(to_decimal("n/a"))
        self.assertIsNone(to_decimal("NaN"))
        self.assertIsNone(to_decimal(True))


if __name__ == "__main__":
    unittest.main()
