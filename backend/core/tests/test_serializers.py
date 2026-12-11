"""
Unit tests for Serializers
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta
from rest_framework.exceptions import ValidationError

from core.serializers import (
    GoalSerializer, IncomeSourceSerializer, IncomeEntrySerializer,
    ExpenseCategorySerializer, ExpenseEntrySerializer, BudgetSerializer,
    InvoiceSerializer, ProjectSerializer, NotificationSerializer,
    UserSerializer, UserProfileSerializer, ReportSnapshotSerializer,
    UserPreferencesSerializer, CurrencyExchangeRateSerializer
)
from core.tests.fixtures.factories import (
    UserFactory, GoalFactory, IncomeSourceFactory, IncomeEntryFactory,
    ExpenseCategoryFactory, ExpenseEntryFactory, BudgetFactory,
    InvoiceFactory, ProjectFactory, NotificationFactory,
    ReportSnapshotFactory, CurrencyExchangeRateFactory
)


@pytest.mark.django_db
class TestGoalSerializer:
    """Test Goal serializer"""
    
    def test_goal_serialization(self, test_user):
        """Test serializing a goal"""
        goal = GoalFactory(
            user=test_user,
            title="Test Goal",
            target_amount=Decimal('10000'),
            current_amount=Decimal('5000')
        )
        
        serializer = GoalSerializer(goal)
        data = serializer.data
        
        assert data['title'] == "Test Goal"
        assert float(data['target_amount']) == 10000.0
        assert float(data['current_amount']) == 5000.0
        assert 'progress_percentage' in data
        assert 'days_remaining' in data
    
    def test_goal_deserialization(self, test_user):
        """Test deserializing goal data"""
        data = {
            'title': 'New Goal',
            'description': 'Test description',
            'target_amount': Decimal('5000'),
            'current_amount': Decimal('0'),
            'start_date': date.today(),
            'end_date': date.today() + timedelta(days=365),
            'status': 'active',
            'category': 'saving'
        }
        
        serializer = GoalSerializer(data=data, context={'request': None})
        assert serializer.is_valid()
        goal = serializer.save(user=test_user)
        
        assert goal.title == 'New Goal'
        assert goal.target_amount == Decimal('5000')
    
    def test_goal_validation_end_before_start(self, test_user):
        """Test validation when end_date is before start_date"""
        data = {
            'title': 'Invalid Goal',
            'target_amount': Decimal('1000'),
            'current_amount': Decimal('0'),
            'start_date': date.today() + timedelta(days=30),
            'end_date': date.today(),
            'status': 'active',
            'category': 'saving'
        }
        
        serializer = GoalSerializer(data=data)
        assert not serializer.is_valid()
        # Validation error can be in non_field_errors or specific fields
        assert ('end_date' in serializer.errors or 
                'start_date' in serializer.errors or 
                'non_field_errors' in serializer.errors)
    
    def test_goal_validation_negative_target(self, test_user):
        """Test validation with negative target amount"""
        data = {
            'title': 'Invalid Goal',
            'target_amount': Decimal('-1000'),
            'current_amount': Decimal('0'),
            'start_date': date.today(),
            'end_date': date.today() + timedelta(days=365),
            'status': 'active',
            'category': 'saving'
        }
        
        serializer = GoalSerializer(data=data)
        assert not serializer.is_valid()
    
    def test_goal_progress_percentage_none(self, test_user):
        """Test progress_percentage when None"""
        # Create goal with zero target (progress_percentage will be 0)
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('0'),
            current_amount=Decimal('0')
        )
        
        serializer = GoalSerializer(goal)
        data = serializer.data
        
        # Should handle zero target gracefully
        assert 'progress_percentage' in data
        assert data['progress_percentage'] == 0.0
    
    def test_goal_validation_current_exceeds_target(self, test_user):
        """Test validation when current_amount exceeds target_amount"""
        data = {
            'title': 'Invalid Goal',
            'target_amount': Decimal('1000'),
            'current_amount': Decimal('2000'),  # Exceeds target
            'start_date': date.today(),
            'end_date': date.today() + timedelta(days=365),
            'status': 'active',  # Not achieved
            'category': 'saving'
        }
        
        serializer = GoalSerializer(data=data)
        assert not serializer.is_valid()
        assert 'non_field_errors' in serializer.errors or 'current_amount' in serializer.errors
    
    def test_goal_validation_current_exceeds_target_achieved(self, test_user):
        """Test validation when current_amount exceeds target_amount but status is achieved"""
        data = {
            'title': 'Valid Goal',
            'target_amount': Decimal('1000'),
            'current_amount': Decimal('2000'),  # Exceeds target
            'start_date': date.today(),
            'end_date': date.today() + timedelta(days=365),
            'status': 'achieved',  # Achieved status allows exceeding
            'category': 'saving'
        }
        
        serializer = GoalSerializer(data=data)
        assert serializer.is_valid()
    
    def test_goal_progress_percentage_serialization(self, test_user):
        """Test progress_percentage is serialized as float"""
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('7500')
        )
        
        serializer = GoalSerializer(goal)
        data = serializer.data
        
        # progress_percentage should be float
        assert isinstance(data['progress_percentage'], float)
        assert data['progress_percentage'] == 75.0
    
    def test_goal_validation_current_exceeds_target_achieved(self, test_user):
        """Test validation when current exceeds target but status is achieved"""
        data = {
            'title': 'Achieved Goal',
            'target_amount': Decimal('10000'),
            'current_amount': Decimal('12000'),  # Exceeds target
            'start_date': date.today(),
            'end_date': date.today() + timedelta(days=365),
            'status': 'achieved',  # Allowed when achieved
            'category': 'saving'
        }
        
        serializer = GoalSerializer(data=data)
        assert serializer.is_valid()  # Should be valid when status is achieved
    
    def test_goal_progress_percentage_none(self, test_user):
        """Test progress_percentage serialization when None"""
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('0'),  # Will cause progress_percentage to be 0
            current_amount=Decimal('0')
        )
        
        serializer = GoalSerializer(goal)
        data = serializer.data
        
        # Should return 0.0 when target is 0
        assert isinstance(data['progress_percentage'], float)
        assert data['progress_percentage'] == 0.0


@pytest.mark.django_db
class TestIncomeSourceSerializer:
    """Test IncomeSource serializer"""
    
    def test_income_source_serialization(self, test_user):
        """Test serializing an income source"""
        source = IncomeSourceFactory(
            user=test_user,
            name='Salary',
            type='salary',
            currency='USD'
        )
        
        serializer = IncomeSourceSerializer(source)
        data = serializer.data
        
        assert data['name'] == 'Salary'
        assert data['type'] == 'salary'
        assert data['currency'] == 'USD'
    
    def test_income_source_deserialization(self, test_user):
        """Test deserializing income source data"""
        data = {
            'name': 'Freelance Work',
            'type': 'freelance',
            'currency': 'EUR'
        }
        
        serializer = IncomeSourceSerializer(data=data)
        assert serializer.is_valid()
        source = serializer.save(user=test_user)
        
        assert source.name == 'Freelance Work'
        assert source.type == 'freelance'


@pytest.mark.django_db
class TestIncomeEntrySerializer:
    """Test IncomeEntry serializer"""
    
    def test_income_entry_serialization(self, test_user):
        """Test serializing an income entry"""
        source = IncomeSourceFactory(user=test_user)
        entry = IncomeEntryFactory(
            user=test_user,
            source=source,
            amount=Decimal('1000'),
            date=date.today()
        )
        
        serializer = IncomeEntrySerializer(entry)
        data = serializer.data
        
        assert float(data['amount']) == 1000.0
        assert data['source'] == source.id
        assert 'source_name' in data
    
    def test_income_entry_deserialization(self, test_user):
        """Test deserializing income entry data"""
        source = IncomeSourceFactory(user=test_user)
        
        data = {
            'source': source.id,
            'amount': Decimal('1500'),
            'date': date.today(),
            'currency': 'USD',
            'notes': 'Test entry'
        }
        
        # Mock request context
        from rest_framework.test import APIRequestFactory
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = test_user
        
        serializer = IncomeEntrySerializer(data=data, context={'request': request})
        assert serializer.is_valid()
        entry = serializer.save(user=test_user)
        
        assert entry.amount == Decimal('1500')
        assert entry.source == source
    
    def test_income_entry_source_name_serialization(self, test_user):
        """Test source_name serialization"""
        source = IncomeSourceFactory(user=test_user, name="Test Source")
        entry = IncomeEntryFactory(user=test_user, source=source)
        
        serializer = IncomeEntrySerializer(entry)
        data = serializer.data
        
        # Should serialize source_name correctly
        assert 'source_name' in data
        assert data['source_name'] == "Test Source"


@pytest.mark.django_db
class TestExpenseCategorySerializer:
    """Test ExpenseCategory serializer"""
    
    def test_expense_category_serialization(self, test_user):
        """Test serializing an expense category"""
        category = ExpenseCategoryFactory(
            user=test_user,
            name='Food',
            type='variable'
        )
        
        serializer = ExpenseCategorySerializer(category)
        data = serializer.data
        
        assert data['name'] == 'Food'
        assert data['type'] == 'variable'
    
    def test_expense_category_deserialization(self, test_user):
        """Test deserializing expense category data"""
        data = {
            'name': 'Rent',
            'type': 'fixed',
            'monthly_limit': Decimal('1000')
        }
        
        serializer = ExpenseCategorySerializer(data=data)
        assert serializer.is_valid()
        category = serializer.save(user=test_user)
        
        assert category.name == 'Rent'
        assert category.type == 'fixed'


@pytest.mark.django_db
class TestExpenseEntrySerializer:
    """Test ExpenseEntry serializer"""
    
    def test_expense_entry_serialization(self, test_user):
        """Test serializing an expense entry"""
        category = ExpenseCategoryFactory(user=test_user)
        entry = ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('500'),
            date=date.today()
        )
        
        serializer = ExpenseEntrySerializer(entry)
        data = serializer.data
        
        assert float(data['amount']) == 500.0
        assert data['category'] == category.id
        assert 'category_name' in data
    
    def test_expense_entry_deserialization(self, test_user):
        """Test deserializing expense entry data"""
        category = ExpenseCategoryFactory(user=test_user)
        
        data = {
            'category': category.id,
            'amount': Decimal('750'),
            'date': date.today(),
            'currency': 'USD',
            'notes': 'Test expense'
        }
        
        # Mock request context
        from rest_framework.test import APIRequestFactory
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = test_user
        
        serializer = ExpenseEntrySerializer(data=data, context={'request': request})
        assert serializer.is_valid()
        entry = serializer.save(user=test_user)
        
        assert entry.amount == Decimal('750')
        assert entry.category == category
    
    def test_expense_entry_category_name_serialization(self, test_user):
        """Test category_name serialization"""
        category = ExpenseCategoryFactory(user=test_user, name="Test Category")
        entry = ExpenseEntryFactory(user=test_user, category=category)
        
        serializer = ExpenseEntrySerializer(entry)
        data = serializer.data
        
        # Should serialize category_name correctly
        assert 'category_name' in data
        assert data['category_name'] == "Test Category"


@pytest.mark.django_db
class TestBudgetSerializer:
    """Test Budget serializer"""
    
    def test_budget_serialization(self, test_user):
        """Test serializing a budget"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('5000')
        )
        
        serializer = BudgetSerializer(budget)
        data = serializer.data
        
        assert float(data['amount']) == 5000.0
        assert 'spent_amount' in data
        assert 'remaining_amount' in data
        assert 'progress_percentage' in data
    
    def test_budget_properties_serialization(self, test_user):
        """Test that budget properties are serialized correctly"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('1000'),
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        
        serializer = BudgetSerializer(budget)
        data = serializer.data
        
        # All properties should be floats
        assert isinstance(data['spent_amount'], float)
        assert isinstance(data['remaining_amount'], float)
        assert isinstance(data['progress_percentage'], (int, float))
        assert 0 <= data['progress_percentage'] <= 100
    
    def test_budget_properties_none_values(self, test_user):
        """Test budget properties when values might be None"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('0'),  # Zero amount
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        
        serializer = BudgetSerializer(budget)
        data = serializer.data
        
        # Should handle zero/None values gracefully
        assert isinstance(data['spent_amount'], float)
        assert isinstance(data['remaining_amount'], float)
        assert isinstance(data['progress_percentage'], (int, float))


