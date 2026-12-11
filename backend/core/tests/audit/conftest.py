"""Shared fixtures for the model/serializer calculation audit tests."""
import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def _isolate_exchange_rates(monkeypatch):
    """Never hit the network and never leak cached rates between tests."""
    cache.clear()
    monkeypatch.setattr(
        'core.services.currency_exchange.fetch_exchange_rate_from_api',
        lambda from_currency, to_currency: None,
    )
    yield
    cache.clear()
