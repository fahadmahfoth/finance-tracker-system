"""
Audit of aggregation endpoints in core/views.py (goal progress, reports, ViewSet summaries)
and of the monthly-report Celery task.  Time is frozen at 2026-03-15.
"""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from freezegun import freeze_time

from core.models import CurrencyExchangeRate, ReportSnapshot
from core.tasks import generate_monthly_report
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


@pytest.fixture
def authenticated_api_client(test_user):
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=test_user)  # JWT is clock dependent; time is frozen here
    return client


# --------------------------------------------------------------------------- #
# GoalViewSet.progress
# --------------------------------------------------------------------------- #
@freeze_time('2026-03-15 12:00:00')
class TestGoalProgressEndpoint:
    URL = '/api/goals/progress/'

    def _goal(self, user, target, current, end, **kw):
        return GoalFactory(user=user, target_amount=Decimal(target),
                           current_amount=Decimal(current), status=kw.pop('status', 'active'),
                           start_date=TODAY - timedelta(days=30), end_date=end, **kw)

    def test_percentage_and_days_remaining(self, authenticated_api_client, test_user):
        self._goal(test_user, '1000', '250', TODAY + timedelta(days=40))
        item = authenticated_api_client.get(self.URL).json()['goals'][0]
        assert item['progress_percentage'] == pytest.approx(25.0)   # 250 / 1000
        assert item['days_remaining'] == 40
        assert item['current_amount'] == 250.0 and item['target_amount'] == 1000.0

    def test_progress_is_capped_at_100(self, authenticated_api_client, test_user):
        self._goal(test_user, '1000', '1500', TODAY + timedelta(days=5))
        assert authenticated_api_client.get(self.URL).json()['goals'][0][
            'progress_percentage'] == pytest.approx(100.0)

    def test_zero_target_does_not_divide_by_zero(self, authenticated_api_client, test_user):
        self._goal(test_user, '0', '10', TODAY + timedelta(days=5))
        assert authenticated_api_client.get(self.URL).json()['goals'][0][
            'progress_percentage'] == 0.0

    def test_past_end_date_gives_zero_days_remaining(self, authenticated_api_client, test_user):
        self._goal(test_user, '1000', '100', TODAY - timedelta(days=3))
        assert authenticated_api_client.get(self.URL).json()['goals'][0]['days_remaining'] == 0

    def test_end_date_today_has_zero_days_remaining(self, authenticated_api_client, test_user):
        self._goal(test_user, '1000', '100', TODAY)
        assert authenticated_api_client.get(self.URL).json()['goals'][0]['days_remaining'] == 0

    def test_achieved_goal_stays_visible_at_100_percent(self, authenticated_api_client, test_user):
        self._goal(test_user, '1000', '1000', TODAY + timedelta(days=5), status='achieved')
        data = authenticated_api_client.get(self.URL).json()
        assert data['total_goals'] == 1