@pytest.mark.django_db
class TestInvoiceSerializer:
    """Test Invoice serializer"""
    
    def test_invoice_serialization(self, test_user):
        """Test serializing an invoice"""
        project = ProjectFactory(user=test_user)
        invoice = InvoiceFactory(
            user=test_user,
            project=project,
            amount=Decimal('1000'),
            tax_percentage=Decimal('10'),
            discount_percentage=Decimal('5')
        )
        
        serializer = InvoiceSerializer(invoice)
        data = serializer.data
        
        assert float(data['amount']) == 1000.0
        assert 'subtotal' in data
        assert 'tax_amount' in data
        assert 'discount_amount' in data
        assert 'total_amount' in data
    
    def test_invoice_calculations_serialization(self, test_user):
        """Test invoice calculations are serialized correctly"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('1000'),
            tax_percentage=Decimal('10'),
            discount_percentage=Decimal('5')
        )
        
        serializer = InvoiceSerializer(invoice)
        data = serializer.data
        
        # All calculated fields should be floats
        assert isinstance(data['subtotal'], float)
        assert isinstance(data['tax_amount'], float)
        assert isinstance(data['discount_amount'], float)
        assert isinstance(data['total_amount'], float)
        
        # Verify calculations (discount first, then tax on the discounted amount)
        assert data['subtotal'] == 1000.0
        assert data['discount_amount'] == 50.0
        assert data['tax_amount'] == 95.0   # 10% of (1000 - 50)
        assert data['total_amount'] == 1045.0  # 950 + 95
    
    def test_invoice_properties_none_values(self, test_user):
        """Test invoice properties with None values"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('0'),  # Zero amount
            tax_percentage=Decimal('0'),
            discount_percentage=Decimal('0')
        )
        
        serializer = InvoiceSerializer(invoice)
        data = serializer.data
        
        # Should handle zero/None values gracefully
        assert isinstance(data['subtotal'], float)
        assert isinstance(data['tax_amount'], float)
        assert isinstance(data['discount_amount'], float)
        assert isinstance(data['total_amount'], float)
    
    def test_budget_spent_amount_none(self, test_user):
        """Test budget spent_amount when None"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('1000'),
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        # No expenses, so spent_amount should be 0
        
        serializer = BudgetSerializer(budget)
        data = serializer.data
        
        # Should handle None/zero spent_amount
        assert isinstance(data['spent_amount'], float)
        assert data['spent_amount'] >= 0.0
    
    def test_budget_remaining_amount_none(self, test_user):
        """Test budget remaining_amount when None"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('1000'),
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        
        serializer = BudgetSerializer(budget)
        data = serializer.data
        
        # Should handle None remaining_amount
        assert isinstance(data['remaining_amount'], float)
    
    def test_budget_progress_percentage_none(self, test_user):
        """Test budget progress_percentage when None"""
        category = ExpenseCategoryFactory(user=test_user)
        budget = BudgetFactory(
            user=test_user,
            category=category,
            amount=Decimal('0'),  # Zero amount
            start_date=date.today() - timedelta(days=15),
            end_date=date.today() + timedelta(days=15)
        )
        
        serializer = BudgetSerializer(budget)
        data = serializer.data
        
        # Should handle None/zero progress_percentage
        assert isinstance(data['progress_percentage'], (int, float))
        assert data['progress_percentage'] == 0.0
    
    def test_invoice_subtotal_none(self, test_user):
        """Test invoice subtotal when None"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('0')
        )
        
        serializer = InvoiceSerializer(invoice)
        data = serializer.data
        
        # Should handle None subtotal
        assert isinstance(data['subtotal'], float)
        assert data['subtotal'] == 0.0
    
    def test_invoice_tax_amount_none(self, test_user):
        """Test invoice tax_amount when None"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('0'),
            tax_percentage=Decimal('0')
        )
        
        serializer = InvoiceSerializer(invoice)
        data = serializer.data
        
        # Should handle None tax_amount
        assert isinstance(data['tax_amount'], float)
        assert data['tax_amount'] == 0.0
    
    def test_invoice_discount_amount_none(self, test_user):
        """Test invoice discount_amount when None"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('0'),
            discount_percentage=Decimal('0')
        )
        
        serializer = InvoiceSerializer(invoice)
        data = serializer.data
        
        # Should handle None discount_amount
        assert isinstance(data['discount_amount'], float)
        assert data['discount_amount'] == 0.0
    
    def test_invoice_total_amount_none(self, test_user):
        """Test invoice total_amount when None"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('0'),
            tax_percentage=Decimal('0'),
            discount_percentage=Decimal('0')
        )
        
        serializer = InvoiceSerializer(invoice)
        data = serializer.data
        
        # Should handle None total_amount
        assert isinstance(data['total_amount'], float)
        assert data['total_amount'] == 0.0


