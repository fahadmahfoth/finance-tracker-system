"""
Audit of core/services/predictive_analytics.py, PredictiveAnalyticsView and AIPredictionView.

"Today" is frozen at 2026-03-15.  The forecast looks back 180 days (start = 2025-09-16) and
90 days for the "recent" window (>= 2025-12-15), so entries placed at -10/-40/-70 days fall in
both windows and entries at -100/-130/-160 days only in the 180-day window.
"""
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

import pytest
from freezegun import freeze_time

from core.services.predictive_analytics import (
    predict_future_expenses,
    predict_future_income,
    predict_goal_achievement,
)
from core.tests.audit.audit_analytics_helpers import (
    add_expense,
    add_income,
    make_category,
    make_source,
    seed_rates,
)
from core.tests.fixtures.factories import GoalFactory

pytestmark = pytest.mark.django_db

TODAY = date(2026, 3, 15)
RECENT = (10, 40, 70)        # inside the 90-day window
OLDER = (100, 130, 160)      # only inside the 180-day window


@pytest.fixture
def authenticated_api_client(test_user):
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=test_user)  # JWT is clock dependent; time is frozen here
    return client


def _on(offset):
    return TODAY - timedelta(days=offset)


@freeze_time('2026-03-15 12:00:00')
class TestForecastMath:
    def test_steady_six_month_history_forecasts_flat(self, test_user):
        src = make_source(test_user)
        for off in RECENT + OLDER:
            add_income(test_user, 1000, _on(off), source=src)
        res = predict_future_income(test_user, months_ahead=3)
        # 6 * 1000 / 6 = 1000 ; last 3 months 3 * 1000 / 3 = 1000 ; growth 0 %
        assert res['historical_average'] == pytest.approx(6000 * 30 / 161)
        assert res['recent_average'] == pytest.approx(1000.0)
        assert res['growth_rate'] is None
        for row in res['predictions']:
            duration = (date.fromisoformat(row['to']) - date.fromisoformat(row['from'])).days + 1
            assert row['predicted_income'] == pytest.approx(res['recent_average'] / 30 * duration)
        assert [p['month'] for p in res['predictions']] == [1, 2, 3]

    def test_forecast_converts_currencies_before_averaging(self, test_user):
        seed_rates()
        src = make_source(test_user)
        for off in RECENT + OLDER:
            add_income(test_user, 1000, _on(off), source=src, currency='EUR')  # 1100 USD each
        res = predict_future_income(test_user, months_ahead=1)
        # 6 * 1100 / 6 = 1100
        assert res['predictions'][0]['predicted_income'] == pytest.approx(1100.0 * 31 / 30)

    def test_no_history_gives_unavailable_forecast(self, test_user):
        res = predict_future_expenses(test_user, months_ahead=2)
        assert [p['predicted_expense'] for p in res['predictions']] == [None, None]
        assert res['growth_rate'] is None

    def test_three_months_of_flat_history_is_not_reported_as_growth(self, test_user):
        src = make_source(test_user)
        for off in RECENT:
            add_income(test_user, 1000, _on(off), source=src)
        res = predict_future_income(test_user, months_ahead=3)
        # truth: 1000 per month every month -> growth 0 %, forecast 1000 each month
        # actual: hist = 3000/6 = 500 ; recent = 1000 ; growth = +100 % ; forecast 2000/3000/4000
        assert res['growth_rate'] is None
        for row in res['predictions']:
            duration = (date.fromisoformat(row['to']) - date.fromisoformat(row['from'])).days + 1
            assert row['predicted_income'] == pytest.approx(res['recent_average'] / 30 * duration)

    def test_forecast_never_goes_negative(self, test_user):
        cat = make_category(test_user)
        for off in OLDER:
            add_expense(test_user, 1000, _on(off), category=cat)
        for off in RECENT:
            add_expense(test_user, 100, _on(off), category=cat)
        res = predict_future_expenses(test_user, months_ahead=3)
        # hist = (3*1000 + 3*100)/6 = 550 ; recent = 300/3 = 100 ; growth = (100-550)/550 = -0.818
        # month1 = 100*(1-0.818) = 18.2 ; month2 = 100*(1-1.636) = -63.6 ; month3 = -145.5
        assert all(p['predicted_expense'] >= 0 for p in res['predictions'])

    def test_no_data_forecast_is_not_labelled_medium_confidence(self, test_user):
        res = predict_future_income(test_user, months_ahead=1)
        assert res['predictions'][0]['confidence'] == 'insufficient_data'


