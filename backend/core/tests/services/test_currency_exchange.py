"""
Unit tests for currency exchange service
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
from unittest.mock import patch, Mock
from django.test import override_settings

from core.services.currency_exchange import (
    get_exchange_rate, convert_amount,
    convert_to_base_currency, update_exchange_rates,
    fetch_exchange_rate_from_api
)
from core.models import CurrencyExchangeRate
from core.tests.fixtures.factories import (
    UserFactory, CurrencyExchangeRateFactory
)


@pytest.fixture(autouse=True)
def _clear_rate_cache():
    """Django's cache is not rolled back between tests; clear it so cached
    exchange rates don't leak across cases."""
    from django.core.cache import cache
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
class TestGetExchangeRate:
    """Test exchange rate retrieval"""
    
    def test_same_currency_returns_one(self):
        """Test that same currency returns 1.0"""
        rate = get_exchange_rate('USD', 'USD')
        assert rate == Decimal('1.0')
    
    def test_get_rate_from_database(self):
        """Test getting rate from database"""
        CurrencyExchangeRateFactory(
            from_currency='USD',
            to_currency='EUR',
            rate=Decimal('0.85'),
            date=date.today()
        )
        
        rate = get_exchange_rate('USD', 'EUR', date.today())
        assert rate == Decimal('0.85')
    
    def test_get_rate_from_recent_date(self):
        """Test getting rate from recent date if exact date not found"""
        CurrencyExchangeRateFactory(
            from_currency='USD',
            to_currency='EUR',
            rate=Decimal('0.85'),
            date=date.today() - timedelta(days=2)
        )

        rate = get_exchange_rate('USD', 'EUR', date.today())
        assert rate == Decimal('0.85')

    @override_settings(FINANCE_FX_MAX_AGE_DAYS=60)
    def test_get_rate_from_older_than_seven_days(self):
        """Most-recent-past lookup is no longer capped at 7 days."""
        CurrencyExchangeRateFactory(
            from_currency='USD',
            to_currency='EUR',
            rate=Decimal('0.80'),
            date=date.today() - timedelta(days=45),
        )

        rate = get_exchange_rate('USD', 'EUR', date.today())
        assert rate == Decimal('0.80')

    def test_derive_reverse_rate_when_only_inverse_exists(self):
        """If EUR->USD exists but USD->EUR doesn't, derive 1/inverse."""
        CurrencyExchangeRateFactory(
            from_currency='EUR',
            to_currency='USD',
            rate=Decimal('1.25'),
            date=date.today(),
        )

        rate = get_exchange_rate('USD', 'EUR', date.today())
        # 1 / 1.25 = 0.8
        assert rate == Decimal('0.80000000')

    def test_future_date_uses_latest_past_rate(self):
        """A rate dated before the requested date is used (not ignored)."""
        CurrencyExchangeRateFactory(
            from_currency='USD',
            to_currency='EUR',
            rate=Decimal('0.90'),
            date=date.today() - timedelta(days=1),
        )
        rate = get_exchange_rate('USD', 'EUR', date.today() + timedelta(days=5))
        assert rate == Decimal('0.90')
    
    @patch('core.services.currency_exchange.fetch_exchange_rate_from_api')
    def test_fetch_from_api_when_not_in_db(self, mock_api):
        """Test fetching from API when not in database"""
        mock_api.return_value = Decimal('0.90')
        
        rate = get_exchange_rate('USD', 'EUR', date.today())
        
        # Should fetch from API and save to DB
        assert rate == Decimal('0.90')
        assert CurrencyExchangeRate.objects.filter(
            from_currency='USD',
            to_currency='EUR',
            date=date.today()
        ).exists()


@pytest.mark.django_db
class TestConvertAmount:
    """Test currency conversion"""
    
    def test_same_currency_no_conversion(self):
        """Test that same currency returns same amount"""
        amount = Decimal('100')
        converted = convert_amount(amount, 'USD', 'USD')
        assert converted == amount
    
    def test_convert_with_existing_rate(self):
        """Test conversion with existing exchange rate"""
        CurrencyExchangeRateFactory(
            from_currency='USD',
            to_currency='EUR',
            rate=Decimal('0.85'),
            date=date.today()
        )
        
        amount = Decimal('100')
        converted = convert_amount(amount, 'USD', 'EUR', date.today())
        
        # 100 USD * 0.85 = 85 EUR
        assert converted == Decimal('85.00')


