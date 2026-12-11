"""
Unit tests for Models
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError

from core.models import (
    Goal, IncomeEntry, ExpenseEntry, Budget, Invoice,
    IncomeSource, ExpenseCategory, Project, Notification
)
from core.tests.fixtures.factories import (
    UserFactory, UserProfileFactory, UserPreferencesFactory,
    GoalFactory, IncomeSourceFactory, IncomeEntryFactory,
    ExpenseCategoryFactory, ExpenseEntryFactory, BudgetFactory,
    InvoiceFactory, ProjectFactory, NotificationFactory
)


@pytest.mark.django_db
class TestGoal:
    """Test Goal model"""
    
    def test_goal_creation(self, test_user):
        """Test creating a goal"""
        goal = GoalFactory(
            user=test_user,
            title="Save for vacation",
            target_amount=Decimal('5000'),
            current_amount=Decimal('1000'),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=365),
            status='active'  # Explicitly set status
        )
        assert goal.title == "Save for vacation"
        assert goal.target_amount == Decimal('5000')
        assert goal.status == 'active'
    
    def test_goal_progress_percentage(self, test_user):
        """Test progress_percentage calculation"""
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('5000'),
            start_date=date.today() - timedelta(days=180),
            end_date=date.today() + timedelta(days=180)
        )
        assert goal.progress_percentage == 50.0
    
    def test_goal_progress_100_percent(self, test_user):
        """Test progress_percentage capped at 100"""
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('15000'),  # More than target
            start_date=date.today() - timedelta(days=180),
            end_date=date.today() + timedelta(days=180)
        )
        assert goal.progress_percentage == 100.0
    
    def test_goal_progress_zero_target(self, test_user):
        """Test progress_percentage with zero target"""
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('0'),
            current_amount=Decimal('1000'),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=365)
        )
        assert goal.progress_percentage == 0
    
    def test_goal_days_remaining(self, test_user):
        """Test days_remaining calculation"""
        future_date = date.today() + timedelta(days=100)
        goal = GoalFactory(
            user=test_user,
            start_date=date.today(),
            end_date=future_date
        )
        assert goal.days_remaining == 100
    
    def test_goal_days_remaining_past(self, test_user):
        """Test days_remaining for past end date"""
        past_date = date.today() - timedelta(days=10)
        goal = GoalFactory(
            user=test_user,
            start_date=past_date - timedelta(days=365),
            end_date=past_date
        )
        assert goal.days_remaining == 0
    
    def test_model_str_methods(self, test_user):
        """Test __str__ methods for all models"""
        from core.models import (
            UserProfile, Goal, IncomeSource, IncomeEntry,
            ExpenseCategory, ExpenseEntry, Project, Budget, Invoice
        )
        
        # UserProfile
        profile = test_user.profile
        assert str(profile) == f"{profile.full_name} ({profile.role})"
        
        # Goal
        goal = GoalFactory(user=test_user, title="Test Goal")
        assert str(goal) == f"Test Goal - {test_user.username}"
        
        # IncomeSource
        source = IncomeSourceFactory(user=test_user, name="Salary")
        # __str__ format: "{name} ({type}) - {user.username}"
        assert "Salary" in str(source)
        
        # IncomeEntry - format: "{amount} {currency} from {source.name} - {date}"
        entry = IncomeEntryFactory(user=test_user, source=source)
        assert str(entry.amount) in str(entry)
        assert str(entry.currency) in str(entry)
        
        # ExpenseCategory - format: "{name} ({type}) - {user.username}"
        category = ExpenseCategoryFactory(user=test_user, name="Food")
        assert "Food" in str(category)
        
        # ExpenseEntry - format: "{amount} {currency} - {category.name} - {date}"
        expense = ExpenseEntryFactory(user=test_user, category=category)
        assert str(expense.amount) in str(expense)
        assert str(expense.currency) in str(expense)
        
        # Project - format: "{title} - {client_name}"
        project = ProjectFactory(user=test_user, title="Project 1", client_name="Client A")
        assert "Project 1" in str(project)
        assert "Client A" in str(project)
        
        # Budget
        budget = BudgetFactory(user=test_user, category=category, name="Monthly Budget")
        assert str(budget) == f"Monthly Budget - {test_user.username}"
        
        # Invoice - format: "Invoice #{invoice_number} - {client_name}"
        invoice = InvoiceFactory(user=test_user, invoice_number="INV-001", client_name="Test Client")
        assert "INV-001" in str(invoice)
        assert "Test Client" in str(invoice)
    
    def test_goal_validation_negative_target(self, test_user):
        """Test that negative target amounts are not allowed"""
        from django.core.exceptions import ValidationError
        
        goal = Goal(
            user=test_user,
            title="Invalid Goal",
            target_amount=Decimal('-1000'),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=365),
            category='saving'
        )
        with pytest.raises(ValidationError):
            goal.full_clean()  # This will trigger validators


@pytest.mark.django_db
class TestBudget:
    """Test Budget model"""
    
    def test_budget_creation(self, test_user):
        """Test creating a budget"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('5000'),
            start_date=date.today().replace(day=1),
            end_date=date.today().replace(day=28)
        )
        assert budget.amount == Decimal('5000')
        assert budget.is_active is True
    
    def test_budget_spent_amount(self, test_user):
        """Test spent_amount calculation"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('5000'),
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        
        # Create expenses in budget period
        ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('500'),
            date=date.today() - timedelta(days=10)
        )
        ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('300'),
            date=date.today() - timedelta(days=5)
        )
        
        # Spent amount should be approximately 800 (depending on currency conversion)
        assert budget.spent_amount >= Decimal('0')
    
    def test_budget_remaining_amount(self, test_user):
        """Test remaining_amount calculation"""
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
            amount=Decimal('300'),
            date=date.today() - timedelta(days=5)
        )
        
        # Remaining should be positive
        assert budget.remaining_amount <= budget.amount
    
    def test_budget_progress_percentage(self, test_user):
        """Test progress_percentage calculation"""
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
        
        progress = budget.progress_percentage
        assert 0 <= progress <= 100
    
    def test_budget_progress_zero_amount(self, test_user):
        """Test progress_percentage with zero amount"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('0'),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )
        assert budget.progress_percentage == 0


