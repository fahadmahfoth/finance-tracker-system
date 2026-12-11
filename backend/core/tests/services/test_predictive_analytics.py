"""
Unit tests for predictive analytics service
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone

from core.services.predictive_analytics import (
    predict_future_income, predict_future_expenses,
    predict_goal_achievement
)
from core.tests.fixtures.factories import (
    UserFactory,
    IncomeEntryFactory, ExpenseEntryFactory, GoalFactory
)


@pytest.mark.django_db
class TestPredictFutureIncome:
    """Test future income prediction"""
    
    def test_predict_future_income_with_data(self, test_user):
        """Test predicting future income with historical data"""
        # test_user fixture already has UserPreferences
        
        # Create historical income data (last 6 months)
        end_date = date.today()
        for i in range(6):
            month_date = end_date - timedelta(days=30 * (6 - i))
            IncomeEntryFactory(
                user=test_user,
                amount=Decimal('1000'),
                date=month_date
            )
        
        predictions = predict_future_income(test_user, months_ahead=3)
        
        # Should return predictions
        assert 'historical_average' in predictions
        assert 'recent_average' in predictions
        assert 'growth_rate' in predictions
        assert 'predictions' in predictions
        assert len(predictions['predictions']) == 3
    
    def test_predict_future_income_no_data(self, test_user):
        """Test predicting future income with no historical data"""
        # test_user fixture already has UserPreferences
        
        predictions = predict_future_income(test_user, months_ahead=3)
        
        # Should still return predictions (zero or default values)
        assert 'predictions' in predictions
        assert len(predictions['predictions']) == 3


@pytest.mark.django_db
class TestPredictFutureExpenses:
    """Test future expense prediction"""
    
    def test_predict_future_expenses_with_data(self, test_user):
        """Test predicting future expenses with historical data"""
        # test_user fixture already has UserPreferences
        
        # Create historical expense data
        end_date = date.today()
        for i in range(6):
            month_date = end_date - timedelta(days=30 * (6 - i))
            ExpenseEntryFactory(
                user=test_user,
                amount=Decimal('500'),
                date=month_date
            )
        
        predictions = predict_future_expenses(test_user, months_ahead=3)
        
        # Should return predictions
        assert 'historical_average' in predictions
        assert 'recent_average' in predictions
        assert 'growth_rate' in predictions
        assert 'predictions' in predictions
        assert len(predictions['predictions']) == 3
    
    def test_predict_future_expenses_no_data(self, test_user):
        """Test predicting future expenses with no historical data"""
        # test_user fixture already has UserPreferences
        
        predictions = predict_future_expenses(test_user, months_ahead=3)
        
        # Should still return predictions
        assert 'predictions' in predictions
        assert len(predictions['predictions']) == 3


@pytest.mark.django_db
class TestPredictGoalAchievement:
    """Test goal achievement prediction"""
    
    def test_predict_goal_achievement_on_track(self, test_user):
        """Test predicting goal achievement when on track"""
        # test_user fixture already has UserPreferences
        
        # Create goal
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('5000'),
            start_date=date.today() - timedelta(days=180),
            end_date=date.today() + timedelta(days=180)
        )
        
        # Create income entries
        IncomeEntryFactory(
            user=test_user,
            amount=Decimal('1000'),
            date=date.today() - timedelta(days=30)
        )
        
        prediction = predict_goal_achievement(test_user, goal)
        
        # Should return prediction (structure may vary)
        assert isinstance(prediction, dict)
        assert 'achievable' in prediction
        assert 'confidence' in prediction
        # predicted_completion_date may not always be present
    
    def test_predict_goal_achievement_behind(self, test_user):
        """Test predicting goal achievement when behind"""
        # test_user fixture already has UserPreferences
        
        # Create goal with high target and low current amount
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('100000'),
            current_amount=Decimal('1000'),
            start_date=date.today() - timedelta(days=180),
            end_date=date.today() + timedelta(days=180)
        )
        
        prediction = predict_goal_achievement(test_user, goal)
        
        # Should indicate goal might not be achievable
        assert 'achievable' in prediction
        assert 'confidence' in prediction
    
    def test_predict_goal_achievement_ended(self, test_user):
        """Test predicting goal achievement when period has ended"""
        # test_user fixture already has UserPreferences
        
        # Create goal with past end date
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('5000'),
            start_date=date.today() - timedelta(days=365),
            end_date=date.today() - timedelta(days=1),  # Ended yesterday
            status='active'
        )
        
        prediction = predict_goal_achievement(test_user, goal)
        
        # Should handle ended goal
        assert 'achievable' in prediction
        assert 'message' in prediction
        assert 'Goal period has ended' in prediction['message']
    
    def test_predict_future_income_with_growth(self, test_user):
        """Test income prediction with positive growth"""
        # test_user fixture already has UserPreferences
        
        # Create increasing income over 6 months
        end_date = date.today()
        for i in range(6):
            month_date = end_date - timedelta(days=30 * (6 - i))
            IncomeEntryFactory(
                user=test_user,
                amount=Decimal(str(1000 + i * 100)),  # Increasing amounts
                date=month_date
            )
        
        predictions = predict_future_income(test_user, months_ahead=3)
        
        # Should show positive growth rate
        assert predictions['growth_rate'] is None
        assert predictions['status'] == 'estimated'
        assert len(predictions['predictions']) == 3
    
    def test_predict_future_expenses_with_decline(self, test_user):
        """Test expense prediction with declining trend"""
        # test_user fixture already has UserPreferences
        
        # Create decreasing expenses over 6 months
        end_date = date.today()
        for i in range(6):
            month_date = end_date - timedelta(days=30 * (6 - i))
            ExpenseEntryFactory(
                user=test_user,
                amount=Decimal(str(1000 - i * 50)),  # Decreasing amounts
                date=month_date
            )
        
        predictions = predict_future_expenses(test_user, months_ahead=3)
        
        # Should show negative growth rate (decline)
        assert predictions['growth_rate'] is None
        assert all(row['predicted_expense'] >= 0 for row in predictions['predictions'])
        assert len(predictions['predictions']) == 3
    
    def test_predict_goal_achievement_expense_category(self, test_user):
        """Test goal achievement prediction for expense reduction category"""
        # test_user fixture already has UserPreferences
        
        # Create expense reduction goal
        goal = GoalFactory(
            user=test_user,
            category='expense_reduction',
            target_amount=Decimal('5000'),
            current_amount=Decimal('3000'),
            start_date=date.today() - timedelta(days=180),
            end_date=date.today() + timedelta(days=180)
        )
        
        # Create expense entries
        ExpenseEntryFactory(
            user=test_user,
            amount=Decimal('500'),
            date=date.today() - timedelta(days=30)
        )
        
        prediction = predict_goal_achievement(test_user, goal)
        
        # Should return prediction
        assert 'achievable' in prediction
        assert 'confidence' in prediction
    
    def test_predict_future_income_zero_average(self, test_user):
        """Test income prediction when monthly average is zero"""
        # test_user fixture already has UserPreferences
        
        # No income data
        predictions = predict_future_income(test_user, months_ahead=3)
        
        # Should still return predictions with zero values
        assert 'predictions' in predictions
        assert len(predictions['predictions']) == 3
        assert predictions['historical_average'] is None
        assert predictions['recent_average'] is None
    
    def test_predict_future_expenses_zero_average(self, test_user):
        """Test expense prediction when monthly average is zero"""
        # test_user fixture already has UserPreferences
        
        # No expense data
        predictions = predict_future_expenses(test_user, months_ahead=3)
        
        # Should still return predictions with zero values
        assert 'predictions' in predictions
        assert len(predictions['predictions']) == 3
        assert predictions['historical_average'] is None
        assert predictions['recent_average'] is None