@pytest.mark.django_db
class TestProjectSerializer:
    """Test Project serializer"""
    
    def test_project_serialization(self, test_user):
        """Test serializing a project"""
        project = ProjectFactory(
            user=test_user,
            title='Test Project',
            budget=Decimal('50000')
        )
        
        serializer = ProjectSerializer(project)
        data = serializer.data
        
        assert data['title'] == 'Test Project'
        assert float(data['budget']) == 50000.0


@pytest.mark.django_db
class TestNotificationSerializer:
    """Test Notification serializer"""
    
    def test_notification_serialization(self, test_user):
        """Test serializing a notification"""
        notification = NotificationFactory(
            user=test_user,
            type='success',
            title='Test Notification',
            message='Test message'
        )
        
        serializer = NotificationSerializer(notification)
        data = serializer.data
        
        assert data['type'] == 'success'
        assert data['title'] == 'Test Notification'
        assert data['is_read'] is False


@pytest.mark.django_db
class TestUserSerializer:
    """Test User serializer"""
    
    def test_user_serialization(self, test_user):
        """Test serializing a user"""
        serializer = UserSerializer(test_user)
        data = serializer.data
        
        assert data['username'] == test_user.username
        assert data['email'] == test_user.email
        assert 'profile' in data
    
    def test_user_serialization_no_profile(self):
        """Test serializing user without profile"""
        user = UserFactory()
        # Don't create profile
        
        serializer = UserSerializer(user)
        data = serializer.data
        
        # Should handle missing profile gracefully
        assert data['profile'] is None


