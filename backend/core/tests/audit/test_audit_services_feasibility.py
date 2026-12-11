from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient

from core.models import CurrencyExchangeRate, Project, ProjectExpense, ProjectRevenue
from core.services.project_feasibility import analyze_project_feasibility, project_cash_flow


pytestmark = pytest.mark.django_db


@pytest.fixture
def project(test_user):
    return Project.objects.create(
        user=test_user, title='Project', client_name='Client', budget=1000, cost_estimate=0,
        initial_investment=Decimal('1000'), discount_rate=Decimal('0'), currency='USD',
        start_date=date(2024, 1, 1), end_date=date(2024, 1, 31),
    )


def revenue(project, amount, on=date(2024, 1, 31), **kwargs):
    return ProjectRevenue.objects.create(project=project, source='Sales', amount=amount, date=on, **kwargs)


def expense(project, amount, on=date(2024, 1, 31), **kwargs):
    return ProjectExpense.objects.create(project=project, name='Costs', amount=amount, date=on, **kwargs)


def test_metrics_share_the_same_investment_and_period_cash_flows(project):
    revenue(project, 1200)
    metrics = analyze_project_feasibility(project)
    assert metrics['cash_flows'] == [Decimal('-1000'), Decimal('1200')]
    assert metrics['npv'] == 200
    assert metrics['profitability_index'] == Decimal('1.20')
    assert metrics['irr'] == pytest.approx(Decimal('20'), abs=Decimal('0.0000001'))
    assert metrics['roi'] == 20
    assert metrics['payback_period'] == Decimal('0.83')


def test_annual_discount_rate_is_converted_to_monthly(project):
    project.discount_rate = Decimal('12')
    revenue(project, 1200)
    monthly_multiplier = Decimal('1.12') ** (Decimal(1) / 12)
    assert analyze_project_feasibility(project)['npv'] == 1200 / monthly_multiplier - 1000


def test_initial_capital_is_recorded_once(project):
    expense(project, 1000, project.start_date, category='capital')
    revenue(project, 1200)
    assert project_cash_flow(project) == [-1000, 1200]


def test_inconsistent_explicit_and_recorded_initial_capital_is_reported(project):
    expense(project, 400, project.start_date, category='capital')
    with pytest.raises(ValidationError):
        project_cash_flow(project)


def test_zero_cash_flows_have_no_unique_irr_or_payback(project):
    project.initial_investment = Decimal('0')
    data = analyze_project_feasibility(project)
    assert data['npv'] == 0 and data['irr'] is None and data['payback_period'] is None


def test_investment_without_recovery_has_negative_npv_and_unknown_payback(project):
    metrics = analyze_project_feasibility(project)
    assert metrics['npv'] == -1000 and metrics['payback_period'] is None


def test_multiple_changes_of_sign_mark_irr_ambiguous(project):
    project.end_date = date(2024, 2, 29)
    revenue(project, 1500)
    expense(project, 600, on=date(2024, 2, 15))
    assert analyze_project_feasibility(project)['irr'] is None


def test_counterpart_currency_is_converted_before_cash_flow_math(project):
    CurrencyExchangeRate.objects.create(from_currency='EUR', to_currency='USD', rate=Decimal('1.2'), date=date(2024, 1, 31))
    revenue(project, 1000, currency='EUR')
    assert project_cash_flow(project) == [-1000, 1200]


def test_calendar_period_and_recurrence_are_anchored_to_entry(project):
    project.start_date = date(2024, 1, 15)
    project.end_date = date(2024, 4, 30)
    revenue(project, 99, on=date(2024, 1, 14))
    revenue(project, 100, on=date(2024, 1, 31), is_recurring=True, frequency='quarterly')
    assert project_cash_flow(project) == [-1000, 100, 0, 0, 100]


def test_break_even_uses_cost_behavior_and_margin(project):
    revenue(project, 1000)
    expense(project, 200, cost_behavior='fixed', is_recurring=True, frequency='monthly')
    expense(project, 400, cost_behavior='variable')
    assert analyze_project_feasibility(project)['break_even_point'] == Decimal(200) / Decimal('.6')


@pytest.mark.parametrize('behavior', ['variable', ''])
def test_unreachable_or_unclassified_break_even_is_unavailable(project, behavior):
    revenue(project, 300)
    expense(project, 450, cost_behavior=behavior)
    assert analyze_project_feasibility(project)['break_even_point'] is None


def test_owned_project_returns_real_feasibility_and_accepts_cash_entries(project, test_user):
    client = APIClient()
    client.force_authenticate(test_user)
    base = f'/api/projects/{project.pk}'
    res = client.post(f'{base}/cash-flows/revenue/', {
        'name': 'First receipt', 'date': '2024-01-31', 'amount': '1200', 'currency': 'USD',
    }, format='json')
    assert res.status_code == 201, res.content
    metrics = client.get(f'{base}/feasibility/').json()
    assert metrics['npv'] == 200 and metrics['profitability_index'] == 1.2
    cash_id = res.json()['id']
    updated = client.patch(f'{base}/cash-flows/revenue/{cash_id}/', {'amount': '1300'}, format='json')
    assert updated.status_code == 200, updated.content
    assert client.get(f'{base}/feasibility/').json()['npv'] == 300
