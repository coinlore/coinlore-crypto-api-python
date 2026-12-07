"""Python client for the Coinlore cryptocurrency API v2."""

from ._version import __version__
from .client import DEFAULT_BASE_URL, Coinlore, to_decimal
from .errors import (
    APIError,
    CoinloreConnectionError,
    CoinloreError,
    DataUnavailableError,
    InvalidParameterError,
    NotFoundError,
    RateLimitError,
    ServerError,
)

__all__ = [
    "APIError",
    "Coinlore",
    "CoinloreConnectionError",
    "CoinloreError",
    "DataUnavailableError",
    "DEFAULT_BASE_URL",
    "InvalidParameterError",
    "NotFoundError",
    "RateLimitError",
    "ServerError",
    "__version__",
    "to_decimal",
]
