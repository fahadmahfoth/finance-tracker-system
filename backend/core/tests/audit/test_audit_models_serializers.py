"""Audit: serializer computed fields and validation for Goal / Budget / RecurringInvoice."""
import pytest
from datetime import date
from decimal import Decimal

from freezegun import freeze_time

from core.serializers import (
    GoalSerializer, BudgetSerializer, InvoiceSerializer, RecurringInvoiceSerializer,
)
from core.tests.fixtures.factories import (
    GoalFactory, BudgetFactory, ExpenseCategoryFactory, ExpenseEntryFactory,
    RecurringInvoiceFactory,
)


@pytest.mark.django_db
class TestGoalSerializer:
    def test_progress_is_float_and_capped(self, test_user):
        g = GoalFactory(user=test_user, target_amount=Decimal('1000'), current_amount=Decimal('1500'),
                        status='achieved')
        assert GoalSerializer(g).data['progress_percentage'] == 100.0

    @freeze_time('2024-01-01')
    def test_current_above_target_rejected_unless_achieved(self):
        base = dict(title='t', target_amount='100', current_amount='150', start_date='2024-01-01',
                    end_date='2024-12-31', category='saving')
        assert not GoalSerializer(data=dict(base, status='active')).is_valid()
        assert GoalSerializer(data=dict(base, status='achieved')).is_valid()

    def test_progress_percentage_rounded_to_two_decimals(self, test_user):
        g = GoalFactory(user=test_user, target_amount=Decimal('3'), current_amount=Decimal('1'))
        v = GoalSerializer(g).data['progress_percentage']
        assert v == round(v, 2)


@pytest.mark.django_db
class TestBudgetSerializer:
    def test_numbers_serialised_as_floats(self, test_user):
        cat = ExpenseCategoryFactory(user=test_user)
        b = BudgetFactory(user=test_user, category=None, amount=Decimal('200'), currency='USD',
                          start_date=date(2024, 6, 1), end_date=date(2024, 6, 30))
        ExpenseEntryFactory(user=test_user, category=cat, amount=Decimal('50'), date=date(2024, 6, 5),
                            currency='USD')
        d = BudgetSerializer(b).data
        assert (d['spent_amount'], d['remaining_amount'], d['progress_percentage']) == (50.0, 150.0, 25.0)


@pytest.mark.django_db
class TestInvoiceSerializerNumbers:
    def test_total_serialised_to_cents(self):
        from core.models import Invoice
        inv = Invoice(amount=Decimal('100.01'), tax_percentage=Decimal('7.5'),
                      discount_percentage=Decimal('33.33'))
        d = InvoiceSerializer(inv).data
        assert d['total_amount'] == 71.68
        assert d['discount_amount'] == 33.33


@pytest.mark.django_db
class TestRecurringInvoiceSerializerValidation:
    def _custom_sub(self, user):
        return RecurringInvoiceFactory(user=user, recurrence_type='custom', start_date=date(2024, 1, 1),
                                       next_due_date=date(2024, 1, 1))

    def test_custom_requires_custom_days_on_create(self):
        base = dict(name='n', amount='5', currency='USD', start_date='2024-01-01',
                    next_due_date='2024-01-01', recurrence_type='custom')
        assert not RecurringInvoiceSerializer(data=base).is_valid()
        assert RecurringInvoiceSerializer(data=dict(base, custom_days=10)).is_valid()

    def test_non_custom_must_not_have_custom_days(self):
        base = dict(name='n', amount='5', currency='USD', start_date='2024-01-01',
                    next_due_date='2024-01-01', recurrence_type='monthly', custom_days=10)
        assert not RecurringInvoiceSerializer(data=base).is_valid()

    def test_patch_custom_days_on_custom_subscription(self, test_user):
        sub = self._custom_sub(test_user)
        sub.custom_days = 10
        sub.save()
        s = RecurringInvoiceSerializer(instance=sub, data={'custom_days': 14}, partial=True)
        assert s.is_valid(), s.errors

    def test_patch_end_date_before_stored_start_rejected(self, test_user):
        sub = self._custom_sub(test_user)
        s = RecurringInvoiceSerializer(instance=sub, data={'end_date': '2023-01-01'}, partial=True)
        assert not s.is_valid()

    @freeze_time('2024-06-10')
    def test_serialised_computed_fields(self, test_user):
        sub = RecurringInvoiceFactory(user=test_user, amount=Decimal('10'), total_generated=2,
                                      start_date=date(2024, 1, 1), next_due_date=date(2024, 6, 12),
                                      end_date=None)
        d = RecurringInvoiceSerializer(sub).data
        assert d['is_due_soon'] is True
        assert d['days_until_due'] == 2
        assert d['total_paid'] == 0.0
        assert d['remaining_occurrences'] is None
