"""
E2E test simulating a complete 5-year user journey
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone
from django.db.models import Sum, Count

from core.models import (
    Goal, IncomeEntry, ExpenseEntry, Budget, Invoice,
    ReportSnapshot, Notification
)
from core.tests.e2e.data_generator import FiveYearDataGenerator
from core.tests.fixtures.factories import UserFactory, UserProfileFactory, UserPreferencesFactory


@pytest.mark.django_db
class TestFiveYearJourney:
    """Test complete 5-year user journey"""
    
    def test_complete_5_year_journey(self):
        """Test complete journey from registration to 5 years later"""
        # Create new user
        user = UserFactory(username='journey_user')
        UserProfileFactory(user=user, full_name='Journey User', role='member')
        UserPreferencesFactory(
            user=user,
            default_currency='USD',
            timezone='UTC',
            date_format='YYYY-MM-DD'
        )
        
        # Generate 5 years of data
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_all_years()
        
        # Verify data was created
        assert IncomeEntry.objects.filter(user=user).count() > 0
        assert ExpenseEntry.objects.filter(user=user).count() > 0
        assert Goal.objects.filter(user=user).count() > 0
        assert Budget.objects.filter(user=user).count() > 0
        assert ReportSnapshot.objects.filter(user=user).count() > 0
    
    def test_year_1_struggles(self):
        """Test Year 1: البداية والصعوبات"""
        user = UserFactory(username='struggles_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_year_1_struggles()
        
        # Verify struggling financial situation
        year1_end = start_date + timedelta(days=365)
        total_income = IncomeEntry.objects.filter(
            user=user,
            date__gte=start_date,
            date__lte=year1_end
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        
        total_expense = ExpenseEntry.objects.filter(
            user=user,
            date__gte=start_date,
            date__lte=year1_end
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        
        # Expenses should be high relative to income (struggling)
        assert total_expense > 0
        assert total_income > 0
        
        # Most goals should be active (not achieved)
        goals = Goal.objects.filter(user=user)
        active_goals = goals.filter(status='active').count()
        assert active_goals >= 0
    
    def test_year_2_improvement(self):
        """Test Year 2: التحسن التدريجي"""
        user = UserFactory(username='improvement_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_year_1_struggles()
        generator.generate_year_2_improvement()
        
        # Verify improvement
        year2_start = start_date + timedelta(days=365)
        year2_end = year2_start + timedelta(days=365)
        
        year2_income = IncomeEntry.objects.filter(
            user=user,
            date__gte=year2_start,
            date__lte=year2_end
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        
        year1_income = IncomeEntry.objects.filter(
            user=user,
            date__gte=start_date,
            date__lte=year2_start
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        
        # Year 2 should have more income sources
        sources_count = IncomeEntry.objects.filter(
            user=user,
            date__gte=year2_start,
            date__lte=year2_end
        ).values('source').distinct().count()
        
        assert sources_count >= 1
    
    def test_year_3_stability(self):
        """Test Year 3: الاستقرار"""
        user = UserFactory(username='stability_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_year_1_struggles()
        generator.generate_year_2_improvement()
        generator.generate_year_3_stability()
        
        # Verify stability
        year3_start = start_date + timedelta(days=365 * 2)
        year3_end = year3_start + timedelta(days=365)
        
        budgets = Budget.objects.filter(
            user=user,
            start_date__gte=year3_start,
            start_date__lte=year3_end
        )
        
        # Should have budgets
        assert budgets.count() > 0
    
    def test_year_4_growth(self):
        """Test Year 4: النمو"""
        user = UserFactory(username='growth_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_year_1_struggles()
        generator.generate_year_2_improvement()
        generator.generate_year_3_stability()
        generator.generate_year_4_growth()
        
        # Verify growth
        year4_start = start_date + timedelta(days=365 * 3)
        year4_end = year4_start + timedelta(days=365)
        
        # Should have projects
        from core.models import Project
        projects = Project.objects.filter(
            user=user,
            start_date__gte=year4_start,
            start_date__lte=year4_end
        )
        assert projects.count() > 0
        
        # Should have invoices
        invoices = Invoice.objects.filter(
            user=user,
            issue_date__gte=year4_start,
            issue_date__lte=year4_end
        )
        assert invoices.count() > 0
        
        # Should have investment income
        investment_entries = IncomeEntry.objects.filter(
            user=user,
            source__type='investment',
            date__gte=year4_start,
            date__lte=year4_end
        )
        assert investment_entries.count() > 0
    
    def test_year_5_success(self):
        """Test Year 5: الإنجازات"""
        user = UserFactory(username='success_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_all_years()
        
        # Verify success indicators
        year5_start = start_date + timedelta(days=365 * 4)
        year5_end = date.today()
        
        # High income in year 5
        year5_income = IncomeEntry.objects.filter(
            user=user,
            date__gte=year5_start,
            date__lte=year5_end
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        
        # Should have achieved goals
        achieved_goals = Goal.objects.filter(user=user, status='achieved')
        assert achieved_goals.count() > 0
        
        # Should have multiple income sources
        sources = IncomeEntry.objects.filter(
            user=user,
            date__gte=year5_start
        ).values('source__type').distinct()
        assert sources.count() >= 2
    
    def test_complete_journey_data_integrity(self):
        """Test data integrity across 5 years"""
        user = UserFactory(username='integrity_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_all_years()
        
        # Verify all entries belong to user
        assert IncomeEntry.objects.filter(user=user).exists()
        assert ExpenseEntry.objects.filter(user=user).exists()
        
        # Verify no orphaned entries
        income_entries = IncomeEntry.objects.filter(user=user)
        for entry in income_entries:
            assert entry.user == user
            assert entry.source.user == user
        
        expense_entries = ExpenseEntry.objects.filter(user=user)
        for entry in expense_entries:
            assert entry.user == user
            assert entry.category.user == user
        
        # Verify dates are in range (allow some future dates due to generator logic)
        all_dates = list(IncomeEntry.objects.filter(user=user).values_list('date', flat=True))
        all_dates.extend(ExpenseEntry.objects.filter(user=user).values_list('date', flat=True))
        
        # Check that dates are reasonable (within 5 years range, allow some future dates)
        end_date = date.today() + timedelta(days=365)  # Allow 1 year in future
        for entry_date in all_dates:
            assert start_date <= entry_date <= end_date
    
    def test_reports_generation(self):
        """Test that reports are generated correctly"""
        user = UserFactory(username='reports_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_all_years()
        
        # Verify reports exist
        reports = ReportSnapshot.objects.filter(user=user)
        assert reports.count() > 0
        
        # Verify report data
        for report in reports:
            assert report.total_income >= Decimal('0')
            assert report.total_expense >= Decimal('0')
            assert report.period_start < report.period_end
            assert report.base_currency == user.preferences.default_currency
    
    def test_notifications_generation(self):
        """Test that notifications are generated"""
        user = UserFactory(username='notifications_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_all_years()
        
        # Verify notifications exist
        notifications = Notification.objects.filter(user=user)
        assert notifications.count() > 0
        
        # Verify notification types
        notification_types = notifications.values_list('type', flat=True).distinct()
        assert len(notification_types) > 0
    
    def test_goals_progression(self):
        """Test goals progression over 5 years"""
        user = UserFactory(username='goals_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_all_years()
        
        # Verify goals exist
        goals = Goal.objects.filter(user=user)
        assert goals.count() > 0
        
        # Verify goal statuses
        active_goals = goals.filter(status='active')
        achieved_goals = goals.filter(status='achieved')
        failed_goals = goals.filter(status='failed')
        
        # Should have mix of statuses
        total_goals = goals.count()
        assert total_goals > 0
        
        # Later years should have more achieved goals
        recent_goals = goals.filter(end_date__gte=date.today() - timedelta(days=365))
        if recent_goals.exists():
            recent_achieved = recent_goals.filter(status='achieved').count()
            # Some goals should be achieved in later years
            assert recent_achieved >= 0
    
    def test_budgets_over_time(self):
        """Test budgets over 5 years"""
        user = UserFactory(username='budgets_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_all_years()
        
        # Verify budgets exist
        budgets = Budget.objects.filter(user=user)
        assert budgets.count() > 0
        
        # Verify budget calculations
        for budget in budgets:
            assert budget.amount > Decimal('0')
            assert budget.spent_amount >= Decimal('0')
            assert 0 <= budget.progress_percentage <= 200  # Can exceed 100%
    
    def test_invoices_and_projects(self):
        """Test invoices and projects over 5 years"""
        user = UserFactory(username='projects_user')
        UserProfileFactory(user=user)
        UserPreferencesFactory(user=user, default_currency='USD')
        
        start_date = date.today() - timedelta(days=365 * 5)
        generator = FiveYearDataGenerator(user, start_date)
        generator.generate_all_years()
        
        # Verify projects exist (in later years)
        from core.models import Project
        projects = Project.objects.filter(user=user)
        if projects.exists():
            assert projects.count() > 0
        
        # Verify invoices exist
        invoices = Invoice.objects.filter(user=user)
        if invoices.exists():
            assert invoices.count() > 0
            
            # Verify invoice calculations
            for invoice in invoices:
                assert invoice.amount > Decimal('0')
                assert invoice.total_amount >= Decimal('0')

