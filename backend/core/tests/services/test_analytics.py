"""
Unit tests for analytics service
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone

from core.services.analytics import (
    calculate_saving_rate, calculate_net_income,
    calculate_average_expense, calculate_cashflow_trend,
    compare_periods, analyze_goal_compliance
)
from core.tests.fixtures.factories import (
    UserFactory,
    IncomeEntryFactory, ExpenseEntryFactory, GoalFactory
)


@pytest.mark.django_db
class TestCalculateSavingRate:
    """Test saving rate calculation"""
    
    def test_saving_rate_positive(self, test_user):
        """Test saving rate with positive net income"""
        # test_user fixture already has UserPreferences
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        # Create income entries
        source = IncomeEntryFactory(user=test_user, amount=Decimal('5000'), date=period_start + timedelta(days=5))
        
        # Create expense entries
        category = ExpenseEntryFactory(user=test_user, amount=Decimal('2000'), date=period_start + timedelta(days=10))
        
        saving_rate = calculate_saving_rate(test_user, period_start, period_end)
        
        # Saving rate should be positive (income > expenses)
        assert saving_rate > 0
    
    def test_saving_rate_negative(self, test_user):
        """Test saving rate with negative net income"""
        # test_user fixture already has UserPreferences
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        # Create expense entries (more than income)
        ExpenseEntryFactory(user=test_user, amount=Decimal('5000'), date=period_start + timedelta(days=5))
        IncomeEntryFactory(user=test_user, amount=Decimal('2000'), date=period_start + timedelta(days=10))
        
        saving_rate = calculate_saving_rate(test_user, period_start, period_end)
        
        # Saving rate should be negative (expenses > income)
        assert saving_rate < 0
    
    def test_saving_rate_zero_income(self, test_user):
        """Test saving rate with zero income"""
        # test_user fixture already has UserPreferences
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        # Only expenses, no income
        ExpenseEntryFactory(user=test_user, amount=Decimal('1000'), date=period_start + timedelta(days=5))
        
        saving_rate = calculate_saving_rate(test_user, period_start, period_end)
        
        # Should return 0 when income is 0
        assert saving_rate == 0


@pytest.mark.django_db
class TestCalculateNetIncome:
    """Test net income calculation"""
    
    def test_net_income_positive(self, test_user):
        """Test net income with positive result"""
        # test_user fixture already has UserPreferences
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        IncomeEntryFactory(user=test_user, amount=Decimal('5000'), date=period_start + timedelta(days=5))
        ExpenseEntryFactory(user=test_user, amount=Decimal('2000'), date=period_start + timedelta(days=10))
        
        net_income = calculate_net_income(test_user, period_start, period_end)
        
        # Net income should be positive
        assert net_income > 0
    
    def test_net_income_negative(self, test_user):
        """Test net income with negative result"""
        # test_user fixture already has UserPreferences
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        IncomeEntryFactory(user=test_user, amount=Decimal('1000'), date=period_start + timedelta(days=5))
        ExpenseEntryFactory(user=test_user, amount=Decimal('3000'), date=period_start + timedelta(days=10))
        
        net_income = calculate_net_income(test_user, period_start, period_end)
        
        # Net income should be negative
        assert net_income < 0


@pytest.mark.django_db
class TestCalculateAverageExpense:
    """Test average expense calculation"""
    
    def test_average_expense_calculation(self, test_user):
        """Test average daily expense"""
        # test_user fixture already has UserPreferences
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        # Create multiple expense entries
        ExpenseEntryFactory(user=test_user, amount=Decimal('100'), date=period_start + timedelta(days=5))
        ExpenseEntryFactory(user=test_user, amount=Decimal('200'), date=period_start + timedelta(days=10))
        ExpenseEntryFactory(user=test_user, amount=Decimal('300'), date=period_start + timedelta(days=15))
        
        avg_expense = calculate_average_expense(test_user, period_start, period_end)
        
        # Average should be positive
        assert avg_expense >= 0
    
    def test_average_expense_zero_days(self, test_user):
        """Test average expense with zero days"""
        # test_user fixture already has UserPreferences
        
        period_start = date.today()
        period_end = date.today()
        
        avg_expense = calculate_average_expense(test_user, period_start, period_end)
        
        # Should handle zero days gracefully
        assert avg_expense >= 0


@pytest.mark.django_db
class TestCalculateCashflowTrend:
    """Test cashflow trend calculation"""
    
    def test_cashflow_trend(self, test_user):
        """Test cashflow trend generation"""
        # test_user fixture already has UserPreferences
        
        period_start = date.today() - timedelta(days=7)
        period_end = date.today()
        
        # Create entries throughout the period
        IncomeEntryFactory(user=test_user, amount=Decimal('500'), date=period_start + timedelta(days=1))
        ExpenseEntryFactory(user=test_user, amount=Decimal('200'), date=period_start + timedelta(days=3))
        
        trend = calculate_cashflow_trend(test_user, period_start, period_end)
        
        # Should return list of daily data
        assert isinstance(trend, list)
        assert len(trend) > 0
        
        # Each entry should have date and net
        for entry in trend:
            assert 'date' in entry
            assert 'net' in entry


@pytest.mark.django_db
class TestComparePeriods:
    """Test period comparison"""
    
    def test_compare_periods(self, test_user):
        """Test comparing two periods"""
        # test_user fixture already has UserPreferences
        
        period1_start = date.today() - timedelta(days=60)
        period1_end = date.today() - timedelta(days=31)
        period2_start = date.today() - timedelta(days=30)
        period2_end = date.today()
        
        # Create entries in both periods
        IncomeEntryFactory(user=test_user, amount=Decimal('2000'), date=period1_start + timedelta(days=5))
        IncomeEntryFactory(user=test_user, amount=Decimal('3000'), date=period2_start + timedelta(days=5))
        
        comparison = compare_periods(
            test_user,
            period2_start, period2_end,  # current period
            period1_start, period1_end   # previous period
        )
        
        # Should return comparison data (structure may vary)
        assert isinstance(comparison, dict)
        # Check for common keys that might exist
        assert 'current' in comparison or 'period1' in comparison or 'previous' in comparison
    
    def test_analyze_goal_compliance(self, test_user):
        """Test goal compliance analysis"""
        from core.services.analytics import analyze_goal_compliance
        from datetime import date, timedelta
        
        # Create goals with different categories
        saving_goal = GoalFactory(
            user=test_user,
            category='saving',
            target_amount=Decimal('10000'),
            current_amount=Decimal('5000'),
            status='active'
        )
        
        income_goal = GoalFactory(
            user=test_user,
            category='income',
            target_amount=Decimal('50000'),
            current_amount=Decimal('25000'),
            status='active'
        )
        
        expense_goal = GoalFactory(
            user=test_user,
            category='expense_reduction',
            target_amount=Decimal('20000'),
            current_amount=Decimal('15000'),
            status='active'
        )
        
        # Create some income and expense entries
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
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
        
        compliance = analyze_goal_compliance(test_user, period_start, period_end)
        
        # Should return compliance data for all active goals
        assert isinstance(compliance, list)
        assert len(compliance) >= 3
        
        # Check that each goal has compliance data
        goal_ids = [item['goal_id'] for item in compliance]
        assert saving_goal.id in goal_ids
        assert income_goal.id in goal_ids
        assert expense_goal.id in goal_ids
        
        # Check compliance structure
        for item in compliance:
            assert 'goal_id' in item
            assert 'title' in item
            assert 'category' in item
            assert 'current_progress' in item
            assert 'expected_progress' in item
            assert 'compliance' in item
    
    def test_compare_periods_with_zero_previous(self, test_user):
        """Test comparing periods when previous period has zero values"""
        from datetime import date, timedelta
        
        period1_start = date.today() - timedelta(days=60)
        period1_end = date.today() - timedelta(days=31)
        period2_start = date.today() - timedelta(days=30)
        period2_end = date.today()
        
        # Only create entries in current period
        IncomeEntryFactory(user=test_user, amount=Decimal('3000'), date=period2_start + timedelta(days=5))
        
        comparison = compare_periods(
            test_user,
            period2_start, period2_end,  # current period
            period1_start, period1_end   # previous period
        )
        
        # Should handle zero previous values gracefully
        assert isinstance(comparison, dict)
        assert 'current' in comparison
        assert 'previous' in comparison
    
    def test_calculate_average_expense_with_empty_period(self, test_user):
        """Test average expense calculation with empty period"""
        from datetime import date, timedelta
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        # No expense entries
        avg_expense = calculate_average_expense(test_user, period_start, period_end)
        
        # Should return 0 for empty period
        assert avg_expense == 0.0
    
    def test_calculate_cashflow_trend_with_empty_period(self, test_user):
        """Test cashflow trend with empty period"""
        from datetime import date, timedelta
        
        period_start = date.today() - timedelta(days=7)
        period_end = date.today()
        
        # No entries
        trend = calculate_cashflow_trend(test_user, period_start, period_end)
        
        # Should return list of daily data (even if zeros)
        assert isinstance(trend, list)
        assert len(trend) > 0

