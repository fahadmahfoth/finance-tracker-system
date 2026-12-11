"""Audit: Invoice totals / overdue and RecurringInvoice properties."""
import pytest
from datetime import date, timedelta
from decimal import Decimal

from freezegun import freeze_time

from core.models import Invoice
from core.serializers import InvoiceSerializer
from core.tests.fixtures.factories import RecurringInvoiceFactory, InvoiceFactory


def _inv(amount, tax='0', discount='0'):
    return Invoice(amount=Decimal(amount), tax_percentage=Decimal(tax),
                   discount_percentage=Decimal(discount))


class TestInvoiceMath:
    def test_subtotal_is_amount(self):
        assert _inv('250.50').subtotal == Decimal('250.50')

    def test_discount_before_tax(self):
        assert _inv('1000', '5', '10').total_amount == Decimal('945')

    def test_amounts_are_rounded_to_cents(self):
        inv = _inv('100.01', '7.5', '33.33')
        cent = Decimal('0.01')
        for value in (inv.discount_amount, inv.tax_amount, inv.total_amount):
            assert value == value.quantize(cent), value
        assert inv.total_amount == Decimal('71.68')


@pytest.mark.django_db
class TestInvoiceOverdue:
    @freeze_time('2024-06-10')
    def test_overdue_rules(self):
        sent_past = Invoice(status='sent', due_date=date(2024, 6, 9))
        due_today = Invoice(status='sent', due_date=date(2024, 6, 10))
        paid_past = Invoice(status='paid', due_date=date(2024, 6, 1))
        cancelled_past = Invoice(status='cancelled', due_date=date(2024, 6, 1))
        assert sent_past.is_overdue is True
        assert due_today.is_overdue is False
        assert paid_past.is_overdue is False
        assert cancelled_past.is_overdue is False


@pytest.mark.django_db
class TestInvoiceSerializerValidation:
    def _data(self, **kw):
        d = dict(invoice_number='INV-1', client_name='ACME', amount='100.00', currency='USD',
                 tax_percentage='5', discount_percentage='10', status='draft',
                 issue_date='2024-06-01', due_date='2024-06-30', items=[])
        d.update(kw)
        return d

    def test_valid_payload_accepted_and_numbers_serialised(self):
        s = InvoiceSerializer(data=self._data())
        assert s.is_valid(), s.errors
        inv = Invoice(**{k: v for k, v in s.validated_data.items()})
        assert inv.total_amount == Decimal('94.5')

    def test_discount_over_100_rejected(self):
        s = InvoiceSerializer(data=self._data(discount_percentage='150'))
        assert not s.is_valid()

    def test_due_before_issue_rejected(self):
        s = InvoiceSerializer(data=self._data(issue_date='2024-06-30', due_date='2024-06-01'))
        assert not s.is_valid()


@pytest.mark.django_db
class TestRecurringInvoice:
    def _sub(self, test_user, **kw):
        d = dict(user=test_user, amount=Decimal('10'), currency='USD', recurrence_type='monthly',
                 custom_days=None, start_date=date(2024, 1, 1), end_date=None,
                 next_due_date=date(2024, 1, 1), is_active=True, status='active')
        d.update(kw)
        return RecurringInvoiceFactory(**d)

    @freeze_time('2024-06-10')
    def test_due_soon_window(self, test_user):
        assert self._sub(test_user, next_due_date=date(2024, 6, 10)).is_due_soon is True
        assert self._sub(test_user, next_due_date=date(2024, 6, 17)).is_due_soon is True
        assert self._sub(test_user, next_due_date=date(2024, 6, 18)).is_due_soon is False
        assert self._sub(test_user, next_due_date=date(2024, 6, 12), status='paused').is_due_soon is False

    @freeze_time('2024-06-10')
    def test_days_until_due_future_and_inactive(self, test_user):
        assert self._sub(test_user, next_due_date=date(2024, 6, 15)).days_until_due == 5
        assert self._sub(test_user, next_due_date=date(2024, 6, 15), status='paused').days_until_due is None

    @freeze_time('2024-06-10')
    def test_overdue_subscription_is_distinguishable_from_due_today(self, test_user):
        overdue = self._sub(test_user, next_due_date=date(2024, 6, 1))
        today = self._sub(test_user, next_due_date=date(2024, 6, 10))
        assert overdue.days_until_due != today.days_until_due
        assert overdue.is_due_soon or overdue.days_until_due < 0

    def test_total_paid_uses_settled_invoices_at_their_original_amounts(self, test_user):
        subscription = self._sub(test_user, amount=Decimal('12.50'), total_generated=3)
        InvoiceFactory(user=test_user, subscription=subscription, status='paid', amount=Decimal('15'), tax_percentage=0, discount_percentage=0)
        InvoiceFactory(user=test_user, subscription=subscription, status='sent', amount=Decimal('12.50'))
        assert subscription.total_paid == Decimal('15')

    @freeze_time('2024-01-01')
    def test_remaining_unlimited_and_ended(self, test_user):
        assert self._sub(test_user, end_date=None).remaining_occurrences is None
        with freeze_time('2025-01-01'):
            assert self._sub(test_user, end_date=date(2024, 12, 31), status='completed').remaining_occurrences == 0

    @freeze_time('2024-01-01')
    def test_weekly_and_biweekly_and_custom_count(self, test_user):
        # Jan 1, 8, 15, 22, 29
        assert self._sub(test_user, recurrence_type='weekly', end_date=date(2024, 1, 29)).remaining_occurrences == 5
        # Jan 1, 15, 29
        assert self._sub(test_user, recurrence_type='biweekly', end_date=date(2024, 1, 29)).remaining_occurrences == 3
        # every 10 days: 1, 11, 21, 31
        assert self._sub(test_user, recurrence_type='custom', custom_days=10,
                         end_date=date(2024, 1, 31)).remaining_occurrences == 4

    @freeze_time('2024-01-01')
    def test_calendar_based_recurrences_count_exactly(self, test_user):
        monthly = self._sub(test_user, recurrence_type='monthly', end_date=date(2024, 12, 31))
        quarterly = self._sub(test_user, recurrence_type='quarterly', end_date=date(2024, 12, 31))
        yearly = self._sub(test_user, recurrence_type='yearly', end_date=date(2025, 12, 31))
        assert (monthly.remaining_occurrences, quarterly.remaining_occurrences,
                yearly.remaining_occurrences) == (12, 4, 2)
