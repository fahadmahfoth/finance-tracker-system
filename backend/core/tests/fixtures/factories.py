"""
Factory classes for creating test data using factory_boy
"""
import factory
from factory import fuzzy
from factory import django
from django.contrib.auth.models import User
from decimal import Decimal
from datetime import date, timedelta
from core.models import (
    UserProfile, UserPreferences, Goal, IncomeSource, IncomeEntry,
    ExpenseCategory, ExpenseEntry, Project, ReportSnapshot,
    Budget, Invoice, Notification, CurrencyExchangeRate,
    AutoReportSettings, ActivityLog,
    Debt, DebtPayment, AssetType, Asset, RecurringInvoice
)


class UserFactory(django.DjangoModelFactory):
    class Meta:
        model = User
        django_get_or_create = ('username',)

    username = factory.Sequence(lambda n: f'user{n}')
    email = factory.LazyAttribute(lambda obj: f'{obj.username}@example.com')
    password = factory.PostGenerationMethodCall('set_password', 'testpass123')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')


class UserProfileFactory(django.DjangoModelFactory):
    class Meta:
        model = UserProfile

    user = factory.SubFactory(UserFactory)
    full_name = factory.LazyAttribute(lambda obj: f'{obj.user.first_name} {obj.user.last_name}')
    role = fuzzy.FuzzyChoice(['owner', 'member'])


class UserPreferencesFactory(django.DjangoModelFactory):
    class Meta:
        model = UserPreferences

    user = factory.SubFactory(UserFactory)
    default_currency = fuzzy.FuzzyChoice(['USD', 'EUR', 'SAR', 'AED', 'EGP', 'IQD'])
    timezone = fuzzy.FuzzyChoice(['UTC', 'Asia/Baghdad', 'Asia/Riyadh', 'Asia/Dubai', 'Africa/Cairo'])
    date_format = fuzzy.FuzzyChoice(['YYYY-MM-DD', 'DD/MM/YYYY', 'MM/DD/YYYY'])
    number_format = factory.LazyAttribute(lambda obj: 'ar-IQ' if obj.default_currency == 'IQD' else 'en-US')


class IncomeSourceFactory(django.DjangoModelFactory):
    class Meta:
        model = IncomeSource

    user = factory.SubFactory(UserFactory)
    name = factory.Faker('company')
    type = fuzzy.FuzzyChoice(['salary', 'freelance', 'investment', 'business', 'other'])
    currency = factory.LazyAttribute(lambda obj: obj.user.preferences.default_currency if hasattr(obj.user, 'preferences') else 'USD')


class ExpenseCategoryFactory(django.DjangoModelFactory):
    class Meta:
        model = ExpenseCategory

    user = factory.SubFactory(UserFactory)
    name = factory.Faker('word')
    type = fuzzy.FuzzyChoice(['fixed', 'variable'])
    monthly_limit = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(1000, 10000).fuzz())))


class ProjectFactory(django.DjangoModelFactory):
    class Meta:
        model = Project

    user = factory.SubFactory(UserFactory)
    client_name = factory.Faker('company')
    title = factory.Faker('sentence', nb_words=4)
    budget = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(10000, 100000).fuzz())))
    cost_estimate = factory.LazyAttribute(lambda obj: obj.budget * Decimal('0.6'))
    status = fuzzy.FuzzyChoice(['planning', 'active', 'completed', 'cancelled'])
    start_date = factory.Faker('date_between', start_date='-1y', end_date='today')
    end_date = factory.LazyAttribute(lambda obj: obj.start_date + timedelta(days=90) if obj.start_date else None)


class IncomeEntryFactory(django.DjangoModelFactory):
    class Meta:
        model = IncomeEntry

    user = factory.SubFactory(UserFactory)
    source = factory.SubFactory(IncomeSourceFactory, user=factory.SelfAttribute('..user'))
    amount = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(100, 5000).fuzz())))
    date = factory.Faker('date_between', start_date='-1y', end_date='today')
    currency = factory.LazyAttribute(lambda obj: obj.source.currency)
    notes = factory.Faker('sentence', nb_words=6)
    project = None


class ExpenseEntryFactory(django.DjangoModelFactory):
    class Meta:
        model = ExpenseEntry

    user = factory.SubFactory(UserFactory)
    category = factory.SubFactory(ExpenseCategoryFactory, user=factory.SelfAttribute('..user'))
    amount = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(10, 1000).fuzz())))
    date = factory.Faker('date_between', start_date='-1y', end_date='today')
    currency = factory.LazyAttribute(lambda obj: obj.user.preferences.default_currency if hasattr(obj.user, 'preferences') else 'USD')
    notes = factory.Faker('sentence', nb_words=4)


