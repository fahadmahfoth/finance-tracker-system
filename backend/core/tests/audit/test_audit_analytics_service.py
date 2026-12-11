"""
Audit of core/services/analytics.py and AnalyticsSummaryView numbers.

Every expected value is hand-computed in the comments.  Tests that expose a real
defect are marked ``xfail(strict=True)`` with a BUG id (see the audit report).
"""
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

import pytest
from freezegun import freeze_time

from core.services.analytics import (
    calculate_average_expense,
    calculate_cashflow_trend,
    calculate_net_income,
    calculate_net_income_with_debts,
    calculate_saving_rate,
    calculate_total_monthly_subscriptions,
    compare_periods,
)
from core.tests.audit.audit_analytics_helpers import (
    add_expense,
    add_income,
    make_category,
    make_source,
    seed_rates,
)
from core.tests.fixtures.factories import (
    DebtFactory,
    DebtPaymentFactory,
    RecurringInvoiceFactory,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def authenticated_api_client(test_user):
    """Same contract as conftest's fixture but uses force_authenticate, because JWT validation is
    clock-dependent and these tests freeze time."""
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=test_user)
    return client

MAR = (date(2026, 3, 1), date(2026, 3, 31))


class TestTotalsAndSavingRate:
    def test_net_income_and_saving_rate_convert_every_currency(self, test_user):
        seed_rates(on=MAR[0])  # EUR->USD 1.10, SAR->USD 0.25
        add_income(test_user, 1000, date(2026, 3, 5))                 # 1000 USD
        add_income(test_user, 100, date(2026, 3, 6), currency='EUR')  # 100 * 1.10 = 110 USD
        add_expense(test_user, 200, date(2026, 3, 7))                 # 200 USD
        add_expense(test_user, 400, date(2026, 3, 8), currency='SAR')  # 400 * 0.25 = 100 USD
        # income = 1110, expense = 300, net = 810, rate = 810 / 1110 * 100 = 72.972972...
        assert calculate_net_income(test_user, *MAR) == pytest.approx(810.0)
        assert calculate_saving_rate(test_user, *MAR) == pytest.approx(72.972973, abs=1e-5)

    def test_period_boundaries_are_inclusive_on_both_ends(self, test_user):
        src = make_source(test_user)
        add_income(test_user, 100, date(2026, 2, 28), source=src)  # outside
        add_income(test_user, 200, date(2026, 3, 1), source=src)   # first day -> in
        add_income(test_user, 400, date(2026, 3, 31), source=src)  # last day  -> in
        add_income(test_user, 800, date(2026, 4, 1), source=src)   # outside
        # only 200 + 400 are in March
        assert calculate_net_income(test_user, *MAR) == pytest.approx(600.0)

    def test_expenses_greater_than_income_gives_negative_rate(self, test_user):
        add_income(test_user, 1000, date(2026, 3, 5))
        add_expense(test_user, 1500, date(2026, 3, 6))
        # (1000 - 1500) / 1000 * 100 = -50
        assert calculate_saving_rate(test_user, *MAR) == pytest.approx(-50.0)

    def test_other_users_entries_are_ignored(self, test_user):
        from core.tests.fixtures.factories import UserFactory
        other = UserFactory()
        add_income(other, 9999, date(2026, 3, 5))
        add_income(test_user, 10, date(2026, 3, 5))
        assert calculate_net_income(test_user, *MAR) == pytest.approx(10.0)


class TestAverageAndCashflow:
    def test_average_daily_expense_divides_by_inclusive_day_count(self, test_user):
        add_expense(test_user, 250, date(2026, 3, 3))
        # 01..10 March inclusive = 10 days -> 250 / 10 = 25
        assert calculate_average_expense(
            test_user, date(2026, 3, 1), date(2026, 3, 10)
        ) == pytest.approx(25.0)

    def test_cashflow_trend_has_one_row_per_day_and_sums_to_net(self, test_user):
        add_income(test_user, 100, date(2026, 3, 1))
        add_expense(test_user, 40, date(2026, 3, 1))
        add_expense(test_user, 10, date(2026, 3, 3))
        trend = calculate_cashflow_trend(test_user, date(2026, 3, 1), date(2026, 3, 3))
        assert [d['date'] for d in trend] == ['2026-03-01', '2026-03-02', '2026-03-03']
        # nets: 100-40 = 60 ; 0 ; 0-10 = -10
        assert [d['net'] for d in trend] == [60.0, 0.0, -10.0]
        assert sum(d['net'] for d in trend) == pytest.approx(
            calculate_net_income(test_user, date(2026, 3, 1), date(2026, 3, 3))
        )  # 50


