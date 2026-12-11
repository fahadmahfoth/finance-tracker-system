"""
Tests for recurring_invoice_service.calculate_next_due_date.
"""
import pytest
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from core.services.recurring_invoice_service import calculate_next_due_date
from core.tests.fixtures.factories import RecurringInvoiceFactory


@pytest.mark.django_db
class TestCalculateNextDueDate:
    def test_future_due_date_kept(self, test_user):
        future = date.today() + timedelta(days=10)
        sub = RecurringInvoiceFactory(
            user=test_user, recurrence_type='monthly',
            next_due_date=future, start_date=date.today(),
        )
        assert calculate_next_due_date(sub) == future

    def test_advances_past_many_overdue_periods(self, test_user):
        """A subscription 5 months overdue must land in the FUTURE, not just +1."""
        old_due = date.today() - timedelta(days=150)  # ~5 months ago
        sub = RecurringInvoiceFactory(
            user=test_user, recurrence_type='monthly',
            next_due_date=old_due, start_date=old_due,
        )
        result = calculate_next_due_date(sub)
        assert result > date.today()

    def test_monthly_handles_day_31_safely(self, test_user):
        """Jan 31 monthly -> should not raise and should reach the future."""
        sub = RecurringInvoiceFactory(
            user=test_user, recurrence_type='monthly',
            next_due_date=date(2023, 1, 31), start_date=date(2023, 1, 31),
        )
        result = calculate_next_due_date(sub)
        assert result > date.today()

    def test_weekly_advances_to_future(self, test_user):
        sub = RecurringInvoiceFactory(
            user=test_user, recurrence_type='weekly',
            next_due_date=date.today() - timedelta(days=30),
            start_date=date.today() - timedelta(days=30),
        )
        result = calculate_next_due_date(sub)
        assert result > date.today()

    def test_inactive_returns_none(self, test_user):
        sub = RecurringInvoiceFactory(
            user=test_user, recurrence_type='monthly',
            next_due_date=date.today() - timedelta(days=5),
            start_date=date.today() - timedelta(days=40),
            is_active=False, status='paused',
        )
        assert calculate_next_due_date(sub) is None
