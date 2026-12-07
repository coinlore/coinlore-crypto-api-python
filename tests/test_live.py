"""Calls every method against the real API. Run with COINLORE_LIVE=1."""

import os
import unittest

from coinlore_crypto_api import Coinlore, InvalidParameterError, NotFoundError, to_decimal

LIVE = os.environ.get("COINLORE_LIVE") == "1"


@unittest.skipUnless(LIVE, "set COINLORE_LIVE=1 to call the real API")
class LiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = Coinlore(base_url=os.environ.get("COINLORE_BASE_URL", "https://api.coinlore.com"))

    def test_quotes(self):
        quote = self.client.ticker(90)["data"][0]
        self.assertEqual(quote["symbol"], "BTC")
        self.assertGreater(to_decimal(quote["price_usd"]), 0)
        page = self.client.tickers(limit=2)
        self.assertEqual(len(page["data"]), 2)
        self.assertEqual(page["meta"]["next_start"], 2)
        self.assertIn("btc", self.client.price(["btc"], vs=["usd", "eur"])["data"])

    def test_every_route_answers(self):
        calls = {
            "search": lambda c: c.search("bitcoin"),
            "assets": lambda c: c.assets(),
            "coin_info": lambda c: c.coin_info(90),
            "ohlcv": lambda c: c.ohlcv(90, limit=2),
            "history": lambda c: c.history(90, limit=2),
            "sparklines": lambda c: c.sparklines(["bitcoin"], period="24h"),
            "markets": lambda c: c.markets(90),
            "technicals": lambda c: c.technicals(90),
            "forecast": lambda c: c.forecast(90),
            "liquidity": lambda c: c.liquidity(90),
            "performance": lambda c: c.performance(90),
            "social_stats": lambda c: c.social_stats(90),
            "compare": lambda c: c.compare([90, 80], days=30),
            "currencies": lambda c: c.currencies(),
            "convert": lambda c: c.convert("bitcoin", "EUR", "0.5"),
            "sectors": lambda c: c.sectors(),
            "exchanges": lambda c: c.exchanges(),
            "global_market": lambda c: c.global_market(),
            "fear_and_greed": lambda c: c.fear_and_greed(),
            "movers": lambda c: c.movers(),
            "screener": lambda c: c.screener(min_market_cap=1e9, limit=5),
        }
        for name, call in calls.items():
            with self.subTest(name):
                self.assertIn("data", call(self.client))

    def test_sector_and_exchange_from_directories(self):
        sector = self.client.sectors()["data"][0]["id"]
        self.assertIn("data", self.client.sector(sector, limit=2))
        exchange = self.client.exchanges()["data"][0]["id"]
        self.assertIn("data", self.client.exchange(exchange))

    def test_csv(self):
        csv = self.client.get_csv("coin/ohlcv", coin=90, limit=2)
        self.assertTrue(csv.startswith("time,"))
        self.assertEqual(len(csv.strip().splitlines()), 3)

    def test_errors(self):
        with self.assertRaises(NotFoundError) as caught:
            self.client.coin_info(999999999)
        self.assertEqual(caught.exception.code, "coin_not_found")
        with self.assertRaises(InvalidParameterError):
            self.client.tickers(limit=0)


if __name__ == "__main__":
    unittest.main()