@pytest.mark.django_db
class TestConvertToBaseCurrency:
    """Test conversion to user's base currency"""
    
    def test_convert_to_base_currency(self, test_user):
        """Test converting to user's base currency"""
        # Update existing preferences
        test_user.preferences.default_currency = 'EUR'
        test_user.preferences.save()
        
        CurrencyExchangeRateFactory(
            from_currency='USD',
            to_currency='EUR',
            rate=Decimal('0.85'),
            date=date.today()
        )
        
        amount = Decimal('100')
        converted = convert_to_base_currency(amount, 'USD', test_user, date.today())
        
        # Should convert to EUR (user's base currency)
        assert converted == Decimal('85.00')
    
    def test_convert_same_currency(self, test_user):
        """Test converting when already in base currency"""
        # test_user already has USD as default currency
        
        amount = Decimal('100')
        converted = convert_to_base_currency(amount, 'USD', test_user, date.today())
        
        # Should return same amount
        assert converted == amount
    
    def test_convert_no_preferences(self):
        """Test converting when user has no preferences"""
        user = UserFactory()
        # Don't create preferences
        
        amount = Decimal('100')
        converted = convert_to_base_currency(amount, 'USD', user, date.today())
        
        # Should default to USD
        assert converted == amount
    
    def test_get_exchange_rate_with_none_date(self):
        """Test get_exchange_rate with None date"""
        from core.services.currency_exchange import get_exchange_rate
        from django.utils import timezone
        
        # Should use today's date when None is passed
        rate = get_exchange_rate('USD', 'USD', None)
        assert rate == Decimal('1.0')
    
    @patch('core.services.currency_exchange.fetch_exchange_rate_from_api')
    def test_get_exchange_rate_raises_when_unavailable(self, mock_api):
        from core.services.currency_exchange import ExchangeRateUnavailable

        mock_api.return_value = None
        with pytest.raises(ExchangeRateUnavailable):
            get_exchange_rate('USD', 'EUR', date.today())

    @patch('core.services.currency_exchange.fetch_exchange_rate_from_api')
    def test_stale_rate_is_not_used(self, mock_api):
        mock_api.return_value = None
        CurrencyExchangeRateFactory(
            from_currency='USD', to_currency='EUR', rate=Decimal('0.85'),
            date=date.today() - timedelta(days=90),
        )
        from core.services.currency_exchange import ExchangeRateUnavailable
        with pytest.raises(ExchangeRateUnavailable):
            get_exchange_rate('USD', 'EUR', date.today())

    @patch('core.services.currency_exchange.requests.get')
    def test_fetch_exchange_rate_from_api_success(self, mock_get):
        """Test successful API fetch"""
        from core.services.currency_exchange import fetch_exchange_rate_from_api
        
        # Mock successful API response
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            'rates': {'EUR': 0.85}
        }
        
        rate = fetch_exchange_rate_from_api('USD', 'EUR')
        assert rate == Decimal('0.85')
    
    @patch('core.services.currency_exchange.requests.get')
    def test_fetch_exchange_rate_from_api_failure(self, mock_get):
        """Test API fetch failure"""
        from core.services.currency_exchange import fetch_exchange_rate_from_api
        
        # Mock API failure
        mock_get.side_effect = Exception("Network error")
        
        rate = fetch_exchange_rate_from_api('USD', 'EUR')
        assert rate is None
    
    @patch('core.services.currency_exchange.requests.get')
    def test_fetch_exchange_rate_from_api_invalid_response(self, mock_get):
        """Test API fetch with invalid response"""
        from core.services.currency_exchange import fetch_exchange_rate_from_api
        
        # Mock invalid response
        mock_get.return_value.status_code = 404
        
        rate = fetch_exchange_rate_from_api('USD', 'EUR')
        assert rate is None
    
    @patch('core.services.currency_exchange.requests.get')
    def test_fetch_exchange_rate_from_api_missing_currency(self, mock_get):
        """Test API fetch when currency not in response"""
        from core.services.currency_exchange import fetch_exchange_rate_from_api
        
        # Mock response without target currency
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            'rates': {'GBP': 0.75}  # EUR not in rates
        }
        
        rate = fetch_exchange_rate_from_api('USD', 'EUR')
        assert rate is None

