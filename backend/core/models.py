from django.db import models, transaction
from django.db.models import Sum
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from datetime import timedelta
from .utils.dates import user_today, next_occurrence


class UserProfile(models.Model):
    """Extended user profile with role and full name"""
    ROLE_CHOICES = [
        ('owner', 'Owner'),
        ('member', 'Member'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=255)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='member')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.full_name} ({self.role})"


class OAuthProvider(models.Model):
    """Model to link OAuth providers with Django User"""
    PROVIDER_CHOICES = [
        ('google', 'Google'),
        ('facebook', 'Facebook'),
        ('apple', 'Apple'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='oauth_providers')
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    provider_user_id = models.CharField(max_length=255)  # Firebase UID
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = [['provider', 'provider_user_id']]
        indexes = [
            models.Index(fields=['provider', 'provider_user_id']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.provider}"


class Goal(models.Model):
    """Financial goals model"""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('achieved', 'Achieved'),
        ('failed', 'Failed'),
    ]
    
    CATEGORY_CHOICES = [
        ('saving', 'Saving'),
        ('income', 'Income'),
        ('expense_reduction', 'Expense Reduction'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='goals')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    target_amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    current_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if not self.currency:
            from .services.currency_exchange import user_currency
            self.currency = user_currency(self.user)
        return super().save(*args, **kwargs)

    @property
    def progress_percentage(self):
        """Calculate progress percentage"""
        if self.target_amount == 0:
            return 0
        return min(100, (self.current_amount / self.target_amount) * 100)
    
    @property
    def days_remaining(self):
        """Calculate days remaining"""
        today = user_today(self.user)
        if self.end_date < today:
            return 0
        return (self.end_date - today).days
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"


class IncomeSource(models.Model):
    """Income sources model"""
    TYPE_CHOICES = [
        ('salary', 'Salary'),
        ('freelance', 'Freelance'),
        ('investment', 'Investment'),
        ('business', 'Business'),
        ('other', 'Other'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='income_sources')
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.type}) - {self.user.username}"


class Project(models.Model):
    """Projects model"""
    STATUS_CHOICES = [
        ('planning', 'Planning'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='projects')
    client_name = models.CharField(max_length=255)
    title = models.CharField(max_length=255)
    budget = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    cost_estimate = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    name = models.CharField(blank=True, max_length=255)
    description = models.TextField(blank=True)
    project_type = models.CharField(choices=[('commercial', 'Commercial'), ('investment', 'Investment'), ('real_estate', 'Real Estate'), ('startup', 'Startup'), ('expansion', 'Expansion'), ('other', 'Other')], default='commercial', max_length=20)
    currency = models.CharField(choices=[('USD', 'USD'), ('EUR', 'EUR'), ('SAR', 'SAR'), ('AED', 'AED'), ('EGP', 'EGP'), ('IQD', 'IQD')], default='USD', max_length=3)
    total_budget = models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True, validators=[MinValueValidator(0)])
    expected_roi = models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)
    discount_rate = models.DecimalField(decimal_places=2, default=Decimal('5.00'), max_digits=5)
    risk_level = models.CharField(choices=[('low', 'Low'), ('medium', 'Medium'), ('high', 'High')], default='medium', max_length=10)
    notes = models.TextField(blank=True)
    initial_investment = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True,
                                             validators=[MinValueValidator(0)])

    class Meta:
        indexes = [
            models.Index(fields=['user', '-created_at'], name='core_projec_user_id_1a2b3c_idx'),
            models.Index(fields=['status', '-created_at'], name='core_projec_status_4d5e6f_idx'),
        ]

    def __str__(self):
        return f"{self.title} - {self.client_name}"


class IncomeEntry(models.Model):
    """Income entries model"""
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='income_entries')
    source = models.ForeignKey(IncomeSource, on_delete=models.CASCADE, related_name='entries')
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    date = models.DateField()
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    project = models.ForeignKey(Project, on_delete=models.SET_NULL, null=True, blank=True, related_name='income_entries')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['user', '-date']),
            models.Index(fields=['currency', '-date']),
            models.Index(fields=['source', '-date']),
        ]
    
    def __str__(self):
        return f"{self.amount} {self.currency} from {self.source.name} - {self.date}"


class ExpenseCategory(models.Model):
    """Expense categories model"""
    TYPE_CHOICES = [
        ('fixed', 'Fixed'),
        ('variable', 'Variable'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expense_categories')
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    monthly_limit = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.type}) - {self.user.username}"