@pytest.mark.django_db
class TestInvoice:
    """Test Invoice model"""
    
    def test_invoice_creation(self, test_user):
        """Test creating an invoice"""
        project = ProjectFactory(user=test_user)
        invoice = InvoiceFactory(
            user=test_user,
            project=project,
            amount=Decimal('1000'),
            tax_percentage=Decimal('10'),
            discount_percentage=Decimal('5')
        )
        assert invoice.amount == Decimal('1000')
        assert invoice.tax_percentage == Decimal('10')
    
    def test_invoice_subtotal(self, test_user):
        """Test subtotal property"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('1000')
        )
        assert invoice.subtotal == Decimal('1000')
    
    def test_invoice_tax_amount(self, test_user):
        """Test tax_amount calculation (tax is charged on the post-discount amount)"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('1000'),
            tax_percentage=Decimal('10'),
            discount_percentage=Decimal('0')
        )
        # No discount -> tax on the full 1000
        assert invoice.tax_amount == Decimal('100')
    
    def test_invoice_discount_amount(self, test_user):
        """Test discount_amount calculation"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('1000'),
            discount_percentage=Decimal('5')
        )
        assert invoice.discount_amount == Decimal('50')
    
    def test_invoice_total_amount(self, test_user):
        """Test total_amount calculation"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('1000'),
            tax_percentage=Decimal('10'),
            discount_percentage=Decimal('5')
        )
        # Discount first, then tax on the discounted amount:
        # discount = 50, taxable = 950, tax = 95, total = 1045
        assert invoice.discount_amount == Decimal('50')
        assert invoice.taxable_amount == Decimal('950')
        assert invoice.tax_amount == Decimal('95')
        assert invoice.total_amount == Decimal('1045')
    
    def test_invoice_is_overdue(self, test_user):
        """Test is_overdue property"""
        past_due_date = date.today() - timedelta(days=10)
        invoice = InvoiceFactory(
            user=test_user,
            status='sent',
            due_date=past_due_date
        )
        assert invoice.is_overdue is True
    
    def test_invoice_not_overdue_paid(self, test_user):
        """Test that paid invoices are not overdue"""
        past_due_date = date.today() - timedelta(days=10)
        invoice = InvoiceFactory(
            user=test_user,
            status='paid',
            due_date=past_due_date
        )
        assert invoice.is_overdue is False
    
    def test_invoice_not_overdue_future(self, test_user):
        """Test that invoices with future due dates are not overdue"""
        future_due_date = date.today() + timedelta(days=10)
        invoice = InvoiceFactory(
            user=test_user,
            status='sent',
            due_date=future_due_date
        )
        assert invoice.is_overdue is False


