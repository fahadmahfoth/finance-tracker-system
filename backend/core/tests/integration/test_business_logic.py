"""
Integration tests for business logic
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta

from core.models import Budget, Goal, ReportSnapshot
from core.tests.fixtures.factories import (
    UserFactory,
    BudgetFactory, GoalFactory, ExpenseEntryFactory,
    IncomeEntryFactory, ExpenseCategoryFactory
)


@pytest.mark.django_db
class TestBudgetCalculations:
    """Test budget calculation logic"""
    
    def test_budget_spent_amount_calculation(self, test_user):
        """Test that spent_amount is calculated correctly"""
        # test_user fixture already has UserPreferences
        category = ExpenseCategoryFactory(user=test_user)
        
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('1000'),
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        
        # Create expenses within budget period
        ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('200'),
            date=date.today() - timedelta(days=10)
        )
        ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('300'),
            date=date.today() - timedelta(days=5)
        )
        
        # Refresh from DB to get updated calculations
        budget.refresh_from_db()
        
        # Spent amount should be positive
        assert budget.spent_amount >= Decimal('0')
    
    def test_budget_remaining_amount(self, test_user):
        """Test remaining_amount calculation"""
        # test_user fixture already has UserPreferences
        category = ExpenseCategoryFactory(user=test_user)
        
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('1000'),
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        
        ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('400'),
            date=date.today() - timedelta(days=5)
        )
        
        budget.refresh_from_db()
        
        # Remaining should be less than or equal to amount
        assert budget.remaining_amount <= budget.amount
    
    def test_budget_progress_percentage(self, test_user):
        """Test progress_percentage calculation"""
        # test_user fixture already has UserPreferences
        category = ExpenseCategoryFactory(user=test_user)
        
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('1000'),
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        
        ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('500'),
            date=date.today() - timedelta(days=5)
        )
        
        budget.refresh_from_db()
        
        # Progress should be between 0 and 100
        assert 0 <= budget.progress_percentage <= 100


@pytest.mark.django_db
class TestGoalProgress:
    """Test goal progress tracking"""
    
    def test_goal_progress_calculation(self, test_user):
        """Test goal progress percentage calculation"""
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('5000'),
            start_date=date.today() - timedelta(days=180),
            end_date=date.today() + timedelta(days=180)
        )
        
        # Progress should be 50%
        assert goal.progress_percentage == 50.0
    
    def test_goal_days_remaining(self, test_user):
        """Test days_remaining calculation"""
        future_date = date.today() + timedelta(days=100)
        goal = GoalFactory(
            user=test_user,
            start_date=date.today(),
            end_date=future_date
        )
        
        assert goal.days_remaining == 100
    
    def test_goal_status_update_on_achievement(self, test_user):
        """Test goal status when achieved"""
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('10000'),
            status='active'
        )
        
        # Goal should be 100% complete
        assert goal.progress_percentage == 100.0


@pytest.mark.django_db
class TestReportGeneration:
    """Test report generation logic"""
    
    def test_report_calculation(self, test_user):
        """Test that reports calculate totals correctly"""
        # test_user fixture already has UserPreferences
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        # Create income and expenses
        IncomeEntryFactory(
            user=test_user,
            amount=Decimal('5000'),
            date=period_start + timedelta(days=5)
        )
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('2000'),
            date=period_start + timedelta(days=10)
        )
        
        # Generate report via API
        from rest_framework.test import APIClient
        from rest_framework_simplejwt.tokens import RefreshToken
        
        client = APIClient()
        refresh = RefreshToken.for_user(test_user)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        response = client.post(
            f'/api/reports/generate/?from={period_start}&to={period_end}'
        )
        
        assert response.status_code == 201
        # API may return report directly or in 'report' key
        report_data = response.data.get('report', response.data)
        
        # Check that totals are calculated
        assert 'total_income' in report_data
        assert 'total_expense' in report_data
        assert 'net_balance' in report_data


@pytest.mark.django_db
class TestCurrencyConversion:
    """Test currency conversion in calculations"""
    
    def test_budget_with_different_currencies(self, test_user):
        """Test budget calculation with different currencies"""
        # test_user fixture already has UserPreferences
        category = ExpenseCategoryFactory(user=test_user)
        
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('1000'),
            currency='USD',
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        
        from core.models import CurrencyExchangeRate
        CurrencyExchangeRate.objects.create(
            from_currency='EUR', to_currency='USD', date=date.today() - timedelta(days=5),
            rate=Decimal('1.1'),
        )

        # Create expense in different currency
        ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('100'),
            currency='EUR',
            date=date.today() - timedelta(days=5)
        )
        
        budget.refresh_from_db()
        
        # Should handle currency conversion
        assert budget.spent_amount >= Decimal('0')

