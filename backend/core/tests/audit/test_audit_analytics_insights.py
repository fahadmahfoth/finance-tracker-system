"""
Audit of core/services/insights.py: thresholds, wording-vs-numbers and currency handling.
Time is frozen at 2026-03-15 (March has 31 days, previous month February has 28).
"""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from freezegun import freeze_time

from core.services.insights import (
    check_expense_increase,
    check_goal_proximity,
    check_high_asset_maintenance_cost,
    check_high_subscription_spending,
    check_negative_net_income,
    check_overdue_debts,
    check_upcoming_debt_payments,
    check_asset_depreciation,
)
from core.tests.audit.audit_analytics_helpers import (
    add_expense,
    add_income,
    make_category,
    make_source,
    seed_rates,
)
from core.tests.fixtures.factories import (
    AssetFactory,
    DebtFactory,
    GoalFactory,
    RecurringInvoiceFactory,
)

pytestmark = pytest.mark.django_db
TODAY = date(2026, 3, 15)


@freeze_time('2026-03-15 12:00:00')
class TestExpenseIncrease:
    def test_increase_above_threshold_reports_exact_percentage(self, test_user):
        add_expense(test_user, 1000, date(2026, 2, 10))
        add_expense(test_user, 1200, date(2026, 3, 10))
        res = check_expense_increase(test_user)
        # (1200 - 1000) / 1000 * 100 = 20.0 %
        assert res['increase'] == pytest.approx(20.0)
        assert '20.0%' in res['message']
        assert res['current'] == pytest.approx(1200.0)
        assert res['previous'] == pytest.approx(1000.0)

    def test_exactly_at_threshold_is_not_flagged(self, test_user):
        add_expense(test_user, 1000, date(2026, 2, 10))
        add_expense(test_user, 1100, date(2026, 3, 10))   # exactly +10 %, rule is strictly >
        assert check_expense_increase(test_user) is None

    def test_foreign_currency_is_converted_before_comparing(self, test_user):
        seed_rates()   # EUR -> USD 1.10
        add_expense(test_user, 100, date(2026, 2, 10))                    # 100 USD
        add_expense(test_user, 120, date(2026, 3, 10), currency='EUR')    # 132 USD
        res = check_expense_increase(test_user)
        # (132 - 100) / 100 = +32 %  (a raw sum would say +20 %)
        assert res['increase'] == pytest.approx(32.0)

    def test_previous_month_without_expenses_gives_no_insight(self, test_user):
        add_expense(test_user, 500, date(2026, 3, 10))
        assert check_expense_increase(test_user) is None

    def test_pace_adjusted_increase_is_detected_mid_month(self, test_user):
        add_expense(test_user, 1500, date(2026, 2, 10))
        add_expense(test_user, 1300, date(2026, 2, 20))   # Feb: 2800 / 28 days = 100 per day
        add_expense(test_user, 2250, date(2026, 3, 10))   # Mar 1-15: 2250 / 15 days = 150 per day (+50 %)
        # literal MTD comparison: 2250 vs 2800 = -19.6 % -> no insight (actual: None)
        assert check_expense_increase(test_user) is not None


@freeze_time('2026-03-15 12:00:00')
class TestGoalProximity:
    def test_threshold_is_inclusive_and_reports_percentage(self, test_user):
        GoalFactory(user=test_user, title='G90', target_amount=Decimal('1000'),
                    current_amount=Decimal('900'), status='active')
        GoalFactory(user=test_user, title='G89', target_amount=Decimal('1000'),
                    current_amount=Decimal('899'), status='active')
        res = check_goal_proximity(test_user)
        assert [r['goal_title'] for r in res] == ['G90']
        assert res[0]['progress'] == pytest.approx(90.0)

    def test_over_target_is_capped_at_100_percent(self, test_user):
        GoalFactory(user=test_user, target_amount=Decimal('1000'),
                    current_amount=Decimal('1500'), status='active')
        assert check_goal_proximity(test_user)[0]['progress'] == pytest.approx(100.0)

    def test_inactive_goals_are_ignored(self, test_user):
        GoalFactory(user=test_user, target_amount=Decimal('1000'),
                    current_amount=Decimal('950'), status='achieved')
        assert check_goal_proximity(test_user) is None


@freeze_time('2026-03-15 12:00:00')
class TestNegativeNetIncome:
    def test_two_consecutive_negative_months_flagged(self, test_user):
        add_income(test_user, 100, date(2026, 2, 5))
        add_expense(test_user, 300, date(2026, 2, 6))    # Feb net -200
        add_income(test_user, 50, date(2026, 3, 5))
        add_expense(test_user, 80, date(2026, 3, 6))     # Mar net -30
        res = check_negative_net_income(test_user)
        assert res['current_net'] == pytest.approx(-30.0)
        assert res['previous_net'] == pytest.approx(-200.0)

    def test_single_negative_month_not_flagged(self, test_user):
        add_income(test_user, 500, date(2026, 2, 5))     # Feb net +500
        add_expense(test_user, 80, date(2026, 3, 6))     # Mar net -80
        assert check_negative_net_income(test_user) is None