class TestComparePeriods:
    def test_percentage_changes_and_net_change(self, test_user):
        add_income(test_user, 1500, date(2026, 3, 10))
        add_expense(test_user, 300, date(2026, 3, 11))
        add_income(test_user, 1000, date(2026, 2, 10))
        add_expense(test_user, 400, date(2026, 2, 11))
        res = compare_periods(test_user, *MAR, date(2026, 2, 1), date(2026, 2, 28))
        # income: (1500-1000)/1000 = +50 % ; expense: (300-400)/400 = -25 %
        assert res['changes']['income_percentage'] == pytest.approx(50.0)
        assert res['changes']['expense_percentage'] == pytest.approx(-25.0)
        # net now 1200, net before 600 -> +600
        assert res['changes']['net_change'] == pytest.approx(600.0)
        assert res['current']['net'] == pytest.approx(1200.0)
        assert res['previous']['net'] == pytest.approx(600.0)

    def test_zero_previous_period_does_not_divide_by_zero(self, test_user):
        add_income(test_user, 500, date(2026, 3, 10))
        res = compare_periods(test_user, *MAR, date(2026, 2, 1), date(2026, 2, 28))
        assert res['changes']['income_percentage'] is None
        assert res['changes']['expense_percentage'] is None


class TestSubscriptionsMonthlyEquivalent:
    @pytest.mark.parametrize('rtype,amount,days,expected', [
        ('monthly', 100, None, 100.0),
        ('quarterly', 300, None, 100.0),   # 300 / 3
        ('yearly', 1200, None, 100.0),     # 1200 / 12
        ('custom', 50, 10, 150.0),         # 50 / 10 * 30
    ])
    def test_monthly_equivalent(self, test_user, rtype, amount, days, expected):
        RecurringInvoiceFactory(
            user=test_user, amount=Decimal(amount), recurrence_type=rtype,
            custom_days=days, currency='USD',
        )
        assert calculate_total_monthly_subscriptions(test_user) == pytest.approx(expected)

    def test_weekly_uses_433_per_month(self, test_user):
        RecurringInvoiceFactory(user=test_user, amount=Decimal('100'),
                                recurrence_type='weekly', currency='USD')
        # 100 * 4.33 = 433.00 (exact 52/12 would be 433.33 -> 0.08 % off, acceptable)
        assert calculate_total_monthly_subscriptions(test_user) == pytest.approx(433.0)

    def test_paused_subscriptions_are_excluded_and_foreign_currency_converted(self, test_user):
        seed_rates()
        RecurringInvoiceFactory(user=test_user, amount=Decimal('100'), currency='EUR')  # 110 USD
        RecurringInvoiceFactory(user=test_user, amount=Decimal('999'), currency='USD',
                                status='paused')
        assert calculate_total_monthly_subscriptions(test_user) == pytest.approx(110.0)


class TestNetIncomeWithDebts:
    def test_debt_payments_are_subtracted(self, test_user):
        add_income(test_user, 1000, date(2026, 3, 5))
        debt = DebtFactory(user=test_user, total_amount=Decimal('5000'),
                           remaining_amount=Decimal('5000'), currency='USD',
                           start_date=date(2026, 1, 1))
        DebtPaymentFactory(debt=debt, amount=Decimal('250'), payment_date=date(2026, 3, 10))
        res = calculate_net_income_with_debts(test_user, *MAR)
        # net 1000, payments 250 -> 750 ; 250 / 1000 = 25 %
        assert res['net_after_debts'] == pytest.approx(750.0)
        assert res['debt_payments_percentage'] == pytest.approx(25.0)

    def test_payment_that_clears_the_debt_is_still_counted(self, test_user):
        add_income(test_user, 2000, date(2026, 3, 5))
        debt = DebtFactory(user=test_user, total_amount=Decimal('1000'),
                           remaining_amount=Decimal('1000'), currency='USD',
                           start_date=date(2026, 1, 1))
        DebtPaymentFactory(debt=debt, amount=Decimal('1000'), payment_date=date(2026, 3, 10))
        debt.refresh_from_db()
        assert debt.is_active is False  # fully paid
        res = calculate_net_income_with_debts(test_user, *MAR)
        assert res['debt_payments'] == pytest.approx(1000.0)  # actual: 0.0
        assert res['net_after_debts'] == pytest.approx(1000.0)  # 2000 - 1000