@pytest.mark.django_db
class TestUserProfileSerializer:
    """Test UserProfile serializer"""
    
    def test_user_profile_serialization(self, test_user):
        """Test serializing a user profile"""
        profile = test_user.profile
        
        serializer = UserProfileSerializer(profile)
        data = serializer.data
        
        assert data['full_name'] == profile.full_name
        assert data['role'] == profile.role


@pytest.mark.django_db
class TestReportSnapshotSerializer:
    """Test ReportSnapshot serializer"""
    
    def test_report_snapshot_serialization(self, test_user):
        """Test serializing a report snapshot"""
        report = ReportSnapshotFactory(
            user=test_user,
            title='Monthly Report',
            total_income=Decimal('5000'),
            total_expense=Decimal('3000')
        )
        
        serializer = ReportSnapshotSerializer(report)
        data = serializer.data
        
        assert data['title'] == 'Monthly Report'
        assert float(data['total_income']) == 5000.0
        assert float(data['total_expense']) == 3000.0
        assert float(data['net_balance']) == 2000.0


@pytest.mark.django_db
class TestUserPreferencesSerializer:
    """Test UserPreferences serializer"""
    
    def test_user_preferences_serialization(self, test_user):
        """Test serializing user preferences"""
        preferences = test_user.preferences
        
        serializer = UserPreferencesSerializer(preferences)
        data = serializer.data
        
        assert data['default_currency'] == preferences.default_currency
        assert data['timezone'] == preferences.timezone


@pytest.mark.django_db
class TestCurrencyExchangeRateSerializer:
    """Test CurrencyExchangeRate serializer"""
    
    def test_currency_exchange_rate_serialization(self):
        """Test serializing a currency exchange rate"""
        rate = CurrencyExchangeRateFactory(
            from_currency='USD',
            to_currency='EUR',
            rate=Decimal('0.85')
        )
        
        serializer = CurrencyExchangeRateSerializer(rate)
        data = serializer.data
        
        assert data['from_currency'] == 'USD'
        assert data['to_currency'] == 'EUR'
        assert float(data['rate']) == 0.85
    
    def test_currency_exchange_rate_deserialization(self):
        """Test deserializing currency exchange rate data"""
        data = {
            'from_currency': 'USD',
            'to_currency': 'GBP',
            'rate': Decimal('0.75'),
            'date': date.today()
        }
        
        serializer = CurrencyExchangeRateSerializer(data=data)
        assert serializer.is_valid()
        rate = serializer.save()
        
        assert rate.from_currency == 'USD'
        assert rate.to_currency == 'GBP'
        assert rate.rate == Decimal('0.75')

