"""Exceptions raised by the Coinlore client."""

from __future__ import annotations

from typing import Any, Optional


class CoinloreError(Exception):
    """Base class for every error this package raises."""


class CoinloreConnectionError(CoinloreError):
    """The API could not be reached, or it did not answer in time."""


class APIError(CoinloreError):
    """The API answered with an error status.

    ``code`` is the API's error code, such as ``coin_not_found``. It is ``None``
    when the response had no error body, for example a proxy error page.
    """

    def __init__(self, status: int, code: Optional[str], message: str, body: Any = None) -> None:
        super().__init__(f"{status} {code}: {message}" if code else f"{status}: {message}")
        self.status = status
        self.code = code
        self.message = message
        self.body = body


class InvalidParameterError(APIError):
    """HTTP 400: a parameter was missing or invalid."""


class NotFoundError(APIError):
    """HTTP 404: the coin, exchange or sector does not exist, or it has no data
    for this request (``technicals_not_available``, ``forecast_not_available``,
    ``price_not_available``). Check ``code`` to tell them apart."""


class RateLimitError(APIError):
    """HTTP 429: too many requests."""


class ServerError(APIError):
    """HTTP 5xx: the API failed to answer the request."""


class DataUnavailableError(ServerError):
    """HTTP 503: the data behind the request is temporarily unavailable."""


def error_for_status(status: int, code: Optional[str], message: str, body: Any = None) -> APIError:
    if status == 400:
        cls = InvalidParameterError
    elif status == 404:
        cls = NotFoundError
    elif status == 429:
        cls = RateLimitError
    elif status == 503:
        cls = DataUnavailableError
    elif status >= 500:
        cls = ServerError
    else:
        cls = APIError
    return cls(status, code, message, body)