class ExpenseEntry(models.Model):
    """Expense entries model"""
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expense_entries')
    category = models.ForeignKey(ExpenseCategory, on_delete=models.CASCADE, related_name='entries')
    subscription_invoice = models.OneToOneField(
        'Invoice', on_delete=models.SET_NULL, related_name='generated_expense', null=True, blank=True,
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    date = models.DateField()
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['user', '-date']),
            models.Index(fields=['currency', '-date']),
            models.Index(fields=['category', '-date']),
        ]
    
    def __str__(self):
        return f"{self.amount} {self.currency} - {self.category.name} - {self.date}"


class ReportSnapshot(models.Model):
    """Report snapshots model"""
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports')
    title = models.CharField(max_length=255)
    period_start = models.DateField()
    period_end = models.DateField()
    total_income = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_expense = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    net_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    base_currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    goal_progress = models.JSONField(default=dict)  # Stores goal progress data
    snapshot_details = models.JSONField(default=dict)
    generated_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"{self.title} - {self.user.username} ({self.period_start} to {self.period_end})"


class AutoReportSettings(models.Model):
    """Auto report settings model"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='auto_report_settings')
    enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Auto Report Settings - {self.user.username} ({'Enabled' if self.enabled else 'Disabled'})"


class UserPreferences(models.Model):
    """User preferences model"""
    TIMEZONE_CHOICES = [
        ('UTC', 'UTC'),
        ('Asia/Baghdad', 'Asia/Baghdad'),
        ('Asia/Riyadh', 'Asia/Riyadh'),
        ('Asia/Dubai', 'Asia/Dubai'),
        ('Africa/Cairo', 'Africa/Cairo'),
    ]
    
    DATE_FORMAT_CHOICES = [
        ('YYYY-MM-DD', 'YYYY-MM-DD'),
        ('DD/MM/YYYY', 'DD/MM/YYYY'),
        ('MM/DD/YYYY', 'MM/DD/YYYY'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='preferences')
    default_currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    timezone = models.CharField(max_length=50, choices=TIMEZONE_CHOICES, default='UTC')
    date_format = models.CharField(max_length=20, choices=DATE_FORMAT_CHOICES, default='YYYY-MM-DD')
    number_format = models.CharField(max_length=20, default='en-US')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Preferences - {self.user.username} ({self.default_currency})"


class CurrencyExchangeRate(models.Model):
    """Currency exchange rate model"""
    from_currency = models.CharField(max_length=3)
    to_currency = models.CharField(max_length=3)
    rate = models.DecimalField(
        max_digits=24, decimal_places=12, validators=[MinValueValidator(Decimal('0.000000000001'))]
    )
    source = models.CharField(max_length=32, default='legacy')
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date']
        unique_together = ['from_currency', 'to_currency', 'date']
    
    def __str__(self):
        return f"{self.from_currency} -> {self.to_currency}: {self.rate} ({self.date})"


class ActivityLog(models.Model):
    """Activity log model for tracking user actions"""
    ACTION_CHOICES = [
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('export', 'Export'),
        ('import', 'Import'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='activity_logs')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    model_name = models.CharField(max_length=100)
    object_id = models.IntegerField(null=True, blank=True)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['action', '-created_at']),
        ]
    
    def __str__(self):
        user_str = self.user.username if self.user else 'Unknown'
        return f"{user_str} - {self.action} {self.model_name} - {self.created_at}"


class Notification(models.Model):
    """Notification model"""
    TYPE_CHOICES = [
        ('info', 'Info'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('danger', 'Danger'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='info')
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    related_model = models.CharField(max_length=100, blank=True)
    related_id = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'is_read']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"


class Budget(models.Model):
    """Budget model for managing monthly/yearly budgets"""
    PERIOD_CHOICES = [
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
        ('custom', 'Custom'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    category = models.ForeignKey(ExpenseCategory, on_delete=models.CASCADE, related_name='budgets', null=True, blank=True)
    name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    period = models.CharField(max_length=10, choices=PERIOD_CHOICES, default='monthly')
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    @property
    def spent_amount(self):
        from .services.currency_exchange import sum_in_currency

        expenses = ExpenseEntry.objects.filter(user=self.user, date__range=(self.start_date, self.end_date))
        if self.category_id:
            expenses = expenses.filter(category_id=self.category_id)
        return sum_in_currency(expenses.values_list('amount', 'currency', 'date'), self.currency)

    @property
    def remaining_amount(self):
        """Calculate remaining budget"""
        return self.amount - self.spent_amount
    
    @property
    def progress_percentage(self):
        """Calculate budget usage percentage"""
        if self.amount == 0:
            return 0
        return (self.spent_amount / self.amount) * 100
    
    def __str__(self):
        return f"{self.name} - {self.user.username}"


class Invoice(models.Model):
    """Invoice model for project billing"""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('sent', 'Sent'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invoices')
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='invoices', null=True, blank=True)
    invoice_number = models.CharField(max_length=50, unique=True)
    client_name = models.CharField(max_length=255)
    client_email = models.EmailField(blank=True)
    client_address = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    issue_date = models.DateField()
    due_date = models.DateField()
    paid_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    items = models.JSONField(default=list)  # List of invoice items
    subscription = models.ForeignKey(
        'RecurringInvoice', on_delete=models.SET_NULL, related_name='invoices', null=True, blank=True,
    )
    subscription_due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-issue_date']
        constraints = [
            models.UniqueConstraint(fields=['subscription', 'subscription_due_date'], name='unique_subscription_due_invoice'),
        ]
        indexes = [
            models.Index(fields=['user', '-issue_date']),
            models.Index(fields=['status']),
        ]
    
    @property
    def subtotal(self):
        """Calculate subtotal"""
        return self.amount
    
    @property
    def discount_amount(self):
        """Discount applied to the subtotal (discount is taken first)."""
        return (self.amount * self.discount_percentage / 100).quantize(Decimal('0.01'))

    @property
    def taxable_amount(self):
        """Amount that tax is charged on = subtotal - discount."""
        return self.amount - self.discount_amount

    @property
    def tax_amount(self):
        """Tax is charged on the post-discount (taxable) amount, not the subtotal."""
        return (self.taxable_amount * self.tax_percentage / 100).quantize(Decimal('0.01'))

    @property
    def total_amount(self):
        """Total = (subtotal - discount) + tax on that discounted amount."""
        return self.taxable_amount + self.tax_amount
    
    @property
    def is_overdue(self):
        """Check if invoice is overdue"""
        return self.status in {'sent', 'overdue'} and user_today(getattr(self, 'user', None)) > self.due_date

    def __str__(self):
        return f"Invoice #{self.invoice_number} - {self.client_name}"


class RecurringInvoice(models.Model):
    """Recurring Invoice/Subscription model"""
    RECURRENCE_TYPE_CHOICES = [
        ('weekly', 'Weekly'),
        ('biweekly', 'Bi-weekly'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('yearly', 'Yearly'),
        ('custom', 'Custom'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recurring_invoices')
    name = models.CharField(max_length=255)  # اسم الاشتراك/الخدمة
    description = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    category = models.ForeignKey(ExpenseCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='recurring_invoices')
    
    # Recurrence settings
    recurrence_type = models.CharField(max_length=20, choices=RECURRENCE_TYPE_CHOICES, default='monthly')
    custom_days = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(1)])  # للأشهر المخصصة
    
    # Dates
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)  # للاشتراكات المحدودة
    next_due_date = models.DateField()
    anchor_day = models.PositiveSmallIntegerField(null=True, editable=False)
    
    # Status
    is_active = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Auto expense creation
    auto_create_expense = models.BooleanField(default=True)
    expense_category = models.ForeignKey(ExpenseCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='auto_expenses_from_subscriptions')
    
    # Notifications
    notify_days_before = models.JSONField(default=list)  # [1, 3, 7] أيام قبل الاستحقاق
    
    # Provider information
    provider_name = models.CharField(max_length=255, blank=True)
    provider_contact = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)
    
    # Statistics
    total_generated = models.IntegerField(default=0)  # عدد الفواتير المولدة
    last_generated_date = models.DateField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['next_due_date', 'name']
        indexes = [
            models.Index(fields=['user', 'next_due_date'], name='core_recurr_user_id_idx'),
            models.Index(fields=['user', 'is_active', 'status'], name='core_recurr_user_id_2_idx'),
            models.Index(fields=['next_due_date'], name='core_recurr_next_due_idx'),
        ]
    
    def save(self, *args, **kwargs):
        if self.anchor_day is None and self.next_due_date:
            from .utils.dates import add_months

            self.anchor_day = self.next_due_date.day
            if self.start_date and self.recurrence_type in {'monthly', 'quarterly', 'yearly'}:
                months = (self.next_due_date.year - self.start_date.year) * 12
                months += self.next_due_date.month - self.start_date.month
                if add_months(self.start_date, months) == self.next_due_date:
                    self.anchor_day = self.start_date.day
        return super().save(*args, **kwargs)

    @property
    def is_due_soon(self):
        days = self.days_until_due
        return days is not None and 0 <= days <= 7

    @property
    def days_until_due(self):
        if not self.is_active or self.status != 'active':
            return None
        return (self.next_due_date - user_today(self.user)).days

    @property
    def total_paid(self):
        from .services.currency_exchange import sum_in_currency

        paid = self.invoices.filter(status='paid')
        return sum_in_currency(
            ((invoice.total_amount, invoice.currency, invoice.paid_date or invoice.issue_date)
             for invoice in paid),
            self.currency,
        )

    @property
    def remaining_occurrences(self):
        from .services.recurring_invoice_service import occurrences_between

        if self.status in {'cancelled', 'completed'}:
            return 0
        if not self.end_date:
            return None
        return sum(1 for _ in occurrences_between(self, self.next_due_date, self.end_date))

    def __str__(self):
        return f"{self.name} - {self.amount} {self.currency} ({self.user.username})"


class UserBehaviorProfile(models.Model):
    """User behavior profile learned from their actions"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='behavior_profile')
    
    # Spending patterns
    avg_monthly_income = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    avg_monthly_expense = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    saving_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Category preferences (JSON field)
    top_expense_categories = models.JSONField(default=list)  # [{"category": "Food", "percentage": 30}]
    top_income_sources = models.JSONField(default=list)
    
    # Behavioral patterns
    activity_frequency = models.CharField(max_length=20, default='monthly')  # 'daily', 'weekly', 'monthly'
    goal_completion_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    budget_adherence_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Risk indicators
    financial_health_score = models.IntegerField(default=50)  # 0-100
    risk_level = models.CharField(max_length=20, default='medium')  # 'low', 'medium', 'high'
    
    # Learning metadata
    last_updated = models.DateTimeField(auto_now=True)
    data_points_count = models.IntegerField(default=0)
    model_version = models.CharField(max_length=10, default='1.0')
    
    class Meta:
        indexes = [
            models.Index(fields=['financial_health_score']),
            models.Index(fields=['risk_level']),
        ]
    
    def __str__(self):
        return f"Behavior Profile - {self.user.username} (Health: {self.financial_health_score})"