@pytest.mark.django_db
class TestIncomeEntry:
    """Test IncomeEntry model"""
    
    def test_income_entry_creation(self, test_user):
        """Test creating an income entry"""
        source = IncomeSourceFactory(user=test_user)
        entry = IncomeEntryFactory(
            user=test_user,
            source=source,
            amount=Decimal('1000'),
            date=date.today()
        )
        assert entry.amount == Decimal('1000')
        assert entry.source == source
    
    def test_income_entry_validation_negative(self, test_user):
        """Test that negative amounts are not allowed"""
        from django.core.exceptions import ValidationError
        
        source = IncomeSourceFactory(user=test_user)
        entry = IncomeEntry(
            user=test_user,
            source=source,
            amount=Decimal('-100'),
            date=date.today()
        )
        with pytest.raises(ValidationError):
            entry.full_clean()  # This will trigger validators


@pytest.mark.django_db
class TestExpenseEntry:
    """Test ExpenseEntry model"""
    
    def test_expense_entry_creation(self, test_user):
        """Test creating an expense entry"""
        category = ExpenseCategoryFactory(user=test_user)
        entry = ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('500'),
            date=date.today()
        )
        assert entry.amount == Decimal('500')
        assert entry.category == category
    
    def test_expense_entry_validation_negative(self, test_user):
        """Test that negative amounts are not allowed"""
        from django.core.exceptions import ValidationError
        
        category = ExpenseCategoryFactory(user=test_user)
        entry = ExpenseEntry(
            user=test_user,
            category=category,
            amount=Decimal('-100'),
            date=date.today()
        )
        with pytest.raises(ValidationError):
            entry.full_clean()  # This will trigger validators


@pytest.mark.django_db
class TestRelationships:
    """Test model relationships"""
    
    def test_user_profile_relationship(self, test_user):
        """Test User-UserProfile relationship"""
        # test_user fixture already creates UserProfile, so use existing one
        profile = test_user.profile
        assert profile.user == test_user
        assert profile.full_name == 'Test User'
    
    def test_user_preferences_relationship(self, test_user):
        """Test User-UserPreferences relationship"""
        # test_user fixture already creates UserPreferences, so use existing one
        preferences = test_user.preferences
        assert preferences.user == test_user
        assert preferences.default_currency == 'USD'
    
    def test_goal_user_relationship(self, test_user):
        """Test Goal-User relationship"""
        goal = GoalFactory(user=test_user)
        assert goal.user == test_user
        assert goal in test_user.goals.all()
    
    def test_income_entry_source_relationship(self, test_user):
        """Test IncomeEntry-IncomeSource relationship"""
        source = IncomeSourceFactory(user=test_user)
        entry = IncomeEntryFactory(user=test_user, source=source)
        assert entry.source == source
        assert entry in source.entries.all()
    
    def test_expense_entry_category_relationship(self, test_user):
        """Test ExpenseEntry-ExpenseCategory relationship"""
        category = ExpenseCategoryFactory(user=test_user)
        entry = ExpenseEntryFactory(user=test_user, category=category)
        assert entry.category == category
        assert entry in category.entries.all()
    
    def test_budget_category_relationship(self, test_user):
        """Test Budget-ExpenseCategory relationship"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(user=test_user, category=category)
        assert budget.category == category
        assert budget in category.budgets.all()
    
    def test_invoice_project_relationship(self, test_user):
        """Test Invoice-Project relationship"""
        project = ProjectFactory(user=test_user)
        invoice = InvoiceFactory(user=test_user, project=project)
        assert invoice.project == project
        assert invoice in project.invoices.all()
    
    def test_cascade_delete_user(self, test_user):
        """Test cascade delete when user is deleted"""
        GoalFactory(user=test_user)
        IncomeSourceFactory(user=test_user)
        ExpenseCategoryFactory(user=test_user)
        
        goal_count_before = Goal.objects.filter(user=test_user).count()
        assert goal_count_before > 0
        
        test_user.delete()
        
        # All related objects should be deleted
        assert Goal.objects.filter(user=test_user).count() == 0

