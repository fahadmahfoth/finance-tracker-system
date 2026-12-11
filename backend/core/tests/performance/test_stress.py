"""
Stress tests for system limits
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta

from core.models import IncomeEntry, ExpenseEntry, Goal
from core.tests.fixtures.factories import (
    UserFactory,
    IncomeEntryFactory, ExpenseEntryFactory, GoalFactory
)


@pytest.mark.django_db
class TestStressLimits:
    """Test system stress limits"""
    
    def test_concurrent_entries(self, test_user):
        """Test creating many entries concurrently"""
        # test_user fixture already has UserPreferences
        
        # Create 5000 entries
        entries = []
        for i in range(5000):
            entry = IncomeEntryFactory(
                user=test_user,
                date=date.today() - timedelta(days=i % 365)
            )
            entries.append(entry)
        
        # Verify all created
        assert IncomeEntry.objects.filter(user=test_user).count() == 5000
    
    def test_large_amounts(self, test_user):
        """Test handling very large amounts"""
        # test_user fixture already has UserPreferences
        source = IncomeEntryFactory(user=test_user).source
        
        # Create entry with very large amount
        large_amount = Decimal('999999999999.99')  # Max for DecimalField
        entry = IncomeEntry.objects.create(
            user=test_user,
            source=source,
            amount=large_amount,
            currency='USD',
            date=date.today()
        )
        
        assert entry.amount == large_amount
    
    def test_many_goals(self, test_user):
        """Test system with many goals"""
        # Create 100 goals
        for i in range(100):
            GoalFactory(
                user=test_user,
                title=f'Goal {i}',
                start_date=date.today() - timedelta(days=180),
                end_date=date.today() + timedelta(days=180)
            )
        
        # Verify all created
        assert Goal.objects.filter(user=test_user).count() == 100
        
        # Test querying all goals
        goals = Goal.objects.filter(user=test_user)
        assert goals.count() == 100
    
    def test_date_range_queries(self, test_user):
        """Test queries over large date ranges"""
        # test_user fixture already has UserPreferences
        
        # Create entries over 5 years
        start_date = date.today() - timedelta(days=365 * 5)
        for i in range(1825):  # 5 years of days
            entry_date = start_date + timedelta(days=i)
            if i % 7 == 0:  # Weekly entries
                IncomeEntryFactory(user=test_user, date=entry_date)
                ExpenseEntryFactory(user=test_user, date=entry_date)
        
        # Test query over full range
        entries = IncomeEntry.objects.filter(
            user=test_user,
            date__gte=start_date,
            date__lte=date.today()
        )
        
        assert entries.count() > 0

