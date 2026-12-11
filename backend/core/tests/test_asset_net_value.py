"""
Tests for Asset.net_value with a linked debt in a different currency.

net_value = current_value - linked_debt.remaining_amount, but the debt may be
in a different currency and must be converted into the asset's currency first.
"""
import pytest
from decimal import Decimal
from datetime import date

from core.tests.fixtures.factories import (
    AssetFactory, DebtFactory, CurrencyExchangeRateFactory,
)


@pytest.mark.django_db
class TestAssetNetValue:
    def test_same_currency_subtracts_directly(self, test_user):
        debt = DebtFactory(
            user=test_user, currency='USD',
            total_amount=Decimal('5000'), remaining_amount=Decimal('5000'),
        )
        asset = AssetFactory(
            user=test_user, currency='USD',
            current_value=Decimal('20000'), linked_debt=debt,
        )
        assert asset.net_value == Decimal('15000')

    def test_different_currency_is_converted_before_subtracting(self, test_user):
        # Debt is in EUR, asset in USD. 1 EUR = 1.10 USD.
        CurrencyExchangeRateFactory(
            from_currency='EUR', to_currency='USD',
            rate=Decimal('1.10'), date=date.today(),
        )
        debt = DebtFactory(
            user=test_user, currency='EUR',
            total_amount=Decimal('10000'), remaining_amount=Decimal('10000'),
        )
        asset = AssetFactory(
            user=test_user, currency='USD',
            current_value=Decimal('20000'), linked_debt=debt,
        )
        # 10000 EUR -> 11000 USD; 20000 - 11000 = 9000
        assert asset.net_value == Decimal('9000.00')

    def test_no_linked_debt_returns_current_value(self, test_user):
        asset = AssetFactory(
            user=test_user, currency='USD',
            current_value=Decimal('7500'), linked_debt=None,
        )
        assert asset.net_value == Decimal('7500')

    def test_can_show_negative_equity(self, test_user):
        debt = DebtFactory(
            user=test_user, currency='USD',
            total_amount=Decimal('50000'), remaining_amount=Decimal('50000'),
        )
        asset = AssetFactory(
            user=test_user, currency='USD',
            current_value=Decimal('20000'), linked_debt=debt,
        )
        assert asset.net_value == Decimal('-30000')