class MLModel(models.Model):
    """Stores trained ML models"""
    MODEL_TYPES = [
        ('spending_pattern', 'Spending Pattern'),
        ('anomaly_detection', 'Anomaly Detection'),
        ('recommendation', 'Recommendation'),
        ('prediction', 'Prediction'),
    ]
    
    name = models.CharField(max_length=100)
    model_type = models.CharField(max_length=50, choices=MODEL_TYPES)
    version = models.CharField(max_length=20)
    
    # Model file (pickle or joblib)
    model_file = models.FileField(upload_to='ml_models/', null=True, blank=True)
    
    # Training metadata
    training_date = models.DateTimeField(auto_now_add=True)
    accuracy_score = models.DecimalField(max_digits=5, decimal_places=4, null=True, blank=True)
    training_samples = models.IntegerField(default=0)
    features_used = models.JSONField(default=list)
    
    # Model parameters
    hyperparameters = models.JSONField(default=dict)
    
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['name', 'version']
        ordering = ['-training_date']
    
    def __str__(self):
        return f"{self.name} v{self.version} ({self.model_type})"


class UserRecommendation(models.Model):
    """AI-generated recommendations for users"""
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recommendations')
    
    title = models.CharField(max_length=255)
    message = models.TextField()
    recommendation_type = models.CharField(max_length=50)  # 'budget', 'goal', 'spending', 'saving'
    
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    confidence_score = models.DecimalField(max_digits=5, decimal_places=4, default=0)
    
    # Action items
    suggested_actions = models.JSONField(default=list)  # [{"action": "...", "impact": "high"}]
    
    # User feedback
    is_read = models.BooleanField(default=False)
    is_applied = models.BooleanField(default=False)
    user_feedback = models.CharField(max_length=20, null=True, blank=True)  # 'helpful', 'not_helpful', 'maybe'
    
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-priority', '-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['priority', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.title} ({self.priority})"


