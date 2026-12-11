"""
Tests for debt_analysis currency-consistent aggregation.
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta

from django.core.cache import cache

from core.services.debt_analysis import (
    get_debt_summary, suggest_debt_payoff_strategy,
    calculate_debt_payoff_timeline,
)
from core.tests.fixtures.factories import DebtFactory, CurrencyExchangeRateFactory


@pytest.fixture(autouse=True)
def _clear_rate_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
class TestGetDebtSummary:
    def test_totals_converted_to_base_currency(self, test_user):
        # Base USD. One USD debt, one IQD debt.
        CurrencyExchangeRateFactory(
            from_currency='IQD', to_currency='USD',
            rate=Decimal('0.0007'), date=date.today(),
        )
        DebtFactory(
            user=test_user, currency='USD',
            total_amount=Decimal('1000'), remaining_amount=Decimal('1000'),
            monthly_payment=None,
        )
        DebtFactory(
            user=test_user, currency='IQD',
            total_amount=Decimal('1000000'), remaining_amount=Decimal('1000000'),
            monthly_payment=None,
        )
        summary = get_debt_summary(test_user)
        # 1000 USD + (1,000,000 IQD * 0.0007 = 700 USD) = 1700, NOT 1,001,000
        assert summary['total_remaining'] == pytest.approx(1700.0, abs=1.0)

    def test_completion_percentage_not_distorted_by_rate_date(self, test_user):
        # A single fully-unpaid debt should read 0% paid regardless of rates.
        CurrencyExchangeRateFactory(
            from_currency='EUR', to_currency='USD',
            rate=Decimal('1.10'), date=date.today(),
        )
        DebtFactory(
            user=test_user, currency='EUR',
            total_amount=Decimal('5000'), remaining_amount=Decimal('5000'),
            monthly_payment=None,
        )
        summary = get_debt_summary(test_user)
        assert summary['total_paid'] == pytest.approx(0.0, abs=0.5)
        assert summary['completion_percentage'] == pytest.approx(0.0, abs=0.5)


@pytest.mark.django_db
class TestSnowballOrder:
    def test_snowball_ranks_in_base_currency(self, test_user):
        """A large IQD balance that is small once converted should be paid first."""
        CurrencyExchangeRateFactory(
            from_currency='IQD', to_currency='USD',
            rate=Decimal('0.00005'), date=date.today(),
        )
        usd_debt = DebtFactory(
            user=test_user, name='USD debt', currency='USD',
            total_amount=Decimal('100'), remaining_amount=Decimal('100'),
            due_date=date.today() + timedelta(days=10),
        )
        iqd_debt = DebtFactory(
            user=test_user, name='IQD debt', currency='IQD',
            total_amount=Decimal('1000000'), remaining_amount=Decimal('1000000'),
            due_date=date.today() + timedelta(days=10),
        )
        result = suggest_debt_payoff_strategy(test_user)
        step3 = next(s for s in result['steps'] if s['step'] == 3)
        order = [d['id'] for d in step3['recommended_order']]
        # IQD 1,000,000 * 0.00005 = 50 USD < 100 USD -> IQD paid first.
        assert order[0] == iqd_debt.id


@pytest.mark.django_db
class TestPayoffTimeline:
    def test_timeline_advances_dates_safely(self, test_user):
        debt = DebtFactory(
            user=test_user, currency='USD',
            total_amount=Decimal('1000'), remaining_amount=Decimal('1000'),
            monthly_payment=Decimal('300'),
            due_date=date(2024, 1, 31),
        )
        result = calculate_debt_payoff_timeline(test_user, debt)
        assert result is not None
        assert result['total_months'] == 4  # 300*3=900, +100 -> 4 months
