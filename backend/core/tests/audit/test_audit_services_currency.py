"""
Audit tests for core/services/currency_exchange.py

Network is always mocked (requests.get / fetch_exchange_rate_from_api).
Rate semantics: CurrencyExchangeRate(from=A, to=B, rate=r) means 1 A = r B,
so convert(amount_A) = amount * r.
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
from unittest.mock import patch

from django.core.cache import cache

from core.models import CurrencyExchangeRate
from core.services.currency_exchange import (
    get_exchange_rate, convert_amount, convert_to_base_currency,
    ExchangeRateUnavailable, fetch_exchange_rate_from_api, sum_in_currency,
)
from core.tests.fixtures.factories import CurrencyExchangeRateFactory

API = 'core.services.currency_exchange.fetch_exchange_rate_from_api'


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
class TestDirectionAndInversion:
    def test_direct_rate_multiplies(self):
        # 1 USD = 1310 IQD  ->  100 USD = 131,000 IQD
        CurrencyExchangeRateFactory(from_currency='USD', to_currency='IQD',
                                    rate=Decimal('1310'), date=date.today())
        assert convert_amount(Decimal('100'), 'USD', 'IQD') == Decimal('131000')

    def test_inverse_rate_is_reciprocal_not_same_number(self):
        # Only USD->IQD stored (1310). IQD->USD must be ~1/1310, not 1310.
        # 131,000 IQD * (1/1310) = 100 USD (8-dp rate 0.00076336 -> 100.00016)
        CurrencyExchangeRateFactory(from_currency='USD', to_currency='IQD',
                                    rate=Decimal('1310'), date=date.today())
        usd = convert_amount(Decimal('131000'), 'IQD', 'USD')
        assert usd == pytest.approx(Decimal('100'), abs=Decimal('0.01'))

    def test_same_currency_is_identity_and_needs_no_rate(self):
        with patch(API) as api:
            assert convert_amount(Decimal('12.34'), 'EUR', 'EUR') == Decimal('12.34')
            assert get_exchange_rate('EUR', 'EUR') == Decimal('1.0')
            api.assert_not_called()

    def test_round_trip_is_stable_within_rounding(self):
        # 1 EUR = 1.10 USD ; 500 EUR -> 550 USD -> back through 1/1.10
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('1.10'), date=date.today())
        usd = convert_amount(Decimal('500'), 'EUR', 'USD')
        assert usd == Decimal('550.00')
        eur = convert_amount(usd, 'USD', 'EUR')
        # 1/1.10 = 0.90909091 (8dp) -> 550 * 0.90909091 = 500.0000005
        assert eur == pytest.approx(Decimal('500'), abs=Decimal('0.001'))

    def test_most_recent_past_rate_used_not_future_row(self):
        today = date.today()
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('1.00'), date=today - timedelta(days=10))
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('2.00'), date=today + timedelta(days=10))
        assert get_exchange_rate('EUR', 'USD', today) == Decimal('1.00')

    def test_unavailable_rate_raises_instead_of_one_to_one(self):
        with patch(API, return_value=None):
            with pytest.raises(ExchangeRateUnavailable):
                get_exchange_rate('IQD', 'EGP', date.today())


@pytest.mark.django_db
class TestBaseCurrency:
    def test_convert_to_base_uses_user_default_currency(self, test_user):
        test_user.preferences.default_currency = 'SAR'
        test_user.preferences.save()
        CurrencyExchangeRateFactory(from_currency='USD', to_currency='SAR',
                                    rate=Decimal('3.75'), date=date.today())
        # 200 USD * 3.75 = 750 SAR
        assert convert_to_base_currency(Decimal('200'), 'USD', test_user, date.today()) == Decimal('750.00')


@pytest.mark.django_db
class TestCaching:
    def test_api_rate_persisted_and_cached_second_call_hits_no_network(self):
        with patch(API, return_value=Decimal('0.27')) as api:
            r1 = get_exchange_rate('SAR', 'USD', date.today())
            r2 = get_exchange_rate('SAR', 'USD', date.today())
        assert r1 == r2 == Decimal('0.27')
        assert api.call_count == 1
        assert CurrencyExchangeRate.objects.filter(from_currency='SAR', to_currency='USD').count() == 1

    def test_cache_does_not_mask_a_newer_exact_db_rate(self):
        # Prime cache with an older rate, then insert an exact-date row.
        today = date.today()
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('1.10'), date=today - timedelta(days=3))
        assert get_exchange_rate('EUR', 'USD', today) == Decimal('1.10')
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('1.20'), date=today)
        assert get_exchange_rate('EUR', 'USD', today) == Decimal('1.20')


@pytest.mark.django_db
class TestApiFetch:
    def test_fetch_picks_target_rate_from_base_currency_payload(self):
        class Resp:
            status_code = 200
            def json(self):
                return {'rates': {'USD': 1.0, 'IQD': 1310.5}}
        with patch('core.services.currency_exchange.requests.get', return_value=Resp()) as get:
            assert fetch_exchange_rate_from_api('USD', 'IQD') == Decimal('1310.5')
            # base currency (FROM) is the one placed in the URL
            assert get.call_args[0][0].endswith('/USD')


@pytest.mark.django_db
class TestPrecisionAndFreshness:
    def test_small_rate_survives_db_round_trip(self):
        CurrencyExchangeRate.objects.create(from_currency='IQD', to_currency='USD',
                                            rate=Decimal('0.00076336'), date=date.today())
        # 1,000,000 IQD * 0.00076336 = 763.36 USD ; stored-rate result is 763.00
        usd = convert_amount(Decimal('1000000'), 'IQD', 'USD', date.today())
        assert usd == pytest.approx(Decimal('763.36'), abs=Decimal('0.05'))

    def test_fresher_inverse_beats_stale_direct(self):
        today = date.today()
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('0.80'), date=today - timedelta(days=900))
        CurrencyExchangeRateFactory(from_currency='USD', to_currency='EUR',
                                    rate=Decimal('1.00'), date=today - timedelta(days=1))
        # Fresh data says 1 USD = 1 EUR -> EUR->USD should be 1.0, not 0.80
        assert get_exchange_rate('EUR', 'USD', today) == pytest.approx(Decimal('1.00'), abs=Decimal('0.001'))

    def test_live_rate_not_stored_under_historical_date(self):
        old = date(2020, 1, 15)
        with patch(API, return_value=Decimal('0.27')) as api:
            with pytest.raises(ExchangeRateUnavailable):
                get_exchange_rate('SAR', 'USD', old)
            api.assert_not_called()
        assert not CurrencyExchangeRate.objects.filter(
            from_currency='SAR', to_currency='USD', date=old).exists()


@pytest.mark.django_db
def test_mixed_currency_total_uses_valuation_dates():
    today = date.today()
    CurrencyExchangeRateFactory(from_currency='USD', to_currency='IQD', rate=1500, date=today)
    assert sum_in_currency([
        (Decimal('100'), 'USD', today),
        (Decimal('150000'), 'IQD', today),
    ], 'USD').quantize(Decimal('0.01')) == Decimal('200.00')
