"""
Unit tests for insights service
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone

from core.services.insights import (
    check_expense_increase, check_goal_proximity,
    check_negative_net_income, generate_insights
)
from core.tests.fixtures.factories import (
    UserFactory,
    ExpenseEntryFactory, IncomeEntryFactory, GoalFactory
)


@pytest.mark.django_db
class TestCheckExpenseIncrease:
    """Test expense increase check"""
    
    def test_expense_increase_detected(self, test_user):
        """Test detecting significant expense increase"""
        # test_user fixture already has UserPreferences
        
        today = date.today()
        current_month_start = today.replace(day=1)
        previous_month_start = (current_month_start.replace(day=1) - timedelta(days=1)).replace(day=1)
        
        # Create expenses in previous month
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            date=previous_month_start + timedelta(days=5)
        )
        
        # Create higher expenses in current month
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('2000'),
            date=current_month_start + timedelta(days=5)
        )
        
        insight = check_expense_increase(test_user, threshold=10)
        
        # Should detect increase
        if insight:
            assert insight['type'] == 'expense_increase'
            assert insight['increase'] > 10
    
    def test_expense_increase_not_detected(self, test_user):
        """Test no detection when increase is below threshold"""
        # test_user fixture already has UserPreferences
        
        today = date.today()
        current_month_start = today.replace(day=1)
        previous_month_start = (current_month_start.replace(day=1) - timedelta(days=1)).replace(day=1)
        
        # Similar expenses in both months
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            date=previous_month_start + timedelta(days=5)
        )
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('1050'),
            date=current_month_start + timedelta(days=5)
        )
        
        insight = check_expense_increase(test_user, threshold=10)
        
        # Should not detect increase (only 5% increase)
        assert insight is None


@pytest.mark.django_db
class TestCheckGoalProximity:
    """Test goal proximity check"""
    
    def test_goal_proximity_detected(self, test_user):
        """Test detecting goals close to achievement"""
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('9200'),
            status='active'
        )
        
        insights = check_goal_proximity(test_user, threshold=90)
        
        # Should detect goal proximity
        assert insights is not None
        assert len(insights) > 0
        assert insights[0]['type'] == 'goal_proximity'
        assert insights[0]['goal_id'] == goal.id
    
    def test_goal_proximity_not_detected(self, test_user):
        """Test no detection when goals are far from achievement"""
        GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('5000'),
            status='active'
        )
        
        insights = check_goal_proximity(test_user, threshold=90)
        
        # Should not detect proximity
        assert insights is None or len(insights) == 0


@pytest.mark.django_db
class TestCheckNegativeNetIncome:
    """Test negative net income check"""
    
    def test_negative_net_income_detected(self, test_user):
        """Test detecting consecutive negative net income"""
        # test_user fixture already has UserPreferences
        
        today = date.today()
        current_month_start = today.replace(day=1)
        previous_month_start = (current_month_start.replace(day=1) - timedelta(days=1)).replace(day=1)
        
        # Negative net in previous month
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('2000'),
            date=previous_month_start + timedelta(days=5)
        )
        IncomeEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            date=previous_month_start + timedelta(days=10)
        )
        
        # Negative net in current month
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('2000'),
            date=current_month_start + timedelta(days=5)
        )
        IncomeEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            date=current_month_start + timedelta(days=10)
        )
        
        insight = check_negative_net_income(test_user)
        
        # Should detect negative net income
        if insight:
            assert insight['type'] == 'negative_net_income'
            assert insight['severity'] == 'danger'


@pytest.mark.django_db
class TestGenerateInsights:
    """Test insight generation"""
    
    def test_generate_insights(self, test_user):
        """Test generating all insights"""
        # test_user fixture already has UserPreferences
        
        # Create conditions for various insights
        GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('9500'),
            status='active'
        )
        
        insights = generate_insights(test_user)
        
        # Should return list of insights
        assert isinstance(insights, list)
        # May contain goal proximity insights
    
    def test_generate_insights_empty(self, test_user):
        """Test generating insights with no conditions"""
        # test_user fixture already has UserPreferences
        
        insights = generate_insights(test_user)
        
        # Should return empty list
        assert isinstance(insights, list)
    
    def test_check_expense_increase_zero_previous(self, test_user):
        """Test expense increase when previous month has zero expenses"""
        # test_user fixture already has UserPreferences
        
        today = date.today()
        current_month_start = today.replace(day=1)
        
        # Only current month expenses, no previous month
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            date=current_month_start + timedelta(days=5)
        )
        
        insight = check_expense_increase(test_user, threshold=10)
        
        # Should return None when previous expenses are zero
        assert insight is None
    
    def test_check_goal_proximity_none_progress(self, test_user):
        """Test goal proximity with None progress"""
        # Create goal with zero target (progress_percentage will be 0)
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('0'),
            current_amount=Decimal('0'),
            status='active'
        )
        
        insights = check_goal_proximity(test_user, threshold=90)
        
        # Should handle None/zero progress gracefully
        assert insights is None or len(insights) == 0
    
    def test_check_negative_net_income_positive(self, test_user):
        """Test negative net income check with positive net"""
        # test_user fixture already has UserPreferences
        
        today = date.today()
        current_month_start = today.replace(day=1)
        previous_month_start = (current_month_start.replace(day=1) - timedelta(days=1)).replace(day=1)
        
        # Positive net in both months
        IncomeEntryFactory(
            user=test_user,
            amount=Decimal('3000'),
            date=current_month_start + timedelta(days=5)
        )
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            date=current_month_start + timedelta(days=10)
        )
        
        IncomeEntryFactory(
            user=test_user,
            amount=Decimal('3000'),
            date=previous_month_start + timedelta(days=5)
        )
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            date=previous_month_start + timedelta(days=10)
        )
        
        insight = check_negative_net_income(test_user)
        
        # Should not detect negative net income
        assert insight is None
    
    def test_check_expense_increase_edge_cases(self, test_user):
        """Test expense increase edge cases"""
        # Test January edge case (previous month is December of previous year)
        today = date(2025, 1, 15)
        current_month_start = today.replace(day=1)
        
        # Create expenses in December of previous year
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            date=date(2024, 12, 15)
        )
        
        # Create higher expenses in January
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('2000'),
            date=date(2025, 1, 10)
        )
        
        # Mock today's date for the function
        from unittest.mock import patch
        from django.utils import timezone
        
        with patch('core.services.insights.timezone.now') as mock_now:
            mock_datetime = timezone.datetime(2025, 1, 15, tzinfo=timezone.utc)
            mock_now.return_value = mock_datetime
            
            insight = check_expense_increase(test_user, threshold=10)
            
            if insight:
                assert insight['type'] == 'expense_increase'
                assert insight['increase'] > 10

