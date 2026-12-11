from datetime import date
from decimal import Decimal

import pytest
from freezegun import freeze_time

from core.models import ExpenseEntry, Invoice
from core.services.analytics import predict_future_expenses_from_subscriptions
from core.services.recurring_invoice_service import generate_due_invoices
from core.tests.fixtures.factories import BudgetFactory, ExpenseCategoryFactory, ExpenseEntryFactory, RecurringInvoiceFactory


pytestmark = pytest.mark.django_db


@pytest.fixture
def authenticated_api_client(test_user):
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_authenticate(test_user)
    return client


@freeze_time('2026-01-15')
def test_budget_rollup_counts_an_overlapping_expense_once(authenticated_api_client, test_user):
    category = ExpenseCategoryFactory(user=test_user)
    payload = {
        'name': 'Food', 'amount': '100.00', 'currency': 'USD', 'period': 'monthly',
        'start_date': '2026-01-01', 'end_date': '2026-01-31', 'category': category.pk,
    }
    resource = authenticated_api_client.post('/api/budgets/', payload, format='json')
    assert resource.status_code == 201, resource.content
    assert resource.json()['category_id'] == category.pk
    BudgetFactory(user=test_user, category=None, start_date=date(2026, 1, 1),
                  end_date=date(2026, 1, 31), period='monthly', amount=Decimal('100'))
    ExpenseEntryFactory(user=test_user, category=category, date=date(2026, 1, 10), amount=Decimal('150'))
    assert authenticated_api_client.get(f"/api/budgets/{resource.json()['id']}/").json()['progress_percentage'] == 150.0
    assert authenticated_api_client.get('/api/budgets/summary/').json()['periods'][0]['spent'] == '150.00'


@freeze_time('2026-01-15')
def test_invoice_summary_ignores_cancelled_and_draft_and_uses_item_total(authenticated_api_client):
    for status, number in [('sent', 'I-1'), ('cancelled', 'I-2'), ('draft', 'I-3')]:
        response = authenticated_api_client.post('/api/invoices/', {
            'invoice_number': number, 'issue_date': '2026-01-01', 'due_date': '2026-01-31',
            'client_name': 'Test', 'currency': 'USD', 'status': status,
            'items': [{'quantity': '2', 'price': '50'}],
            'tax_percentage': '10', 'discount_percentage': '10',
        }, format='json')
        assert response.status_code == 201, response.content
        assert response.json()['total_amount'] == 99
    summary = authenticated_api_client.get('/api/invoices/summary/').json()
    assert summary['outstanding'] == '99.00'
    assert summary['paid'] == '0.00'


def test_weekly_forecast_and_generation_preserve_each_occurrence(test_user):
    subscription = RecurringInvoiceFactory(
        user=test_user, amount=Decimal('10'), currency='USD', recurrence_type='weekly',
        start_date=date(2026, 1, 8), next_due_date=date(2026, 1, 8), end_date=date(2026, 1, 31),
        auto_create_expense=True,
    )
    with freeze_time('2026-01-01'):
        assert predict_future_expenses_from_subscriptions(test_user, 1) == [
            {'month': '2026-01', 'predicted_amount': 40.0},
        ]
    with freeze_time('2026-02-01'):
        assert generate_due_invoices(test_user) == {'invoices_generated': 4, 'expenses_created': 4}
        assert generate_due_invoices(test_user) == {'invoices_generated': 0, 'expenses_created': 0}
    assert Invoice.objects.filter(subscription=subscription).count() == 4
    assert ExpenseEntry.objects.filter(user=test_user).count() == 4