# --------------------------------------------------------------------------- #
# ReportGenerateView / ReportDetailView
# --------------------------------------------------------------------------- #
@freeze_time('2026-03-15 12:00:00')
class TestReports:
    GEN = '/api/reports/generate/'

    def _generate(self, client, start='2026-03-01', end='2026-03-31'):
        return client.post(f'{self.GEN}?from={start}&to={end}')

    def test_totals_are_converted_inclusive_and_net_is_difference(
            self, authenticated_api_client, test_user):
        seed_rates()
        add_income(test_user, 1000, date(2026, 3, 1))                   # first day: included
        add_income(test_user, 100, date(2026, 3, 31), currency='EUR')   # last day: 110 USD
        add_income(test_user, 999, date(2026, 4, 1))                    # excluded
        add_expense(test_user, 400, date(2026, 3, 10), currency='SAR')  # 400 * 0.25 = 100 USD
        add_expense(test_user, 50, date(2026, 2, 28))                   # excluded
        resp = self._generate(authenticated_api_client)
        assert resp.status_code == 201
        body = resp.json()
        assert Decimal(body['total_income']) == Decimal('1110.00')     # 1000 + 110
        assert Decimal(body['total_expense']) == Decimal('100.00')
        assert Decimal(body['net_balance']) == Decimal('1010.00')      # 1110 - 100
        assert body['base_currency'] == 'USD'

    def test_report_uses_the_users_base_currency(self, authenticated_api_client, test_user):
        test_user.preferences.default_currency = 'EUR'
        test_user.preferences.save()
        CurrencyExchangeRate.objects.create(from_currency='USD', to_currency='EUR',
                                            rate=Decimal('0.90'), date=date(2026, 3, 5))
        add_income(test_user, 100, date(2026, 3, 5), currency='USD')    # 100 * 0.90 = 90 EUR
        body = self._generate(authenticated_api_client).json()
        assert Decimal(body['total_income']) == Decimal('90.00')
        assert body['base_currency'] == 'EUR'

    def test_overlapping_reports_count_each_transaction_once(self, authenticated_api_client, test_user):
        add_income(test_user, 100, date(2026, 3, 5))
        add_expense(test_user, 25, date(2026, 3, 5))
        assert self._generate(authenticated_api_client).status_code == 201
        assert self._generate(authenticated_api_client, start='2026-03-04', end='2026-03-08').status_code == 201
        response = authenticated_api_client.get('/api/reports/totals/')
        assert response.json() == {
            'total_income': '100.00', 'total_expense': '25.00',
            'net_balance': '75.00', 'base_currency': 'USD',
        }

    def test_inverted_range_is_rejected(self, authenticated_api_client, test_user):
        add_income(test_user, 1000, date(2026, 3, 5))
        resp = self._generate(authenticated_api_client, start='2026-03-31', end='2026-03-01')
        assert resp.status_code == 400

    def test_detail_saving_rate_and_top_categories_use_converted_totals(
            self, authenticated_api_client, test_user):
        seed_rates()
        src_a, src_b = make_source(test_user, 'A'), make_source(test_user, 'B')
        add_income(test_user, 1000, date(2026, 3, 2), source=src_a)
        add_income(test_user, 4000, date(2026, 3, 3), source=src_b, currency='IQD')  # 4000*0.001 = 4
        food, taxi = make_category(test_user, 'Food'), make_category(test_user, 'Taxi')
        add_expense(test_user, 130, date(2026, 3, 4), category=food)                  # 130 USD
        add_expense(test_user, 500, date(2026, 3, 5), category=taxi, currency='SAR')  # 125 USD
        report_id = self._generate(authenticated_api_client).json()['id']
        data = authenticated_api_client.get(f'/api/reports/detail/{report_id}/').json()
        summary = data['analysis']['summary']
        # income 1004, expense 255, net 749 -> 749 / 1004 * 100 = 74.60...
        assert summary['saving_rate'] == pytest.approx(749 / 1004 * 100)
        # Raw (unconverted) sums would crown Taxi (500 > 130); converted: Food 130 > Taxi 125
        assert data['analysis']['top_expense_category'] == {'name': 'Food', 'total': 130.0}
        assert data['analysis']['top_income_source']['name'] == 'A'

    def test_detail_with_zero_income_has_zero_saving_rate(self, authenticated_api_client, test_user):
        add_expense(test_user, 10, date(2026, 3, 4))
        report_id = self._generate(authenticated_api_client).json()['id']
        data = authenticated_api_client.get(f'/api/reports/detail/{report_id}/').json()
        assert data['analysis']['summary']['saving_rate'] == 0

    def test_detail_top_category_is_consistent_with_snapshot_total(
            self, authenticated_api_client, test_user):
        food = make_category(test_user, 'Food')
        add_expense(test_user, 100, date(2026, 3, 4), category=food)
        report_id = self._generate(authenticated_api_client).json()['id']
        add_expense(test_user, 500, date(2026, 3, 5), category=food)   # edited after the snapshot
        data = authenticated_api_client.get(f'/api/reports/detail/{report_id}/').json()
        assert data['analysis']['top_expense_category']['total'] <= data['analysis']['summary'][
            'total_expense']

    def test_missing_rate_does_not_crash_report(self, authenticated_api_client, test_user):
        from unittest import mock
        add_expense(test_user, 5000, date(2026, 3, 3), currency='EGP')
        authenticated_api_client.raise_request_exception = False
        with mock.patch('core.services.currency_exchange.fetch_exchange_rate_from_api',
                        return_value=None):
            resp = self._generate(authenticated_api_client)
        assert resp.status_code == 422
        assert resp.json()['code'] == 'exchange_rate_unavailable'