@freeze_time('2026-03-15 12:00:00')
class TestGoalAchievementPrediction:
    def _goal(self, user, category, target, current, days=30):
        return GoalFactory(
            user=user, category=category, target_amount=Decimal(target),
            current_amount=Decimal(current), status='active',
            start_date=TODAY - timedelta(days=60), end_date=TODAY + timedelta(days=days),
        )

    def test_income_goal_on_track(self, test_user):
        goal = self._goal(test_user, 'income', '3000', '0')
        add_income(test_user, 6000, _on(5))
        res = predict_goal_achievement(test_user, goal)
        # required = (3000 - 0) / 30 = 100/day ; history = 6000 / 30 = 200/day
        assert res['required_daily'] == pytest.approx(100.0)
        assert res['historical_daily'] == pytest.approx(200.0)
        assert res['achievable'] is True

    @pytest.mark.parametrize('income,expense,expected', [
        (6000, 1500, True),    # net saving 4500/30 = 150/day >= 100/day required
        (0, 6000, False),      # saves nothing; but expenses 200/day >= 100 -> reported achievable
    ])
    def test_saving_goal_uses_savings_not_expenses(self, test_user, income, expense, expected):
        goal = self._goal(test_user, 'saving', '3000', '0')
        if income:
            add_income(test_user, income, _on(5))
        add_expense(test_user, expense, _on(6))
        res = predict_goal_achievement(test_user, goal)
        assert res['achievable'] is expected

    def test_over_achieved_goal_has_no_negative_requirement(self, test_user):
        goal = self._goal(test_user, 'income', '3000', '5000')
        res = predict_goal_achievement(test_user, goal)
        # remaining = 3000 - 5000 = -2000 ; / 30 = -66.67
        assert res['required_daily'] >= 0

    def test_ended_goal_short_circuits(self, test_user):
        goal = self._goal(test_user, 'income', '3000', '0', days=-1)
        res = predict_goal_achievement(test_user, goal)
        assert res['achievable'] is False
        assert res['message'] == 'Goal period has ended'


@freeze_time('2026-03-15 12:00:00')
class TestPredictiveViews:
    def test_predictive_view_shape_and_month_count(self, authenticated_api_client, test_user):
        self_goal = GoalFactory(user=test_user, category='income', status='active',
                                target_amount=Decimal('1000'), current_amount=Decimal('0'),
                                start_date=TODAY, end_date=TODAY + timedelta(days=10))
        data = authenticated_api_client.get('/api/analytics/predictive/?months=4').json()
        assert len(data['income_predictions']['predictions']) == 4
        assert len(data['expense_predictions']['predictions']) == 4
        assert data['goal_predictions'][0]['goal_id'] == self_goal.id

    def test_predictive_view_rejects_non_numeric_months(self, authenticated_api_client):
        authenticated_api_client.raise_request_exception = False
        resp = authenticated_api_client.get('/api/analytics/predictive/?months=abc')
        assert resp.status_code == 400   # actual: 500 (ValueError)


class _FakeTrainer:
    def __init__(self, preds):
        self._preds = preds

    def predict_with_saved_model(self, user, model_type, days_ahead):
        return {'predictions': self._preds} if self._preds else None

    def get_model_accuracy(self, user, model_type):
        return 0.8


@freeze_time('2026-03-15 12:00:00')
class TestAIPredictionView:
    URL = '/api/ai/predictions/'

    def _get(self, client, query, preds):
        with mock.patch('core.services.ml_learning.NeuralNetworkTrainer',
                        return_value=_FakeTrainer(preds)):
            return client.get(self.URL + query)

    def test_total_and_average_are_consistent_with_predictions(self, authenticated_api_client):
        resp = self._get(authenticated_api_client, '?type=expense&days=3', [10.0, 20.0, 60.0])
        data = resp.json()
        assert resp.status_code == 200
        assert data['total_predicted'] == pytest.approx(90.0)    # 10 + 20 + 60
        assert data['average_daily'] == pytest.approx(30.0)      # 90 / 3
        assert data['days_ahead'] == 3

    @pytest.mark.parametrize('query', ['?type=foo', '?days=0', '?days=366'])
    def test_invalid_parameters_are_rejected(self, authenticated_api_client, query):
        assert self._get(authenticated_api_client, query, [1.0]).status_code == 400

    def test_no_predictions_returns_400(self, authenticated_api_client):
        assert self._get(authenticated_api_client, '?days=5', None).status_code == 400

    def test_non_numeric_days_is_a_400(self, authenticated_api_client):
        authenticated_api_client.raise_request_exception = False
        assert self._get(authenticated_api_client, '?days=abc', [1.0]).status_code == 400