class AdminReport(models.Model):
    """AI-generated reports for project owner"""
    REPORT_TYPES = [
        ('user_behavior', 'User Behavior Analysis'),
        ('financial_trends', 'Financial Trends'),
        ('system_usage', 'System Usage'),
        ('revenue_insights', 'Revenue Insights'),
        ('user_segmentation', 'User Segmentation'),
    ]
    
    report_type = models.CharField(max_length=50, choices=REPORT_TYPES)
    title = models.CharField(max_length=255)
    
    # Report data (JSON)
    summary = models.TextField()
    key_metrics = models.JSONField(default=dict)
    insights = models.JSONField(default=list)
    recommendations = models.JSONField(default=list)
    
    # Visualizations data
    charts_data = models.JSONField(default=dict)
    
    # Period
    period_start = models.DateField()
    period_end = models.DateField()
    
    generated_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-generated_at']
        indexes = [
            models.Index(fields=['report_type', '-generated_at']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.report_type}) - {self.generated_at.strftime('%Y-%m-%d')}"


class Debt(models.Model):
    """Debt model - Islamic system (no interest)"""
    DEBT_TYPE_CHOICES = [
        ('personal_loan', 'Personal Loan'),
        ('mortgage', 'Mortgage'),
        ('car_loan', 'Car Loan'),
        ('business_loan', 'Business Loan'),
        ('other', 'Other'),
    ]
    
    PAYMENT_SCHEDULE_CHOICES = [
        ('monthly', 'Monthly'),
        ('weekly', 'Weekly'),
        ('biweekly', 'Bi-weekly'),
        ('quarterly', 'Quarterly'),
        ('yearly', 'Yearly'),
        ('custom', 'Custom'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='debts')
    name = models.CharField(max_length=255)  # اسم الدائن/المؤسسة
    debt_type = models.CharField(max_length=20, choices=DEBT_TYPE_CHOICES, default='personal_loan')
    total_amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])  # المبلغ الأصلي فقط
    remaining_amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    opening_balance = models.DecimalField(max_digits=19, decimal_places=2, null=True, editable=False)
    monthly_payment = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])  # اختياري
    due_date = models.DateField(null=True, blank=True)  # تاريخ الاستحقاق الشهري
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)  # تاريخ نهاية الدين المتوقع
    planned_end_date = models.DateField(null=True, editable=False)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    payment_schedule = models.CharField(max_length=20, choices=PAYMENT_SCHEDULE_CHOICES, default='monthly')
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at'], name='core_debt_user_id_1a2b3c_idx'),
            models.Index(fields=['user', 'is_active'], name='core_debt_user_id_4d5e6f_idx'),
            models.Index(fields=['due_date'], name='core_debt_due_dat_7g8h9i_idx'),
        ]
    
    def save(self, *args, **kwargs):
        if self._state.adding:
            if self.opening_balance is None:
                self.opening_balance = self.remaining_amount
            self.planned_end_date = self.end_date
        return super().save(*args, **kwargs)

    def recalculate_balance(self, paid=None):
        paid = self.total_paid if paid is None else paid
        opening = self.opening_balance if self.opening_balance is not None else self.total_amount
        was_paid_off = self.remaining_amount == 0
        self.remaining_amount = max(Decimal('0'), opening - paid)
        if self.remaining_amount == 0:
            self.is_active = False
            self.end_date = self.payments.aggregate(last=models.Max('payment_date'))['last'] or self.end_date
        elif was_paid_off:
            self.is_active = True
            self.end_date = self.planned_end_date
        self.save(update_fields=['remaining_amount', 'is_active', 'end_date'])

    @property
    def months_remaining(self):
        """Calculate remaining months based on remaining amount and monthly payment"""
        if not self.monthly_payment or self.monthly_payment == 0:
            return None
        if self.remaining_amount <= 0:
            return 0
        from decimal import Decimal
        months = (self.remaining_amount / self.monthly_payment)
        return int(months) if months == int(months) else int(months) + 1
    
    @property
    def total_paid(self):
        """Calculate total amount paid (no interest in Islamic system)"""
        total_payments = self.payments.aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0')
        return total_payments
    
    @property
    def principal_paid(self):
        """Calculate principal paid (same as total_paid in Islamic system)"""
        return max(Decimal(0), self.total_amount - self.remaining_amount)
    
    @property
    def next_payment_date(self):
        """Calculate next payment date"""
        if not self.due_date:
            return None
        return next_occurrence(self.due_date, self.payment_schedule, user_today(self.user))

    @property
    def is_overdue(self):
        """Check if debt payment is overdue"""
        if not self.due_date or not self.is_active:
            return False
        today = user_today(self.user)
        if today <= self.due_date or self.remaining_amount <= 0:
            return False
        from .utils.dates import occurrence_count

        if not self.monthly_payment:
            return True
        count = occurrence_count(self.due_date, self.payment_schedule, today - timedelta(days=1))
        agreed_balance = self.opening_balance if self.opening_balance is not None else self.total_amount
        due = min(agreed_balance, self.monthly_payment * count)
        paid = self.payments.filter(payment_date__lte=today).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        return paid < due
    
    @property
    def completion_percentage(self):
        """Calculate completion percentage"""
        if self.total_amount == 0:
            return 0
        paid = self.total_amount - self.remaining_amount
        # Clamp to [0, 100] (remaining can briefly exceed total on bad data).
        return max(0, min(100, (paid / self.total_amount) * 100))
    
    def __str__(self):
        return f"{self.name} - {self.total_amount} {self.currency} ({self.user.username})"