# --------------------------------------------------------------------------- #
# generate_monthly_report (Celery task, called synchronously)
# --------------------------------------------------------------------------- #
@freeze_time('2026-03-15 12:00:00')
class TestMonthlyReportTask:
    def test_uses_previous_calendar_month_and_is_idempotent(self, test_user):
        add_income(test_user, 300, date(2026, 2, 1))     # first day of Feb
        add_income(test_user, 200, date(2026, 2, 28))    # last day of Feb
        add_income(test_user, 999, date(2026, 3, 1))     # current month: excluded
        add_expense(test_user, 120, date(2026, 2, 14))
        res = generate_monthly_report(test_user.id)
        report = ReportSnapshot.objects.get(id=res['report_id'])
        assert (report.period_start, report.period_end) == (date(2026, 2, 1), date(2026, 2, 28))
        assert report.total_income == Decimal('500.00')     # 300 + 200
        assert report.net_balance == Decimal('380.00')      # 500 - 120
        again = generate_monthly_report(test_user.id)
        assert again['report_id'] == report.id
        assert ReportSnapshot.objects.filter(user=test_user).count() == 1

    @freeze_time('2026-01-10 12:00:00')
    def test_january_run_reports_december_of_previous_year(self, test_user):
        add_income(test_user, 70, date(2025, 12, 31))
        report = ReportSnapshot.objects.get(id=generate_monthly_report(test_user.id)['report_id'])
        assert (report.period_start, report.period_end) == (date(2025, 12, 1), date(2025, 12, 31))
        assert report.total_income == Decimal('70.00')

    def test_monthly_report_converts_currencies(self, test_user):
        seed_rates()
        add_income(test_user, 1000, date(2026, 2, 10))                          # 1000 USD
        add_income(test_user, 1000000, date(2026, 2, 11), currency='IQD')       # 1,000,000 * 0.001 = 1000 USD
        report = ReportSnapshot.objects.get(id=generate_monthly_report(test_user.id)['report_id'])
        assert report.total_income == Decimal('2000.00')    # actual: 1001000.00

    def test_monthly_report_carries_the_users_base_currency(self, test_user):
        test_user.preferences.default_currency = 'SAR'
        test_user.preferences.save()
        add_income(test_user, 100, date(2026, 2, 10), currency='SAR')
        report = ReportSnapshot.objects.get(id=generate_monthly_report(test_user.id)['report_id'])
        assert report.base_currency == 'SAR'    # actual: 'USD'


# --------------------------------------------------------------------------- #
# ViewSet summary actions
# --------------------------------------------------------------------------- #
@freeze_time('2026-03-15 12:00:00')
class TestDebtSummary:
    URL = '/api/debts/summary/'

    def test_totals_converted_with_current_rate(self, authenticated_api_client, test_user):
        seed_rates()   # EUR->USD 1.10 for every date
        DebtFactory(user=test_user, currency='EUR', total_amount=Decimal('1000'),
                    remaining_amount=Decimal('400'), monthly_payment=Decimal('100'),
                    start_date=date(2026, 1, 1))
        DebtFactory(user=test_user, currency='USD', total_amount=Decimal('500'),
                    remaining_amount=Decimal('500'), monthly_payment=None,
                    start_date=date(2026, 1, 1))
        data = authenticated_api_client.get(self.URL).json()
        assert data['total_debt'] == pytest.approx(1600.0)      # 1000*1.10 + 500
        assert data['total_remaining'] == pytest.approx(940.0)  # 400*1.10 + 500
        assert data['total_monthly_payments'] == pytest.approx(110.0)
        assert data['total_paid'] == pytest.approx(660.0)       # 1600 - 940
        assert data['active_debts_count'] == 2

    def test_unpaid_debt_has_zero_paid_when_rate_moved(self, authenticated_api_client, test_user):
        CurrencyExchangeRate.objects.create(from_currency='EUR', to_currency='USD',
                                            rate=Decimal('1.00'), date=date(2024, 1, 1))
        CurrencyExchangeRate.objects.create(from_currency='EUR', to_currency='USD',
                                            rate=Decimal('1.10'), date=TODAY)
        DebtFactory(user=test_user, currency='EUR', total_amount=Decimal('1000'),
                    remaining_amount=Decimal('1000'), start_date=date(2024, 1, 1))
        data = authenticated_api_client.get(self.URL).json()
        # nothing paid -> paid must be 0 ; actual: total 1000 (rate 1.00) - remaining 1100 (rate 1.10) = -100
        assert data['total_paid'] == pytest.approx(0.0)


