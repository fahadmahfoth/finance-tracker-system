"""
Comprehensive tests for all corrected financial calculations.

Covers:
  analytics        - saving rate, net income, goal compliance (negative), net worth
  project_feasibility - NPV (no double-count), IRR (conventional/non-conventional),
                        payback (zero cash-flow guard), break-even
  debt_analysis    - debt-to-income (zero income), early payoff (months only)
  asset_service    - depreciation (0%, >100% validation)
  currency_exchange - batch conversion, same currency, missing rate
"""
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.test import TestCase
from django.utils import timezone

from core.services import analytics, project_feasibility, debt_analysis, asset_service
from core.services.currency_exchange import convert_amounts_batch, ExchangeRateUnavailable
from core.tests.fixtures.factories import (
    UserFactory, IncomeEntryFactory, ExpenseEntryFactory,
    GoalFactory, DebtFactory, AssetFactory, AssetTypeFactory,
)
from core.models import IncomeEntry, ExpenseEntry


# ---------------------------------------------------------------------------
# analytics
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestAnalyticsCalculations:
    def test_saving_rate_positive(self, test_user):
        today = date.today()
        # Create entries with explicit dates inside the period
        for _ in range(3):
            IncomeEntryFactory(
                user=test_user,
                amount=Decimal('1000'),
                currency='USD',
                date=today - timedelta(days=10),
            )
        for _ in range(2):
            ExpenseEntryFactory(
                user=test_user,
                amount=Decimal('300'),
                currency='USD',
                date=today - timedelta(days=10),
            )

        start = today - timedelta(days=30)
        end = today

        rate = analytics.calculate_saving_rate(test_user, start, end)
        # income=3000, expense=600, net=2400, saving=2400/3000*100 = 80%
        assert rate == pytest.approx(80.0, abs=0.01)

    def test_saving_rate_zero_income(self, test_user):
        today = date.today()
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('500'),
            currency='USD',
            date=today - timedelta(days=10),
        )
        start = today - timedelta(days=30)
        end = today
        assert analytics.calculate_saving_rate(test_user, start, end) == 0

    def test_net_income_negative(self, test_user):
        today = date.today()
        IncomeEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            currency='USD',
            date=today - timedelta(days=10),
        )
        for _ in range(3):
            ExpenseEntryFactory(
                user=test_user,
                amount=Decimal('600'),
                currency='USD',
                date=today - timedelta(days=10),
            )
        start = today - timedelta(days=30)
        end = today
        net = analytics.calculate_net_income(test_user, start, end)
        # 1000 - 1800 = -800
        assert net == pytest.approx(-800.0, abs=0.01)

    def test_goal_compliance_saving_negative_income_not_compliant(self, test_user):
        """P0-3: negative net income must NOT mark a saving goal as compliant."""
        today = date.today()
        IncomeEntryFactory(
            user=test_user,
            amount=Decimal('500'),
            currency='USD',
            date=today - timedelta(days=10),
        )
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('2000'),
            currency='USD',
            date=today - timedelta(days=10),
        )

        goal = GoalFactory(
            user=test_user,
            category='saving',
            status='active',
            target_amount=Decimal('1000'),
            current_amount=Decimal('500'),  # 50% progress via property
        )

        start = today - timedelta(days=30)
        end = today

        result = analytics.analyze_goal_compliance(test_user, start, end)
        matching = [g for g in result if g['goal_id'] == goal.id]
        assert len(matching) == 1
        assert matching[0]['compliance'] is False

    def test_net_worth_assets_minus_debts(self, test_user):
        """P0-1: net worth = assets - debts, NOT (income-expense) - debts."""
        AssetFactory(
            user=test_user,
            current_value=Decimal('10000'),
            currency='USD',
            status='active',
        )
        DebtFactory(
            user=test_user,
            remaining_amount=Decimal('2000'),
            currency='USD',
            is_active=True,
        )

        result = analytics.calculate_net_worth_with_debts(test_user)
        # assets 10000 - debts 2000 = 8000
        assert result['net_worth'] == pytest.approx(8000.0, abs=0.01)
        assert result['method'] == 'assets_minus_debts'


# ---------------------------------------------------------------------------
# project_feasibility
# ---------------------------------------------------------------------------

class TestProjectFeasibility:
    def test_npv_does_not_double_count_investment(self):
        assert project_feasibility._npv([Decimal('-1000'), Decimal('1500')], Decimal('0')) == 500

    def test_period_irr_positive_for_conventional_cash_flows(self):
        assert project_feasibility._period_irr([Decimal('-1000'), Decimal('400'), Decimal('400'), Decimal('400')]) > 0

    def test_period_irr_is_not_unique_with_multiple_sign_changes(self):
        assert project_feasibility._period_irr([Decimal('-1000'), Decimal('500'), Decimal('-200')]) is None

    def test_zero_cash_flow_does_not_produce_a_payback_period(self):
        assert project_feasibility._payback(Decimal('1000'), [Decimal(0), Decimal(-100)]) is None