class GoalFactory(django.DjangoModelFactory):
    class Meta:
        model = Goal

    user = factory.SubFactory(UserFactory)
    title = factory.Faker('sentence', nb_words=4)
    description = factory.Faker('text', max_nb_chars=200)
    target_amount = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(1000, 50000).fuzz())))
    current_amount = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(0, 5000).fuzz())))
    start_date = factory.Faker('date_between', start_date='-6m', end_date='today')
    end_date = factory.LazyAttribute(lambda obj: obj.start_date + timedelta(days=365))
    status = fuzzy.FuzzyChoice(['active', 'achieved', 'failed'])
    category = fuzzy.FuzzyChoice(['saving', 'income', 'expense_reduction'])


class BudgetFactory(django.DjangoModelFactory):
    class Meta:
        model = Budget

    user = factory.SubFactory(UserFactory)
    category = factory.SubFactory(ExpenseCategoryFactory, user=factory.SelfAttribute('..user'))
    name = factory.Faker('sentence', nb_words=3)
    amount = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(500, 5000).fuzz())))
    currency = factory.LazyAttribute(lambda obj: obj.user.preferences.default_currency if hasattr(obj.user, 'preferences') else 'USD')
    period = fuzzy.FuzzyChoice(['monthly', 'yearly', 'custom'])
    start_date = factory.Faker('date_between', start_date='-1y', end_date='today')
    end_date = factory.LazyAttribute(lambda obj: obj.start_date + timedelta(days=30) if obj.period == 'monthly' else obj.start_date + timedelta(days=365))
    is_active = True


class InvoiceFactory(django.DjangoModelFactory):
    class Meta:
        model = Invoice

    user = factory.SubFactory(UserFactory)
    project = factory.SubFactory(ProjectFactory, user=factory.SelfAttribute('..user'))
    invoice_number = factory.Sequence(lambda n: f'INV-{n:06d}')
    client_name = factory.Faker('company')
    client_email = factory.Faker('email')
    client_address = factory.Faker('address')
    amount = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(500, 10000).fuzz())))
    currency = factory.LazyAttribute(lambda obj: obj.user.preferences.default_currency if hasattr(obj.user, 'preferences') else 'USD')
    tax_percentage = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(0, 20).fuzz())))
    discount_percentage = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(0, 10).fuzz())))
    status = fuzzy.FuzzyChoice(['draft', 'sent', 'paid', 'overdue', 'cancelled'])
    issue_date = factory.Faker('date_between', start_date='-1y', end_date='today')
    due_date = factory.LazyAttribute(lambda obj: obj.issue_date + timedelta(days=30))
    paid_date = factory.LazyAttribute(lambda obj: obj.issue_date + timedelta(days=15) if obj.status == 'paid' else None)
    notes = factory.Faker('sentence', nb_words=8)
    items = factory.LazyFunction(lambda: [
        {
            'description': 'Service item',
            'quantity': 1,
            'unit_price': str(Decimal('100.00'))
        }
    ])


class ReportSnapshotFactory(django.DjangoModelFactory):
    class Meta:
        model = ReportSnapshot

    user = factory.SubFactory(UserFactory)
    title = factory.Faker('sentence', nb_words=4)
    period_start = factory.Faker('date_between', start_date='-1y', end_date='today')
    period_end = factory.LazyAttribute(lambda obj: obj.period_start + timedelta(days=30))
    total_income = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(1000, 10000).fuzz())))
    total_expense = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(500, 8000).fuzz())))
    net_balance = factory.LazyAttribute(lambda obj: obj.total_income - obj.total_expense)
    base_currency = factory.LazyAttribute(lambda obj: obj.user.preferences.default_currency if hasattr(obj.user, 'preferences') else 'USD')
    goal_progress = factory.LazyFunction(lambda: {})


class NotificationFactory(django.DjangoModelFactory):
    class Meta:
        model = Notification

    user = factory.SubFactory(UserFactory)
    type = fuzzy.FuzzyChoice(['info', 'success', 'warning', 'danger'])
    title = factory.Faker('sentence', nb_words=4)
    message = factory.Faker('text', max_nb_chars=200)
    is_read = False
    related_model = factory.Faker('word')
    related_id = factory.LazyFunction(lambda: fuzzy.FuzzyInteger(1, 1000).fuzz())