@freeze_time('2026-03-15 12:00:00')
class TestPayoffSchedule:
    def test_schedule_with_31st_payment_day(self, authenticated_api_client, test_user):
        debt = DebtFactory(user=test_user, currency='USD', total_amount=Decimal('300'),
                           remaining_amount=Decimal('300'), monthly_payment=Decimal('100'),
                           due_date=date(2026, 3, 31), start_date=date(2026, 1, 1))
        authenticated_api_client.raise_request_exception = False
        resp = authenticated_api_client.get(f'/api/debts/{debt.id}/payoff_schedule/')
        assert resp.status_code == 200
        dates = [row['payment_date'] for row in resp.json()['schedule']]
        assert dates == ['2026-03-31', '2026-04-30', '2026-05-31']

    def test_schedule_amounts_sum_to_remaining(self, authenticated_api_client, test_user):
        debt = DebtFactory(user=test_user, currency='USD', total_amount=Decimal('250'),
                           remaining_amount=Decimal('250'), monthly_payment=Decimal('100'),
                           due_date=date(2026, 3, 20), start_date=date(2026, 1, 1))
        data = authenticated_api_client.get(f'/api/debts/{debt.id}/payoff_schedule/').json()
        assert [r['payment_amount'] for r in data['schedule']] == [100.0, 100.0, 50.0]
        assert data['schedule'][-1]['remaining_after'] == 0.0
        assert data['total_months'] == 3


@freeze_time('2026-03-15 12:00:00')
class TestAssetSummary:
    URL = '/api/assets/summary/'

    def test_value_totals_are_converted(self, authenticated_api_client, test_user):
        seed_rates()
        seed_rates(on=date(2025, 1, 1))
        AssetFactory(user=test_user, currency='EUR', purchase_date=date(2025, 1, 1),
                     purchase_price=Decimal('800'), current_value=Decimal('1000'))
        AssetFactory(user=test_user, currency='USD', purchase_date=date(2025, 1, 1),
                     purchase_price=Decimal('500'), current_value=Decimal('400'))
        data = authenticated_api_client.get(self.URL).json()
        assert data['total_value'] == pytest.approx(1500.0)           # 1000*1.10 + 400
        assert data['total_purchase_price'] == pytest.approx(1380.0)  # 800*1.10 + 500
        assert data['total_appreciation'] == pytest.approx(120.0)     # 1500 - 1380

    def test_total_net_value_is_converted(self, authenticated_api_client, test_user):
        seed_rates()
        AssetFactory(user=test_user, currency='EUR', purchase_date=TODAY, current_value=Decimal('1000'),
                     purchase_price=Decimal('800'), linked_debt=None)
        AssetFactory(user=test_user, currency='USD', current_value=Decimal('400'),
                     purchase_price=Decimal('500'), linked_debt=None)
        data = authenticated_api_client.get(self.URL).json()
        # no debts: net value == value -> 1000*1.10 + 400 = 1500 ; actual 1000 + 400 = 1400
        assert data['total_net_value'] == pytest.approx(data['total_value'])


@freeze_time('2026-03-15 12:00:00')
class TestRecurringInvoiceSummary:
    URL = '/api/recurring-invoices/summary/'

    def test_counts_and_amounts(self, authenticated_api_client, test_user):
        seed_rates()
        RecurringInvoiceFactory(user=test_user, amount=Decimal('100'), currency='EUR',
                                next_due_date=TODAY + timedelta(days=3))     # 110 USD, due soon
        RecurringInvoiceFactory(user=test_user, amount=Decimal('1200'), currency='USD',
                                recurrence_type='yearly',
                                next_due_date=TODAY + timedelta(days=60))    # 100 / month
        RecurringInvoiceFactory(user=test_user, amount=Decimal('50'), currency='USD',
                                next_due_date=TODAY - timedelta(days=1))     # overdue
        RecurringInvoiceFactory(user=test_user, amount=Decimal('999'), currency='USD',
                                status='paused', next_due_date=TODAY)
        data = authenticated_api_client.get(self.URL).json()
        assert data['total_subscriptions'] == 4
        assert data['active_subscriptions'] == 3
        assert data['paused_subscriptions'] == 1
        assert data['total_monthly_amount'] == pytest.approx(260.0)   # 110 + 100 + 50
        assert data['total_upcoming_amount'] == pytest.approx(110.0)  # Upcoming cash excludes overdue occurrences
        assert data['due_count'] == 1                                  # only the overdue one
