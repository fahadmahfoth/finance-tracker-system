"""
Tests for analytics.analyze_goal_compliance.

Regressions covered:
  1. The return used to be INSIDE the goal loop, so only the first goal was
     ever returned. It must return one entry per active goal.
  2. Income/expense sums were raw Sum('amount') with no currency conversion.
     Multi-currency entries must be converted to the user's base currency.
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta

from core.services.analytics import analyze_goal_compliance
from core.tests.fixtures.factories import (
    GoalFactory, IncomeSourceFactory, IncomeEntryFactory,
    CurrencyExchangeRateFactory,
)


@pytest.mark.django_db
class TestAnalyzeGoalCompliance:
    def test_returns_entry_for_every_active_goal(self, test_user):
        # test_user base currency is USD
        GoalFactory(user=test_user, status='active', category='saving')
        GoalFactory(user=test_user, status='active', category='income')
        GoalFactory(user=test_user, status='active', category='expense_reduction')

        start = date.today() - timedelta(days=30)
        end = date.today()
        result = analyze_goal_compliance(test_user, start, end)

        assert isinstance(result, list)
        assert len(result) == 3  # previously only 1 was returned

    def test_empty_when_no_active_goals(self, test_user):
        GoalFactory(user=test_user, status='achieved', category='saving')
        result = analyze_goal_compliance(
            test_user, date.today() - timedelta(days=30), date.today()
        )
        assert result == []

    def test_income_goal_converts_currency_to_base(self, test_user):
        # Base is USD; income entry is in EUR and must be converted.
        CurrencyExchangeRateFactory(
            from_currency='EUR', to_currency='USD',
            rate=Decimal('2'), date=date.today(),
        )
        goal = GoalFactory(
            user=test_user, status='active', category='income',
            target_amount=Decimal('400'), start_date=date.today() - timedelta(days=10),
            end_date=date.today() + timedelta(days=10),
        )
        source = IncomeSourceFactory(user=test_user, currency='EUR')
        IncomeEntryFactory(
            user=test_user, source=source, currency='EUR',
            amount=Decimal('100'), date=date.today(),
        )

        result = analyze_goal_compliance(
            test_user, date.today() - timedelta(days=1),
            date.today() + timedelta(days=1),
        )

        entry = next(e for e in result if e['goal_id'] == goal.id)
        # 100 EUR * 2 = 200 USD against a 400 target -> 50%, not 25%.
        assert entry['current_progress'] == pytest.approx(50.0)