class DebtPayment(models.Model):
    """Debt payment model - Islamic system (no interest)"""
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    debt = models.ForeignKey(Debt, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    payment_date = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-payment_date', '-created_at']
        indexes = [
            models.Index(fields=['debt', '-payment_date'], name='core_debtpa_debt_id_1j2k3l_idx'),
            models.Index(fields=['payment_date'], name='core_debtpa_paymen_4m5n6o_idx'),
        ]
    
    @transaction.atomic
    def save(self, *args, **kwargs):
        previous_debt = (
            DebtPayment.objects.filter(pk=self.pk).values_list('debt_id', flat=True).first()
            if self.pk else None
        )
        debts = list(Debt.objects.select_for_update().filter(
            pk__in={self.debt_id, previous_debt}
        ).order_by('pk'))
        result = super().save(*args, **kwargs)
        for debt in debts:
            debt.recalculate_balance()
            if debt.pk == self.debt_id:
                self.debt = debt
        return result

    @transaction.atomic
    def delete(self, *args, **kwargs):
        debt = Debt.objects.select_for_update().get(pk=self.debt_id)
        result = super().delete(*args, **kwargs)
        debt.recalculate_balance()
        self.debt = debt
        return result

    def __str__(self):
        return f"Payment {self.amount} {self.debt.currency} for {self.debt.name} - {self.payment_date}"


class AssetType(models.Model):
    """Asset type model for categorizing assets"""
    DEPRECIATION_METHOD_CHOICES = [
        ('straight_line', 'Straight Line'),
        ('declining_balance', 'Declining Balance'),
        ('none', 'None'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='asset_types')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    depreciation_method = models.CharField(max_length=20, choices=DEPRECIATION_METHOD_CHOICES, default='straight_line')
    default_depreciation_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        unique_together = [['user', 'name']]
        indexes = [
            models.Index(fields=['user', 'is_active'], name='core_assett_user_id_b3eaa0_idx'),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.user.username}"


class Asset(models.Model):
    """Asset model for tracking financial assets"""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('sold', 'Sold'),
        ('disposed', 'Disposed'),
        ('lost', 'Lost'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assets')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    asset_type = models.ForeignKey(AssetType, on_delete=models.SET_NULL, null=True, blank=True, related_name='assets')
    
    # Purchase information
    purchase_date = models.DateField()
    purchase_price = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    purchase_source = models.CharField(max_length=255, blank=True)
    
    # Current value
    current_value = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    
    # Asset details
    location = models.CharField(max_length=255, blank=True)  # For real estate
    serial_number = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Additional information
    warranty_expiry = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    
    # Link to debt (for mortgages, etc.)
    linked_debt = models.ForeignKey(Debt, on_delete=models.SET_NULL, null=True, blank=True, related_name='linked_assets')
    
    # Statistics (calculated fields)
    total_maintenance_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    total_depreciation = models.DecimalField(max_digits=15, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-purchase_date', 'name']
        indexes = [
            models.Index(fields=['user', 'status'], name='core_asset_user_id_5d6e7f_idx'),
            models.Index(fields=['user', 'asset_type'], name='core_asset_user_id_8a9b0c_idx'),
            models.Index(fields=['user', '-purchase_date'], name='core_asset_user_id_1d2e3f_idx'),
            models.Index(fields=['status'], name='core_asset_status_4a5b6c_idx'),
        ]
    
    @property
    def net_value(self):
        """Net value = current_value - linked debt remaining, in the asset's currency.

        The linked debt may be denominated in a different currency, so it is
        converted into this asset's currency before subtracting.
        """
        if not self.linked_debt_id:
            return self.current_value

        from .services.currency_exchange import convert_amount

        debt = self.linked_debt
        if not debt.is_active:
            return self.current_value
        debt_value = convert_amount(debt.remaining_amount, debt.currency, self.currency, user_today(self.user))
        return self.current_value - debt_value

    @property
    def appreciation_rate(self):
        """Calculate appreciation rate"""
        if self.purchase_price == 0:
            return Decimal('0')
        from .utils.dates import elapsed_years

        years_owned = elapsed_years(self.purchase_date, user_today(self.user))
        if years_owned <= 0:
            return Decimal('0')
        return ((self.current_value / self.purchase_price) ** (Decimal('1') / years_owned) - 1) * 100

    @property
    def total_return(self):
        """Calculate total return (current_value - purchase_price - total_maintenance_cost)"""
        return self.current_value - self.purchase_price - self.total_maintenance_cost
    
    def __str__(self):
        return f"{self.name} - {self.current_value} {self.currency} ({self.user.username})"


class AssetValueHistory(models.Model):
    """Model to track asset value changes over time"""
    CHANGE_REASON_CHOICES = [
        ('appreciation', 'Appreciation'),
        ('depreciation', 'Depreciation'),
        ('market_update', 'Market Update'),
        ('manual', 'Manual Update'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='value_history')
    value_date = models.DateField()
    value = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    change_reason = models.CharField(max_length=20, choices=CHANGE_REASON_CHOICES, default='manual')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-value_date', '-created_at']
        indexes = [
            models.Index(fields=['asset', '-value_date'], name='core_assetv_asset_i_7d8e9f_idx'),
            models.Index(fields=['value_date'], name='core_assetv_value_d_0a1b2c_idx'),
        ]
    
    def __str__(self):
        return f"{self.asset.name} - {self.value} {self.currency} on {self.value_date}"


class AssetDepreciation(models.Model):
    """Model to track asset depreciation"""
    DEPRECIATION_METHOD_CHOICES = [
        ('straight_line', 'Straight Line'),
        ('declining_balance', 'Declining Balance'),
    ]
    
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='depreciations')
    depreciation_date = models.DateField()
    depreciation_amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    remaining_value = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    method = models.CharField(max_length=20, choices=DEPRECIATION_METHOD_CHOICES, default='straight_line')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-depreciation_date', '-created_at']
        indexes = [
            models.Index(fields=['asset', '-depreciation_date'], name='core_assetd_asset_i_3c4d5e_idx'),
            models.Index(fields=['depreciation_date'], name='core_assetd_depreci_6f7g8h_idx'),
        ]
    
    def __str__(self):
        return f"{self.asset.name} - {self.depreciation_amount} on {self.depreciation_date}"


class AssetMaintenance(models.Model):
    """Model to track asset maintenance"""
    MAINTENANCE_TYPE_CHOICES = [
        ('routine', 'Routine'),
        ('repair', 'Repair'),
        ('upgrade', 'Upgrade'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('SAR', 'SAR'),
        ('AED', 'AED'),
        ('EGP', 'EGP'),
        ('IQD', 'IQD'),
    ]
    
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='maintenances')
    maintenance_date = models.DateField()
    maintenance_type = models.CharField(max_length=20, choices=MAINTENANCE_TYPE_CHOICES, default='routine')
    cost = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    description = models.TextField(blank=True)
    service_provider = models.CharField(max_length=255, blank=True)
    warranty_covered = models.BooleanField(default=False)
    next_maintenance_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-maintenance_date', '-created_at']
        indexes = [
            models.Index(fields=['asset', '-maintenance_date'], name='core_assetm_asset_i_9i0j1k_idx'),
            models.Index(fields=['maintenance_date'], name='core_assetm_mainten_2l3m4n_idx'),
            models.Index(fields=['next_maintenance_date'], name='core_assetm_next_ma_5o6p7q_idx'),
        ]
    
    def __str__(self):
        return f"{self.asset.name} - {self.maintenance_type} on {self.maintenance_date}"


class AssetInsurance(models.Model):
    """Model to track asset insurance"""
    PREMIUM_FREQUENCY_CHOICES = [
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('yearly', 'Yearly'),
    ]
    
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='insurances')
    insurance_provider = models.CharField(max_length=255)
    policy_number = models.CharField(max_length=255, blank=True)
    coverage_amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    premium_amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    premium_frequency = models.CharField(max_length=20, choices=PREMIUM_FREQUENCY_CHOICES, default='yearly')
    start_date = models.DateField()
    expiry_date = models.DateField()
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-expiry_date', '-created_at']
        indexes = [
            models.Index(fields=['asset', 'is_active'], name='core_asseti_asset_i_8r9s0t_idx'),
            models.Index(fields=['expiry_date'], name='core_asseti_expiry__1u2v3w_idx'),
            models.Index(fields=['is_active', 'expiry_date'], name='core_asseti_is_acti_4x5y6z_idx'),
        ]
    
    @property
    def is_expiring_soon(self):
        """Check if insurance is expiring soon (within 30 days)"""
        if not self.is_active:
            return False
        today = timezone.now().date()
        days_until_expiry = (self.expiry_date - today).days
        return 0 <= days_until_expiry <= 30
    
    def __str__(self):
        return f"{self.asset.name} - {self.insurance_provider} (expires: {self.expiry_date})"


class ProjectPhase(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    budget_allocation = models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=15, validators=[MinValueValidator(0)])
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    project = models.ForeignKey(on_delete=models.CASCADE, related_name='phases', to='core.project')

    class Meta:
        ordering = ['order', 'start_date']
        indexes = [
            models.Index(fields=['project', 'order'], name='core_projec_project_7g8h9i_idx'),
        ]


class ProjectExpense(models.Model):
    category = models.CharField(choices=[('direct', 'Direct Costs'), ('indirect', 'Indirect Costs'), ('operational', 'Operational Costs'), ('capital', 'Capital Expenditure'), ('other', 'Other')], default='direct', max_length=20)
    name = models.CharField(max_length=255)
    amount = models.DecimalField(decimal_places=2, max_digits=15, validators=[MinValueValidator(0)])
    currency = models.CharField(choices=[('USD', 'USD'), ('EUR', 'EUR'), ('SAR', 'SAR'), ('AED', 'AED'), ('EGP', 'EGP'), ('IQD', 'IQD')], default='USD', max_length=3)
    date = models.DateField()
    is_recurring = models.BooleanField(default=False)
    frequency = models.CharField(blank=True, choices=[('monthly', 'Monthly'), ('quarterly', 'Quarterly'), ('yearly', 'Yearly'), ('one_time', 'One Time')], max_length=20, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    phase = models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name='expenses', to='core.projectphase')
    project = models.ForeignKey(on_delete=models.CASCADE, related_name='expenses', to='core.project')
    cost_behavior = models.CharField(
        max_length=10, blank=True, choices=[('fixed', 'Fixed'), ('variable', 'Variable')],
    )

    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['project', '-date'], name='core_projec_project_0j1k2l_idx'),
            models.Index(fields=['phase', '-date'], name='core_projec_phase_i_3m4n5o_idx'),
        ]


class ProjectRevenue(models.Model):
    source = models.CharField(max_length=255)
    amount = models.DecimalField(decimal_places=2, max_digits=15, validators=[MinValueValidator(0)])
    currency = models.CharField(choices=[('USD', 'USD'), ('EUR', 'EUR'), ('SAR', 'SAR'), ('AED', 'AED'), ('EGP', 'EGP'), ('IQD', 'IQD')], default='USD', max_length=3)
    date = models.DateField()
    is_recurring = models.BooleanField(default=False)
    frequency = models.CharField(blank=True, choices=[('monthly', 'Monthly'), ('quarterly', 'Quarterly'), ('yearly', 'Yearly'), ('one_time', 'One Time')], max_length=20, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    phase = models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name='revenues', to='core.projectphase')
    project = models.ForeignKey(on_delete=models.CASCADE, related_name='revenues', to='core.project')

    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['project', '-date'], name='core_projec_project_6p7q8r_idx'),
            models.Index(fields=['phase', '-date'], name='core_projec_phase_i_9s0t1u_idx'),
        ]