# ---------------------------------------------------------------------------
# debt_analysis
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestDebtAnalysis:
    def test_debt_to_income_zero_income(self, test_user):
        DebtFactory(
            user=test_user,
            monthly_payment=Decimal('500'),
            currency='USD',
            is_active=True,
        )
        # No income entries at all
        result = debt_analysis.calculate_debt_to_income_ratio(test_user)
        assert result['status'] == 'no_income'
        assert result['ratio'] == 0

    def test_early_payoff_months_only_no_money_saved(self, test_user):
        """P0-4: Islamic zero-interest system saves months, not money."""
        debt = DebtFactory(
            user=test_user,
            remaining_amount=Decimal('1000'),
            monthly_payment=Decimal('100'),
            currency='USD',
            is_active=True,
        )
        result = debt_analysis.calculate_savings_from_early_payoff(debt, extra_payment=Decimal('50'))
        # normal: 10 months, accelerated: 1000/150 = 6.67 -> 7 months, saved = 3
        assert result['months_saved'] == 3
        assert result['money_saved'] == Decimal('0')
        assert 'شهراً' in result['message'] or 'فائدة' in result['message']


# ---------------------------------------------------------------------------
# asset_service
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestAssetService:
    def test_depreciation_zero_rate_no_depreciation(self, test_user):
        at = AssetTypeFactory(
            user=test_user,
            name='Test Type',
            depreciation_method='straight_line',
            default_depreciation_rate=Decimal('0'),
        )
        asset = AssetFactory(
            user=test_user,
            asset_type=at,
            purchase_price=Decimal('10000'),
            purchase_date=date.today() - timedelta(days=365),
            currency='USD',
        )
        result = asset_service.calculate_depreciation(asset, method='straight_line')
        assert result['depreciation_amount'] == Decimal('0')
        assert result['remaining_value'] == Decimal('10000')

    def test_depreciation_rate_over_100_percent_raises(self, test_user):
        """P1-5: rate > 100% must raise, not produce NaN."""
        at = AssetTypeFactory(
            user=test_user,
            name='Bad Rate',
            depreciation_method='straight_line',
            default_depreciation_rate=Decimal('150'),
        )
        asset = AssetFactory(
            user=test_user,
            asset_type=at,
            purchase_price=Decimal('10000'),
            purchase_date=date.today() - timedelta(days=365),
            currency='USD',
        )
        with pytest.raises(ValueError):
            asset_service.calculate_depreciation(asset, method='straight_line')


# ---------------------------------------------------------------------------
# currency_exchange batch conversion
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCurrencyBatch:
    def test_convert_amounts_batch_same_currency(self, test_user):
        with patch('core.services.currency_exchange.convert_amount', side_effect=lambda a, f, t, d=None: a):
            result = convert_amounts_batch(
                [(Decimal('100'), 'USD'), (Decimal('200'), 'USD')],
                test_user,
            )
            assert result == [Decimal('100'), Decimal('200')]

    def test_convert_amounts_batch_groups_by_currency(self, test_user):
        """Same currency rate looked up only once (fixes N+1 queries)."""
        call_count = {'n': 0}

        def fake_get_rate(from_cur, to_cur, exchange_date=None):
            call_count['n'] += 1
            if from_cur == 'IQD' and to_cur == 'USD':
                return Decimal('0.00076')
            return Decimal('1')

        with patch('core.services.currency_exchange.get_exchange_rate', side_effect=fake_get_rate):
            result = convert_amounts_batch(
                [(Decimal('1000000'), 'IQD'), (Decimal('500000'), 'IQD'), (Decimal('100'), 'USD')],
                test_user,
                exchange_date=date.today(),
            )
            # IQD rate looked up once (both IQD entries share it)
            assert call_count['n'] == 1
            assert result[0] == pytest.approx(760.0, abs=0.01)
            assert result[1] == pytest.approx(380.0, abs=0.01)
            assert result[2] == Decimal('100')

    def test_convert_amounts_batch_missing_rate_raises(self, test_user):
        with patch('core.services.currency_exchange.get_exchange_rate', side_effect=ExchangeRateUnavailable('XRP', 'USD')):
            with pytest.raises(ExchangeRateUnavailable):
                convert_amounts_batch([(Decimal('100'), 'XRP')], test_user)


# ---------------------------------------------------------------------------
# TestCase-style tests for compatibility with existing suite
# ---------------------------------------------------------------------------

class TestCalculationCompatibility(TestCase):
    """Lightweight compatibility checks using Django TestCase."""

    def test_saving_rate_basic(self):
        user = UserFactory(username='calc_test_user')
        today = date.today()
        IncomeEntryFactory(
            user=user,
            amount=Decimal('2000'),
            currency='USD',
            date=today - timedelta(days=10),
        )
        ExpenseEntryFactory(
            user=user,
            amount=Decimal('500'),
            currency='USD',
            date=today - timedelta(days=10),
        )
        start = today - timedelta(days=30)
        end = today
        rate = analytics.calculate_saving_rate(user, start, end)
        # 2000-500=1500, 1500/2000*100 = 75%
        assert rate == pytest.approx(75.0, abs=0.01)