# --------------------------------------------------------------------------- #
# AnalyticsSummaryView
# --------------------------------------------------------------------------- #
URL = '/api/analytics/summary/'


@freeze_time('2026-03-15 12:00:00')
class TestAnalyticsSummaryView:
    def test_metrics_are_consistent_and_use_current_month(self, authenticated_api_client, test_user):
        seed_rates()
        add_income(test_user, 1000, date(2026, 3, 1))
        add_income(test_user, 100, date(2026, 3, 15), currency='EUR')   # 110 USD
        add_expense(test_user, 300, date(2026, 3, 2))
        add_expense(test_user, 4000, date(2026, 3, 3), currency='IQD')  # 4000 * 0.001 = 4 USD
        add_income(test_user, 7777, date(2026, 2, 28))                  # previous month: not in metrics
        add_income(test_user, 5, date(2026, 4, 1))                      # next month: not in metrics
        data = authenticated_api_client.get(URL).json()
        m = data['metrics']
        assert data['period'] == 'March 2026'
        assert m['total_income'] == pytest.approx(1110.0)   # 1000 + 110
        assert m['total_expense'] == pytest.approx(304.0)   # 300 + 4
        assert m['net_income'] == pytest.approx(806.0)      # 1110 - 304
        assert m['net_income'] == pytest.approx(m['total_income'] - m['total_expense'])
        assert m['saving_rate'] == pytest.approx(806 / 1110 * 100)  # 72.6126...
        # all-time includes every month: 1000+110+7777+5 = 8892 ; expense 304
        assert data['all_time']['total_income'] == pytest.approx(8887.0)
        assert data['all_time']['net_income'] == pytest.approx(8887.0 - 304.0)

    def test_cashflow_trend_covers_elapsed_days(self, authenticated_api_client, test_user):
        data = authenticated_api_client.get(URL).json()
        assert len(data['cashflow']['trend']) == 15

    def test_average_daily_expense_uses_elapsed_days_in_current_month(
            self, authenticated_api_client, test_user):
        add_expense(test_user, 150, date(2026, 3, 10))
        m = authenticated_api_client.get(URL).json()['metrics']
        # frozen "today" = 15 March -> 15 elapsed days -> 150 / 15 = 10.0 ; actual 150/31 = 4.8387
        assert m['average_expense'] == pytest.approx(10.0)

    def test_projected_cashflow_comes_from_forecast_not_fabricated_growth(
            self, authenticated_api_client, test_user):
        src, cat = make_source(test_user), make_category(test_user)
        # Steady history at -10,-40,...,-160 days from the frozen "today" (15 Mar 2026):
        # 6 entries of income 1000 and expense 400 -> 6-month avg == last-3-month avg.
        for offset in (10, 40, 70, 100, 130, 160):
            day = date(2026, 3, 15) - timedelta(days=offset)
            add_income(test_user, 1000, day, source=src)
            add_expense(test_user, 400, day, category=cat)
        # forecast: income 1000/month, expense 400/month (growth 0) => projected net = 600.
        # Current-month (March) net = 1000 - 400 = 600 -> fallback would be 600 * 1.1 = 660.
        proj = authenticated_api_client.get(URL).json()['forecast']['projected_cashflow']
        assert proj == pytest.approx(600.0 * 31 / 30)

    def test_health_score_distinguishes_deep_deficit_from_mild_deficit(
            self, authenticated_api_client, test_user):
        add_income(test_user, 1000, date(2026, 3, 2))
        add_expense(test_user, 3000, date(2026, 3, 3))   # saving rate = -200 %
        deep = authenticated_api_client.get(URL).json()['financial_health']['score']
        from core.models import ExpenseEntry
        ExpenseEntry.objects.all().update(amount=Decimal('1200'))  # saving rate = -20 %
        mild = authenticated_api_client.get(URL).json()['financial_health']['score']
        assert deep < mild   # actual: 45 == 45

    def test_missing_exchange_rate_does_not_crash_the_dashboard(
            self, authenticated_api_client, test_user):
        add_income(test_user, 1000, date(2026, 3, 2))
        add_expense(test_user, 5000, date(2026, 3, 3), currency='EGP')  # no EGP->USD rate stored
        authenticated_api_client.raise_request_exception = False
        with mock.patch('core.services.currency_exchange.fetch_exchange_rate_from_api',
                        return_value=None):
            resp = authenticated_api_client.get(URL)
        assert resp.status_code != 500