class CurrencyExchangeRateFactory(django.DjangoModelFactory):
    class Meta:
        model = CurrencyExchangeRate

    from_currency = fuzzy.FuzzyChoice(['USD', 'EUR', 'SAR', 'AED', 'EGP', 'IQD'])
    to_currency = fuzzy.FuzzyChoice(['USD', 'EUR', 'SAR', 'AED', 'EGP', 'IQD'])
    rate = factory.LazyFunction(lambda: Decimal(str(fuzzy.FuzzyDecimal(0.1, 10).fuzz())))
    date = factory.Faker('date_between', start_date='-1y', end_date='today')


class DebtFactory(django.DjangoModelFactory):
    class Meta:
        model = Debt

    user = factory.SubFactory(UserFactory)
    name = factory.Faker('company')
    debt_type = fuzzy.FuzzyChoice(['personal_loan', 'mortgage', 'car_loan', 'business_loan', 'other'])
    total_amount = factory.LazyFunction(lambda: Decimal('10000.00'))
    remaining_amount = factory.LazyAttribute(lambda obj: obj.total_amount)
    monthly_payment = factory.LazyFunction(lambda: Decimal('500.00'))
    start_date = factory.Faker('date_between', start_date='-1y', end_date='today')
    due_date = factory.LazyAttribute(lambda obj: obj.start_date + timedelta(days=30))
    currency = factory.LazyAttribute(
        lambda obj: obj.user.preferences.default_currency if hasattr(obj.user, 'preferences') else 'USD'
    )
    payment_schedule = 'monthly'
    is_active = True


class DebtPaymentFactory(django.DjangoModelFactory):
    class Meta:
        model = DebtPayment

    debt = factory.SubFactory(DebtFactory)
    amount = factory.LazyFunction(lambda: Decimal('500.00'))
    payment_date = factory.Faker('date_between', start_date='-6m', end_date='today')


class AssetTypeFactory(django.DjangoModelFactory):
    class Meta:
        model = AssetType

    user = factory.SubFactory(UserFactory)
    name = factory.Sequence(lambda n: f'Asset Type {n}')
    depreciation_method = fuzzy.FuzzyChoice(['straight_line', 'declining_balance', 'none'])
    default_depreciation_rate = factory.LazyFunction(lambda: Decimal('10.00'))
    is_active = True


class AssetFactory(django.DjangoModelFactory):
    class Meta:
        model = Asset

    user = factory.SubFactory(UserFactory)
    name = factory.Faker('word')
    asset_type = factory.SubFactory(AssetTypeFactory, user=factory.SelfAttribute('..user'))
    purchase_date = factory.Faker('date_between', start_date='-3y', end_date='today')
    purchase_price = factory.LazyFunction(lambda: Decimal('20000.00'))
    current_value = factory.LazyFunction(lambda: Decimal('18000.00'))
    currency = factory.LazyAttribute(
        lambda obj: obj.user.preferences.default_currency if hasattr(obj.user, 'preferences') else 'USD'
    )
    status = 'active'
    linked_debt = None


class RecurringInvoiceFactory(django.DjangoModelFactory):
    class Meta:
        model = RecurringInvoice

    user = factory.SubFactory(UserFactory)
    name = factory.Faker('word')
    amount = factory.LazyFunction(lambda: Decimal('99.00'))
    currency = factory.LazyAttribute(
        lambda obj: obj.user.preferences.default_currency if hasattr(obj.user, 'preferences') else 'USD'
    )
    recurrence_type = 'monthly'
    start_date = factory.Faker('date_between', start_date='-1y', end_date='today')
    next_due_date = factory.LazyAttribute(lambda obj: obj.start_date + timedelta(days=30))
    is_active = True
    status = 'active'
    notify_days_before = factory.LazyFunction(lambda: [1, 3, 7])


class AutoReportSettingsFactory(django.DjangoModelFactory):
    class Meta:
        model = AutoReportSettings

    user = factory.SubFactory(UserFactory)
    enabled = False


class ActivityLogFactory(django.DjangoModelFactory):
    class Meta:
        model = ActivityLog

    user = factory.SubFactory(UserFactory)
    action = fuzzy.FuzzyChoice(['create', 'update', 'delete', 'login', 'logout', 'export', 'import'])
    model_name = factory.Faker('word')
    object_id = factory.LazyFunction(lambda: fuzzy.FuzzyInteger(1, 1000).fuzz())
    description = factory.Faker('sentence', nb_words=6)
    ip_address = factory.Faker('ipv4')
    user_agent = factory.Faker('user_agent')