@freeze_time('2026-03-15 12:00:00')
class TestSubscriptionSpending:
    def test_percentage_is_relative_to_income_not_net_income(self, test_user):
        add_income(test_user, 3000, date(2026, 3, 2))
        add_expense(test_user, 1500, date(2026, 3, 3))    # net income = 1500
        RecurringInvoiceFactory(user=test_user, amount=Decimal('500'), currency='USD',
                                recurrence_type='monthly')
        # 500 / 3000 = 16.7 % < 30 % -> no insight.  Actual: 500 / 1500 = 33.3 % -> warning.
        assert check_high_subscription_spending(test_user) is None

    def test_flags_when_subscriptions_are_a_large_share(self, test_user):
        add_income(test_user, 1000, date(2026, 3, 2))
        RecurringInvoiceFactory(user=test_user, amount=Decimal('300'), currency='USD',
                                recurrence_type='monthly')
        res = check_high_subscription_spending(test_user)
        assert res['percentage'] == pytest.approx(30.0)   # 300 / 1000, inclusive threshold


@freeze_time('2026-03-15 12:00:00')
class TestDebtInsights:
    def test_upcoming_payment_total_converted_to_base_currency(self, test_user):
        seed_rates()
        DebtFactory(user=test_user, currency='EUR', monthly_payment=Decimal('100'),
                    due_date=TODAY + timedelta(days=3), start_date=date(2026, 1, 1))
        DebtFactory(user=test_user, currency='USD', monthly_payment=Decimal('40'),
                    due_date=TODAY + timedelta(days=7), start_date=date(2026, 1, 1))
        DebtFactory(user=test_user, currency='USD', monthly_payment=Decimal('999'),
                    due_date=TODAY + timedelta(days=8), start_date=date(2026, 1, 1))  # outside 7 d
        res = check_upcoming_debt_payments(test_user)
        assert res['total_amount'] == pytest.approx(150.0)   # 100*1.10 + 40
        assert len(res['debts']) == 2

    def test_overdue_debt_without_monthly_payment_is_reported(self, test_user):
        DebtFactory(user=test_user, currency='USD', monthly_payment=None,
                    total_amount=Decimal('500'), remaining_amount=Decimal('500'),
                    due_date=TODAY - timedelta(days=10), start_date=date(2026, 1, 1))
        res = check_overdue_debts(test_user)
        assert res is not None and res['count'] == 1

    def test_overdue_debt_with_monthly_payment_is_reported(self, test_user):
        DebtFactory(user=test_user, currency='USD', monthly_payment=Decimal('100'),
                    total_amount=Decimal('500'), remaining_amount=Decimal('400'),
                    due_date=TODAY - timedelta(days=10), start_date=date(2026, 1, 1))
        res = check_overdue_debts(test_user)
        assert res['count'] == 1
        assert res['debts'][0]['remaining'] == pytest.approx(400.0)


@freeze_time('2026-03-15 12:00:00')
class TestAssetInsights:
    def test_maintenance_percentage_is_computed_in_base_currency(self, test_user):
        seed_rates()
        AssetFactory(user=test_user, currency='EUR', current_value=Decimal('1000'),
                     total_maintenance_cost=Decimal('200'))                  # 1100 USD / 220 USD
        AssetFactory(user=test_user, currency='USD', current_value=Decimal('1100'),
                     total_maintenance_cost=Decimal('0'))
        res = check_high_asset_maintenance_cost(test_user)
        # (220 + 0) / (1100 + 1100) = 10 % < 20 % threshold -> None
        assert res is None
        AssetFactory(user=test_user, currency='USD', current_value=Decimal('100'),
                     total_maintenance_cost=Decimal('300'))
        res = check_high_asset_maintenance_cost(test_user)
        # (220 + 300) / (1100 + 1100 + 100) = 520 / 2300 = 22.6087 %
        assert res['maintenance_percentage'] == pytest.approx(520 / 2300 * 100)

    def test_depreciation_entry_is_in_one_currency(self, test_user):
        seed_rates()
        AssetFactory(user=test_user, currency='EUR', purchase_price=Decimal('1000'),
                     current_value=Decimal('500'))
        entry = check_asset_depreciation(test_user)['assets'][0]
        # amounts must be self-consistent: purchase - current == depreciation
        assert entry['purchase_price'] - entry['current_value'] == pytest.approx(
            entry['depreciation_amount'])   # actual: 500 != 550 (500 EUR * 1.10)
        assert entry['depreciation_percentage'] == pytest.approx(50.0)