class ProjectMilestone(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    target_date = models.DateField()
    completion_date = models.DateField(blank=True, null=True)
    status = models.CharField(choices=[('pending', 'Pending'), ('completed', 'Completed'), ('delayed', 'Delayed')], default='pending', max_length=20)
    financial_impact = models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=15)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    project = models.ForeignKey(on_delete=models.CASCADE, related_name='milestones', to='core.project')

    class Meta:
        ordering = ['order', 'target_date']
        indexes = [
            models.Index(fields=['project', 'status'], name='core_projec_project_2v3w4x_idx'),
            models.Index(fields=['project', 'target_date'], name='core_projec_project_5y6z7a_idx'),
        ]


class ProjectFeasibilityReport(models.Model):
    generated_at = models.DateTimeField(auto_now_add=True)
    npv = models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True)
    irr = models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)
    payback_period = models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)
    roi = models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)
    profitability_index = models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)
    break_even_point = models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True)
    ai_report = models.TextField(blank=True)
    risk_analysis = models.JSONField(blank=True, default=dict)
    recommendations = models.TextField(blank=True)
    raw_data = models.JSONField(blank=True, default=dict)
    updated_at = models.DateTimeField(auto_now=True)
    project = models.OneToOneField(on_delete=models.CASCADE, related_name='feasibility_report', to='core.project')

    class Meta:
        ordering = ['-generated_at']
