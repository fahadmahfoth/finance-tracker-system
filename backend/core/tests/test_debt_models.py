"""
Model-property tests for Debt / DebtPayment (Phase 2).
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta

from django.utils import timezone

from core.models import DebtPayment
from core.tests.fixtures.factories import DebtFactory, DebtPaymentFactory


@pytest.mark.django_db
class TestDebtNextPaymentDate:
    def test_day_31_due_date_does_not_crash(self, test_user):
        """A Jan-31 monthly due date must advance without ValueError."""
        debt = DebtFactory(
            user=test_user, payment_schedule='monthly',
            due_date=date(2023, 1, 31),
        )
        # Previously .replace(month=2) raised ValueError for day 31.
        next_date = debt.next_payment_date
        assert next_date is not None
        assert next_date > timezone.now().date()

    def test_future_due_date_returned_as_is(self, test_user):
        future = timezone.now().date() + timedelta(days=20)
        debt = DebtFactory(user=test_user, payment_schedule='monthly', due_date=future)
        assert debt.next_payment_date == future


@pytest.mark.django_db
class TestDebtCompletionPercentage:
    def test_clamped_to_zero_when_remaining_exceeds_total(self, test_user):
        debt = DebtFactory(
            user=test_user,
            total_amount=Decimal('1000'), remaining_amount=Decimal('1500'),
        )
        assert debt.completion_percentage == 0

    def test_clamped_to_100_when_overpaid(self, test_user):
        debt = DebtFactory(
            user=test_user,
            total_amount=Decimal('1000'), remaining_amount=Decimal('0'),
        )
        assert debt.completion_percentage == 100


@pytest.mark.django_db
class TestDebtPaymentDelete:
    def test_delete_revives_debt_and_clears_end_date(self, test_user):
        debt = DebtFactory(
            user=test_user,
            total_amount=Decimal('1000'), remaining_amount=Decimal('1000'),
            monthly_payment=Decimal('1000'),
        )
        # Full payment marks the debt inactive and sets end_date.
        payment = DebtPaymentFactory(
            debt=debt, amount=Decimal('1000'), payment_date=date.today(),
        )
        debt.refresh_from_db()
        assert debt.is_active is False
        assert debt.end_date is not None

        # Deleting the payment revives the debt and must clear the stale end_date.
        payment.delete()
        debt.refresh_from_db()
        assert debt.is_active is True
        assert debt.remaining_amount == Decimal('1000')
        assert debt.end_date is None
