"""
Load tests for performance
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
import time

from core.models import IncomeEntry, ExpenseEntry, Goal, Budget
from core.tests.fixtures.factories import (
    UserFactory,
    IncomeEntryFactory, ExpenseEntryFactory,
    GoalFactory, BudgetFactory
)


@pytest.mark.django_db
class TestLoadPerformance:
    """Test system performance under load"""
    
    def test_large_dataset_queries(self, test_user):
        """Test query performance with large dataset"""
        # test_user fixture already has UserPreferences
        
        # Create large dataset (1000 entries)
        start_time = time.time()
        
        for i in range(1000):
            IncomeEntryFactory(
                user=test_user,
                date=date.today() - timedelta(days=i % 365)
            )
            ExpenseEntryFactory(
                user=test_user,
                date=date.today() - timedelta(days=i % 365)
            )
        
        creation_time = time.time() - start_time
        
        # Test query performance
        query_start = time.time()
        entries = IncomeEntry.objects.filter(user=test_user)
        query_time = time.time() - query_start
        
        # Should complete in reasonable time
        assert query_time < 1.0  # Less than 1 second
        assert entries.count() == 1000
    
    def test_budget_calculation_performance(self, test_user):
        """Test budget calculation with many expenses"""
        # test_user fixture already has UserPreferences
        category = ExpenseEntryFactory(user=test_user).category
        
        budget = BudgetFactory(
            user=test_user,
            category=category,
            start_date=date.today() - timedelta(days=365),
            end_date=date.today()
        )
        
        # Create many expenses
        for i in range(500):
            ExpenseEntryFactory(
                user=test_user,
                category=category,
                date=date.today() - timedelta(days=i % 365)
            )
        
        # Test calculation performance
        start_time = time.time()
        spent = budget.spent_amount
        calc_time = time.time() - start_time
        
        # Should calculate in reasonable time
        assert calc_time < 2.0  # Less than 2 seconds
        assert spent >= Decimal('0')
    
    def test_analytics_performance(self, test_user):
        """Test analytics calculation performance"""
        # test_user fixture already has UserPreferences
        
        # Create dataset
        for i in range(500):
            IncomeEntryFactory(
                user=test_user,
                date=date.today() - timedelta(days=i % 365)
            )
            ExpenseEntryFactory(
                user=test_user,
                date=date.today() - timedelta(days=i % 365)
            )
        
        # Test analytics endpoint performance
        from rest_framework.test import APIClient
        from rest_framework_simplejwt.tokens import RefreshToken
        
        client = APIClient()
        refresh = RefreshToken.for_user(test_user)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        start_time = time.time()
        response = client.get('/api/analytics/summary/')
        response_time = time.time() - start_time
        
        assert response.status_code == 200
        assert response_time < 3.0  # Less than 3 seconds
    
    def test_pagination_performance(self, test_user):
        """Test pagination with large dataset"""
        # test_user fixture already has UserPreferences
        
        # Create large dataset
        for i in range(2000):
            IncomeEntryFactory(user=test_user)
        
        # Test paginated query
        from rest_framework.test import APIClient
        from rest_framework_simplejwt.tokens import RefreshToken
        
        client = APIClient()
        refresh = RefreshToken.for_user(test_user)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        start_time = time.time()
        response = client.get('/api/income/entries/?page=1')
        response_time = time.time() - start_time
        
        assert response.status_code == 200
        assert response_time < 1.0
        assert 'results' in response.data
        assert len(response.data['results']) <= 20  # Page size

