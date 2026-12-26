"""Explicit DI and owned read scopes; not a container or authentication system."""
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import datetime
import sqlite3
from typing import Callable, Iterator, Protocol


@dataclass(frozen=True)
class Price:
    minor: int
    currency: str

    def __post_init__(self):
        if type(self.minor) is not int or self.minor < 0:
            raise ValueError('price requires nonnegative integer minor units')
        if self.currency not in {'USD', 'EUR'}:
            raise ValueError('fixture supports only USD and EUR')


class Prices(Protocol):
    def get(self, sku: str) -> Price: ...


@dataclass(frozen=True)
class Quote:
    sku: str
    quantity: int
    total: Price
    generated_at: datetime


def unchanged(subtotal: int) -> int:
    return subtotal


@dataclass(frozen=True)
class QuoteService:
    prices: Prices
    clock: Callable[[], datetime]
    discount: Callable[[int], int] = unchanged

    def quote(self, sku: str, quantity: int) -> Quote:
        if not sku or type(quantity) is not int or quantity <= 0:
            raise ValueError('a SKU and positive integer quantity are required')
        price = self.prices.get(sku)
        subtotal = price.minor * quantity
        total = self.discount(subtotal)
        if type(total) is not int or not 0 <= total <= subtotal:
            raise ValueError('discount must return integer minor units within subtotal')
        now = self.clock()
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError('clock must return an aware datetime')
        return Quote(sku, quantity, Price(total, price.currency), now)


class SqlitePrices:
    def __init__(self, connection: sqlite3.Connection, tenant: str):
        if not tenant:
            raise ValueError('trusted caller must provide a nonempty tenant')
        self.connection = connection
        self.tenant = tenant

    def get(self, sku: str) -> Price:
        row = self.connection.execute(
            'SELECT minor, currency FROM prices WHERE tenant = ? AND sku = ?',
            (self.tenant, sku),
        ).fetchone()
        if row is None:
            raise LookupError(sku)
        return Price(*row)


class RecordingPrices:
    """A decorator: retain the same contract while observing reads."""
    def __init__(self, inner: Prices):
        self.inner = inner
        self.reads: list[str] = []

    def get(self, sku: str) -> Price:
        self.reads.append(sku)
        return self.inner.get(sku)


@contextmanager
def request_service(
    database: str,
    tenant: str,
    clock: Callable[[], datetime],
    discount: Callable[[int], int] = unchanged,
    connect: Callable[[str], sqlite3.Connection] = sqlite3.connect,
) -> Iterator[QuoteService]:
    """Own one connection; caller owns supplied clock, policy and connect function.

    Tenant is already authenticated/authorized by the trusted caller. This fixture
    does not authenticate requests. The yielded service must not escape the scope.
    """
    with ExitStack() as cleanup:
        connection = connect(database)
        cleanup.callback(connection.close)  # Register before further construction.
        prices = SqlitePrices(connection, tenant)
        yield QuoteService(prices, clock, discount)
