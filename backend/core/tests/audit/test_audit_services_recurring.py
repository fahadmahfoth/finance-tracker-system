"""
Audit tests for core/services/recurring_invoice_service.py

"Today" is frozen by patching the module's `timezone` so month-end / leap-year
arithmetic is deterministic.
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
from unittest.mock import patch, MagicMock

from core.models import Invoice, ExpenseEntry, RecurringInvoice
from core.services import recurring_invoice_service as svc
from core.services.recurring_invoice_service import (
    calculate_next_due_date, generate_invoice_for_subscription,
    create_expense_from_subscription, generate_due_invoices,
    get_upcoming_subscriptions, get_due_subscriptions,
)
from core.tests.fixtures.factories import RecurringInvoiceFactory


def frozen(today):
    return patch.object(svc, 'user_today', return_value=today)


def _sub(user, recurrence='monthly', start=None, due=None, **kw):
    start = start or date(2024, 1, 1)
    return RecurringInvoiceFactory(
        user=user, recurrence_type=recurrence, start_date=start,
        next_due_date=due or start, **kw)


@pytest.mark.django_db
class TestNextDueDate:
    @pytest.mark.parametrize('recurrence,days', [('weekly', 7), ('biweekly', 14)])
    def test_fixed_day_cycles(self, test_user, recurrence, days):
        sub = _sub(test_user, recurrence, start=date(2024, 3, 1), due=date(2024, 3, 1))
        with frozen(date(2024, 3, 1)):
            # due today -> next one is exactly +7 / +14 days
            assert calculate_next_due_date(sub) == date(2024, 3, 1) + timedelta(days=days)

    def test_custom_days(self, test_user):
        sub = _sub(test_user, 'custom', start=date(2024, 3, 1), due=date(2024, 3, 1), custom_days=10)
        with frozen(date(2024, 3, 1)):
            assert calculate_next_due_date(sub) == date(2024, 3, 11)

    def test_quarterly_is_three_calendar_months(self, test_user):
        sub = _sub(test_user, 'quarterly', start=date(2024, 1, 15), due=date(2024, 1, 15))
        with frozen(date(2024, 1, 15)):
            assert calculate_next_due_date(sub) == date(2024, 4, 15)

    def test_yearly_one_calendar_year(self, test_user):
        sub = _sub(test_user, 'yearly', start=date(2024, 5, 20), due=date(2024, 5, 20))
        with frozen(date(2024, 5, 20)):
            assert calculate_next_due_date(sub) == date(2025, 5, 20)

    def test_monthly_single_step_clamps_to_month_end(self, test_user):
        sub = _sub(test_user, 'monthly', start=date(2024, 1, 31), due=date(2024, 1, 31))
        with frozen(date(2024, 1, 31)):
            assert calculate_next_due_date(sub) == date(2024, 2, 29)   # leap year

    def test_catches_up_over_several_missed_periods(self, test_user):
        sub = _sub(test_user, 'weekly', start=date(2024, 1, 1), due=date(2024, 1, 1))
        with frozen(date(2024, 2, 1)):
            # Jan 1 + 5 weeks = Feb 5 (first date strictly after Feb 1)
            assert calculate_next_due_date(sub) == date(2024, 2, 5)

    def test_paused_returns_none(self, test_user):
        sub = _sub(test_user, status='paused', is_active=False)
        assert calculate_next_due_date(sub) is None

    def test_custom_without_days_returns_none(self, test_user):
        sub = _sub(test_user, 'custom', start=date(2024, 3, 1), due=date(2024, 3, 1), custom_days=None)
        with frozen(date(2024, 3, 1)):
            assert calculate_next_due_date(sub) is None

    def test_monthly_keeps_anchor_day_after_short_month(self, test_user):
        sub = _sub(test_user, 'monthly', start=date(2024, 1, 31), due=date(2024, 2, 29))
        with frozen(date(2024, 2, 29)):
            assert calculate_next_due_date(sub) == date(2024, 3, 31)

    def test_yearly_feb29_returns_to_feb29_in_next_leap_year(self, test_user):
        sub = _sub(test_user, 'yearly', start=date(2024, 2, 29), due=date(2026, 2, 28))
        with frozen(date(2027, 3, 1)):
            # 2027-02-28 is already past today -> next must be 2028-02-29
            assert calculate_next_due_date(sub) == date(2028, 2, 29)


@pytest.mark.django_db
class TestGenerateInvoice:
    def test_generates_invoice_amount_currency_and_advances(self, test_user):
        today = date(2024, 6, 10)
        sub = _sub(test_user, 'monthly', start=date(2024, 6, 10), due=today,
                   amount=Decimal('99.00'), currency='USD')
        with frozen(today):
            inv = generate_invoice_for_subscription(sub)
        assert inv.amount == Decimal('99.00') and inv.currency == 'USD'
        inv.refresh_from_db()
        assert inv.total_amount == Decimal('99.00')       # no tax / discount
        sub.refresh_from_db()
        assert sub.total_generated == 1
        assert sub.next_due_date == date(2024, 7, 10)
        assert sub.last_generated_date == today

    def test_not_due_yet_generates_nothing(self, test_user):
        sub = _sub(test_user, start=date(2024, 6, 1), due=date(2024, 7, 1))
        with frozen(date(2024, 6, 10)):
            assert generate_invoice_for_subscription(sub) is None
        assert Invoice.objects.count() == 0

    def test_idempotent_second_run_same_day(self, test_user):
        today = date(2024, 6, 10)
        _sub(test_user, start=today, due=today)
        with frozen(today):
            first = generate_due_invoices()
            second = generate_due_invoices()
        assert first['invoices_generated'] == 1 and second['invoices_generated'] == 0
        assert Invoice.objects.count() == 1

    def test_end_date_today_generates_last_invoice_then_completes(self, test_user):
        today = date(2024, 6, 10)
        sub = _sub(test_user, start=today, due=today, end_date=today)
        with frozen(today):
            assert generate_invoice_for_subscription(sub) is not None
        sub.refresh_from_db()
        assert sub.status == 'completed' and sub.is_active is False

    def test_ended_subscription_is_completed_without_invoice(self, test_user):
        sub = _sub(test_user, start=date(2024, 1, 1), due=date(2024, 6, 1), end_date=date(2024, 5, 31))
        with frozen(date(2024, 6, 10)):
            assert generate_invoice_for_subscription(sub) is None
        sub.refresh_from_db()
        assert sub.status == 'completed'

    def test_expense_uses_invoice_total_and_currency(self, test_user):
        today = date(2024, 6, 10)
        sub = _sub(test_user, start=today, due=today, amount=Decimal('45.50'), currency='EUR',
                   auto_create_expense=True)
        with frozen(today):
            inv = generate_invoice_for_subscription(sub)
            inv.refresh_from_db()   # see BUG-21: the in-memory invoice cannot compute total_amount
            exp = create_expense_from_subscription(sub, inv)
        assert exp.amount == Decimal('45.50') and exp.currency == 'EUR' and exp.date == today
        assert ExpenseEntry.objects.filter(user=test_user).count() == 1

    def test_due_run_creates_auto_expense(self, test_user):
        today = date(2024, 6, 10)
        _sub(test_user, start=today, due=today, amount=Decimal('45.50'), auto_create_expense=True)
        with frozen(today):
            res = generate_due_invoices()
        assert res == {'invoices_generated': 1, 'expenses_created': 1}
        assert ExpenseEntry.objects.filter(user=test_user, amount=Decimal('45.50')).count() == 1

    def test_auto_expense_disabled_creates_none(self, test_user):
        today = date(2024, 6, 10)
        sub = _sub(test_user, start=today, due=today, auto_create_expense=False)
        with frozen(today):
            inv = generate_invoice_for_subscription(sub)
        assert create_expense_from_subscription(sub, inv) is None

    def test_user_filter_isolates_subscriptions(self, test_user):
        from core.tests.fixtures.factories import UserFactory
        other = UserFactory()
        today = date(2024, 6, 10)
        _sub(test_user, start=today, due=today)
        _sub(other, start=today, due=today)
        with frozen(today):
            assert generate_due_invoices(user=test_user)['invoices_generated'] == 1


@pytest.mark.django_db
class TestQueries:
    def test_upcoming_window_is_inclusive_and_excludes_overdue(self, test_user):
        today = date(2024, 6, 10)
        inside = _sub(test_user, start=today, due=today + timedelta(days=7))
        _sub(test_user, start=today, due=today + timedelta(days=8))
        _sub(test_user, start=today, due=today - timedelta(days=1))
        with frozen(today):
            ids = [s.id for s in get_upcoming_subscriptions(test_user, 7)]
        assert ids == [inside.id]

    def test_due_includes_today_and_overdue(self, test_user):
        today = date(2024, 6, 10)
        a = _sub(test_user, start=today, due=today)
        b = _sub(test_user, start=today, due=today - timedelta(days=5))
        _sub(test_user, start=today, due=today + timedelta(days=1))
        with frozen(today):
            ids = {s.id for s in get_due_subscriptions(test_user)}
        assert ids == {a.id, b.id}


@pytest.mark.django_db(transaction=True)
class TestAtomicity:
    def test_failed_generation_leaves_no_orphan_invoice(self, test_user):
        today = date(2024, 6, 10)
        sub = _sub(test_user, 'custom', start=today, due=today, custom_days=None)
        with frozen(today):
            result = generate_invoice_for_subscription(sub)
        assert result is None
        assert Invoice.objects.count() == 0
