from decimal import Decimal

from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    UserProfile, Goal, IncomeSource, IncomeEntry,
    ExpenseCategory, ExpenseEntry, Project, ProjectExpense, ProjectRevenue, ReportSnapshot,
    UserPreferences, CurrencyExchangeRate, Notification, Budget, Invoice,
    UserBehaviorProfile, UserRecommendation, AdminReport, Debt, DebtPayment,
    RecurringInvoice, AssetType, Asset, AssetValueHistory, AssetDepreciation,
    AssetMaintenance, AssetInsurance
)
from .validators import validate_date_range, validate_goal_dates, validate_target_amount


class UserSerializer(serializers.ModelSerializer):
    """User serializer"""
    profile = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'profile']
        read_only_fields = ['id']
    
    def get_profile(self, obj):
        if hasattr(obj, 'profile'):
            return UserProfileSerializer(obj.profile).data
        return None


class UserProfileSerializer(serializers.ModelSerializer):
    """User profile serializer"""
    class Meta:
        model = UserProfile
        fields = ['id', 'full_name', 'role', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class GoalSerializer(serializers.ModelSerializer):
    """Goal serializer"""
    progress_percentage = serializers.SerializerMethodField()
    days_remaining = serializers.ReadOnlyField()
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = Goal
        fields = [
            'id', 'user', 'title', 'description', 'target_amount',
            'current_amount', 'currency', 'start_date', 'end_date', 'status',
            'category', 'progress_percentage', 'days_remaining',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'currency']
    
    def get_progress_percentage(self, obj):
        """Convert progress_percentage to float safely"""
        progress = obj.progress_percentage
        if progress is None:
            return 0.0
        return round(float(progress), 2)
    
    def validate(self, data):
        start = data.get('start_date', getattr(self.instance, 'start_date', None))
        end = data.get('end_date', getattr(self.instance, 'end_date', None))
        if start and end:
            validate_goal_dates(start, end)
        target = data.get('target_amount')
        if target is not None:
            validate_target_amount(target)
        effective_target = data.get('target_amount', getattr(self.instance, 'target_amount', None))
        current = data.get('current_amount', getattr(self.instance, 'current_amount', None))
        status = data.get('status', getattr(self.instance, 'status', 'active'))
        if current is not None and effective_target is not None and current > effective_target and status != 'achieved':
            raise serializers.ValidationError({'current_amount': 'Mark the goal achieved to record progress above its target.'})
        return data


class IncomeSourceSerializer(serializers.ModelSerializer):
    """Income source serializer"""
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = IncomeSource
        fields = [
            'id', 'user', 'name', 'type', 'currency',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProjectSerializer(serializers.ModelSerializer):
    """Project serializer"""
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = Project
        fields = [
            'id', 'user', 'client_name', 'title', 'budget', 'currency', 'discount_rate', 'initial_investment',
            'cost_estimate', 'status', 'start_date', 'end_date',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


    def validate(self, data):
        start = data.get('start_date', getattr(self.instance, 'start_date', None))
        end = data.get('end_date', getattr(self.instance, 'end_date', None))
        if start and end and end < start:
            raise serializers.ValidationError({'end_date': 'End date precedes the start date.'})
        if 'discount_rate' in data and data['discount_rate'] <= -100:
            raise serializers.ValidationError({'discount_rate': 'Annual discount rate must exceed -100%.'})
        return data


class ProjectCashItemSerializer(serializers.ModelSerializer):
    def validate(self, data):
        project = self.context['project']
        date = data.get('date', getattr(self.instance, 'date', None))
        if date and ((project.start_date and date < project.start_date)
                     or (project.end_date and date > project.end_date)):
            raise serializers.ValidationError({'date': 'The cash flow is outside the project period.'})
        recurring = data.get('is_recurring', getattr(self.instance, 'is_recurring', False))
        frequency = data.get('frequency', getattr(self.instance, 'frequency', None))
        if recurring and frequency not in {'monthly', 'quarterly', 'yearly'}:
            raise serializers.ValidationError({'frequency': 'Select a recurrence for this cash flow.'})
        return data


class ProjectRevenueSerializer(ProjectCashItemSerializer):
    name = serializers.CharField(source='source', max_length=255)

    class Meta:
        model = ProjectRevenue
        fields = ['id', 'name', 'amount', 'currency', 'date', 'is_recurring', 'frequency', 'notes']


class ProjectExpenseSerializer(ProjectCashItemSerializer):
    class Meta:
        model = ProjectExpense
        fields = ['id', 'name', 'category', 'amount', 'currency', 'date', 'is_recurring',
                  'frequency', 'notes', 'cost_behavior']


class IncomeEntrySerializer(serializers.ModelSerializer):
    """Income entry serializer"""
    user = serializers.StringRelatedField(read_only=True)
    source = serializers.PrimaryKeyRelatedField(queryset=IncomeSource.objects.none())
    source_name = serializers.SerializerMethodField()
    project = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = IncomeEntry
        fields = [
            'id', 'user', 'source', 'source_name', 'amount', 'date', 'currency',
            'project', 'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request') if hasattr(self, 'context') else None
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            self.fields['source'].queryset = IncomeSource.objects.filter(user=request.user)

    def get_source_name(self, obj):
        return obj.source.name if obj.source else None


class ExpenseCategorySerializer(serializers.ModelSerializer):
    """Expense category serializer"""
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = ExpenseCategory
        fields = [
            'id', 'user', 'name', 'type', 'monthly_limit',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ExpenseEntrySerializer(serializers.ModelSerializer):
    """Expense entry serializer"""
    user = serializers.StringRelatedField(read_only=True)
    category = serializers.PrimaryKeyRelatedField(queryset=ExpenseCategory.objects.none())
    category_name = serializers.SerializerMethodField()

    class Meta:
        model = ExpenseEntry
        fields = [
            'id', 'user', 'category', 'category_name', 'amount', 'date', 'currency',
            'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request') if hasattr(self, 'context') else None
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            self.fields['category'].queryset = ExpenseCategory.objects.filter(user=request.user)

    def get_category_name(self, obj):
        return obj.category.name if obj.category else None


class ReportSnapshotSerializer(serializers.ModelSerializer):
    """Report snapshot serializer"""
    user = serializers.StringRelatedField(read_only=True)
    
    legacy_snapshot = serializers.SerializerMethodField()

    def get_legacy_snapshot(self, obj):
        return not bool(obj.snapshot_details)

    class Meta:
        model = ReportSnapshot
        fields = [
            'id', 'user', 'title', 'period_start', 'period_end',
            'total_income', 'total_expense', 'net_balance', 'base_currency',
            'goal_progress', 'generated_at', 'legacy_snapshot'
        ]
        read_only_fields = ['id', 'generated_at']


class UserPreferencesSerializer(serializers.ModelSerializer):
    """User preferences serializer"""
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = UserPreferences
        fields = [
            'id', 'user', 'default_currency', 'timezone',
            'date_format', 'number_format', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CurrencyExchangeRateSerializer(serializers.ModelSerializer):
    """Currency exchange rate serializer"""
    class Meta:
        model = CurrencyExchangeRate
        fields = [
            'id', 'from_currency', 'to_currency', 'rate',
            'date', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class NotificationSerializer(serializers.ModelSerializer):
    """Notification serializer"""
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = Notification
        fields = [
            'id', 'user', 'type', 'title', 'message',
            'is_read', 'related_model', 'related_id',
            'created_at', 'read_at'
        ]
        read_only_fields = ['id', 'created_at', 'read_at']


class BudgetSerializer(serializers.ModelSerializer):
    """Budget serializer"""
    user = serializers.StringRelatedField(read_only=True)
    category = serializers.StringRelatedField(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(source='category', queryset=ExpenseCategory.objects.all(), required=False, allow_null=True)
    spent_amount = serializers.SerializerMethodField()
    remaining_amount = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = Budget
        fields = [
            'id', 'user', 'category', 'category_id', 'name', 'amount', 'currency',
            'period', 'start_date', 'end_date', 'is_active',
            'spent_amount', 'remaining_amount', 'progress_percentage',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def to_internal_value(self, data):
        if 'category' in data and 'category_id' not in data:
            data = data.copy()
            data['category_id'] = data['category']
        return super().to_internal_value(data)

    def validate(self, data):
        request = self.context.get('request')
        category = data.get('category')
        if category and request and category.user_id != request.user.pk:
            raise serializers.ValidationError({'category_id': 'Category does not belong to the user.'})
        start = data.get('start_date', getattr(self.instance, 'start_date', None))
        end = data.get('end_date', getattr(self.instance, 'end_date', None))
        if start and end and end < start:
            raise serializers.ValidationError({'end_date': 'End date precedes start date.'})
        return data

    def get_spent_amount(self, obj):
        from .services.currency_exchange import ExchangeRateUnavailable

        try:
            return float(obj.spent_amount)
        except ExchangeRateUnavailable:
            return None

    def get_remaining_amount(self, obj):
        spent = self.get_spent_amount(obj)
        return None if spent is None else float(obj.amount - Decimal(str(spent)))

    def get_progress_percentage(self, obj):
        spent = self.get_spent_amount(obj)
        if spent is None:
            return None
        return float(Decimal(str(spent)) / obj.amount * 100) if obj.amount else 0.0


class InvoiceSerializer(serializers.ModelSerializer):
    """Invoice serializer"""
    user = serializers.StringRelatedField(read_only=True)
    project = serializers.StringRelatedField(read_only=True)
    subtotal = serializers.SerializerMethodField()
    tax_amount = serializers.SerializerMethodField()
    discount_amount = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()
    is_overdue = serializers.ReadOnlyField()
    
    class Meta:
        model = Invoice
        fields = [
            'id', 'user', 'project', 'invoice_number', 'client_name',
            'client_email', 'client_address', 'amount', 'currency',
            'tax_percentage', 'discount_percentage', 'status',
            'issue_date', 'due_date', 'paid_date', 'notes', 'items', 'subscription',
            'subtotal', 'tax_amount', 'discount_amount', 'total_amount',
            'is_overdue', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'subscription']
        extra_kwargs = {'amount': {'required': False}}
    
    def validate(self, data):
        from decimal import InvalidOperation

        issued = data.get('issue_date', getattr(self.instance, 'issue_date', None))
        due = data.get('due_date', getattr(self.instance, 'due_date', None))
        if issued and due and due < issued:
            raise serializers.ValidationError({'due_date': 'Due date precedes the issue date.'})
        discount = data.get('discount_percentage')
        if discount is not None and discount > 100:
            raise serializers.ValidationError({'discount_percentage': 'Discount must be at most 100%.'})
        items = data.get('items')
        if items is not None and not isinstance(items, list):
            raise serializers.ValidationError({'items': 'Provide a list of invoice items.'})
        if items:
            try:
                total = Decimal('0')
                for item in items:
                    quantity = Decimal(str(item['quantity']))
                    price = Decimal(str(item['price']))
                    if not quantity.is_finite() or not price.is_finite() or quantity <= 0 or price < 0:
                        raise ValueError
                    total += quantity * price
                amount_field = self.fields['amount']
                data['amount'] = amount_field.run_validation(str(total.quantize(Decimal('0.01'))))
            except (InvalidOperation, TypeError, KeyError, ValueError):
                raise serializers.ValidationError({'items': 'Each item needs a positive quantity and nonnegative price.'})
        elif self.instance and self.instance.items and 'items' not in data:
            if 'amount' in data and data['amount'] != self.instance.amount:
                raise serializers.ValidationError({'amount': 'Update invoice items to change their subtotal.'})
        elif self.instance is None and 'amount' not in data:
            raise serializers.ValidationError({'amount': 'Enter an amount or invoice items.'})
        return data

    def get_subtotal(self, obj):
        """Convert subtotal to float safely"""
        amount = obj.subtotal
        if amount is None:
            return 0.0
        return float(amount)
    
    def get_tax_amount(self, obj):
        """Convert tax_amount to float safely"""
        amount = obj.tax_amount
        if amount is None:
            return 0.0
        return float(amount)
    
    def get_discount_amount(self, obj):
        """Convert discount_amount to float safely"""
        amount = obj.discount_amount
        if amount is None:
            return 0.0
        return float(amount)
    
    def get_total_amount(self, obj):
        """Convert total_amount to float safely"""
        amount = obj.total_amount
        if amount is None:
            return 0.0
        return float(amount)


class UserBehaviorProfileSerializer(serializers.ModelSerializer):
    """User behavior profile serializer"""
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = UserBehaviorProfile
        fields = [
            'id', 'user', 'avg_monthly_income', 'avg_monthly_expense',
            'saving_rate', 'top_expense_categories', 'top_income_sources',
            'activity_frequency', 'goal_completion_rate', 'budget_adherence_rate',
            'financial_health_score', 'risk_level', 'last_updated',
            'data_points_count', 'model_version'
        ]
        read_only_fields = ['id', 'last_updated']


class UserRecommendationSerializer(serializers.ModelSerializer):
    """User recommendation serializer"""
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = UserRecommendation
        fields = [
            'id', 'user', 'title', 'message', 'recommendation_type',
            'priority', 'confidence_score', 'suggested_actions',
            'is_read', 'is_applied', 'user_feedback', 'created_at', 'expires_at'
        ]
        read_only_fields = ['id', 'created_at']


class AdminReportSerializer(serializers.ModelSerializer):
    """Admin report serializer"""
    
    class Meta:
        model = AdminReport
        fields = [
            'id', 'report_type', 'title', 'summary', 'key_metrics',
            'insights', 'recommendations', 'charts_data',
            'period_start', 'period_end', 'generated_at'
        ]
        read_only_fields = ['id', 'generated_at']


class DebtSerializer(serializers.ModelSerializer):
    """Debt serializer - Islamic system (no interest)"""
    user = serializers.StringRelatedField(read_only=True)
    months_remaining = serializers.SerializerMethodField()
    total_paid = serializers.SerializerMethodField()
    recorded_payments = serializers.SerializerMethodField()
    principal_paid = serializers.SerializerMethodField()
    next_payment_date = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    completion_percentage = serializers.SerializerMethodField()
    payments_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Debt
        fields = [
            'id', 'user', 'name', 'debt_type', 'total_amount', 'remaining_amount',
            'monthly_payment', 'due_date', 'start_date', 'end_date', 'planned_end_date', 'currency',
            'payment_schedule', 'notes', 'is_active', 'months_remaining',
            'total_paid', 'principal_paid', 'recorded_payments', 'next_payment_date', 'is_overdue',
            'completion_percentage', 'payments_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_months_remaining(self, obj):
        """Convert months_remaining to int or None"""
        months = obj.months_remaining
        return int(months) if months is not None else None
    
    def get_total_paid(self, obj):
        return float(obj.principal_paid)

    def get_recorded_payments(self, obj):
        return float(obj.total_paid)

    def get_principal_paid(self, obj):
        """Convert principal_paid to float safely (same as total_paid in Islamic system)"""
        amount = obj.principal_paid
        if amount is None:
            return 0.0
        return float(amount)
    
    def get_next_payment_date(self, obj):
        """Get next payment date"""
        date = obj.next_payment_date
        return date.isoformat() if date else None
    
    def get_is_overdue(self, obj):
        """Get overdue status"""
        return obj.is_overdue
    
    def get_completion_percentage(self, obj):
        """Convert completion_percentage to float safely"""
        progress = obj.completion_percentage
        if progress is None:
            return 0.0
        return float(progress)
    
    def get_payments_count(self, obj):
        """Get count of payments"""
        return obj.payments.count()
    
    def validate(self, data):
        total = data.get('total_amount', getattr(self.instance, 'total_amount', None))
        remaining = data.get('remaining_amount', getattr(self.instance, 'remaining_amount', total))
        if total is not None and remaining is not None and remaining > total:
            raise serializers.ValidationError({'remaining_amount': 'Remaining balance exceeds the principal.'})

        start = data.get('start_date', getattr(self.instance, 'start_date', None))
        end = data.get('end_date', getattr(self.instance, 'end_date', None))
        if start and end and end < start:
            raise serializers.ValidationError({'end_date': 'End date precedes start date.'})
        if (self.instance and data.get('currency', self.instance.currency) != self.instance.currency
                and self.instance.payments.exists()):
            raise serializers.ValidationError({'currency': 'A debt with recorded payments keeps its currency.'})
        return data

    def update(self, instance, validated_data):
        remaining = validated_data.get('remaining_amount')
        if remaining is not None and remaining != instance.remaining_amount:
            validated_data['opening_balance'] = remaining + instance.total_paid
        if instance.is_active and 'end_date' in validated_data:
            validated_data['planned_end_date'] = validated_data['end_date']
        return super().update(instance, validated_data)


class DebtPaymentSerializer(serializers.ModelSerializer):
    """Debt payment serializer - Islamic system (no interest)"""
    debt_name = serializers.CharField(source='debt.name', read_only=True)
    debt_currency = serializers.CharField(source='debt.currency', read_only=True)
    debt_remaining = serializers.DecimalField(source='debt.remaining_amount', read_only=True, max_digits=15, decimal_places=2)
    
    class Meta:
        model = DebtPayment
        fields = [
            'id', 'debt', 'debt_name', 'debt_currency', 'debt_remaining',
            'amount', 'payment_date', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def validate(self, data):
        debt = data.get('debt', getattr(self.instance, 'debt', None))
        amount = data.get('amount', getattr(self.instance, 'amount', None))
        request = self.context.get('request')
        if debt and request and debt.user_id != request.user.pk:
            raise serializers.ValidationError({'debt': 'Debt does not belong to the user.'})

        if debt and amount is not None:
            existing = self.instance.amount if self.instance and self.instance.debt_id == debt.pk else 0
            if amount > debt.remaining_amount + existing:
                raise serializers.ValidationError({'amount': 'Payment exceeds the remaining balance.'})
        return data


class RecurringInvoiceSerializer(serializers.ModelSerializer):
    """Recurring Invoice/Subscription serializer"""
    user = serializers.StringRelatedField(read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_id = serializers.IntegerField(source='category.id', read_only=True, allow_null=True)
    expense_category_name = serializers.CharField(source='expense_category.name', read_only=True)
    expense_category_id = serializers.IntegerField(source='expense_category.id', read_only=True, allow_null=True)
    
    # Read-only properties
    is_due_soon = serializers.SerializerMethodField()
    days_until_due = serializers.SerializerMethodField()
    total_paid = serializers.SerializerMethodField()
    remaining_occurrences = serializers.SerializerMethodField()
    
    class Meta:
        model = RecurringInvoice
        fields = [
            'id', 'user', 'name', 'description', 'amount', 'currency',
            'category', 'category_id', 'category_name',
            'recurrence_type', 'custom_days',
            'start_date', 'end_date', 'next_due_date',
            'is_active', 'status',
            'auto_create_expense', 'expense_category', 'expense_category_id', 'expense_category_name',
            'notify_days_before',
            'provider_name', 'provider_contact', 'notes',
            'total_generated', 'last_generated_date',
            'is_due_soon', 'days_until_due', 'total_paid', 'remaining_occurrences',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'total_generated', 'last_generated_date']
    
    def get_is_due_soon(self, obj):
        """Get is_due_soon property"""
        return obj.is_due_soon
    
    def get_days_until_due(self, obj):
        """Get days_until_due property"""
        return obj.days_until_due
    
    def get_total_paid(self, obj):
        """Get total_paid property"""
        amount = obj.total_paid
        if amount is None:
            return 0.0
        return float(amount)
    
    def get_remaining_occurrences(self, obj):
        """Get remaining_occurrences property"""
        return obj.remaining_occurrences
    
    def validate(self, data):
        """Validate recurring invoice data"""
        start_date = data.get('start_date', getattr(self.instance, 'start_date', None))
        end_date = data.get('end_date', getattr(self.instance, 'end_date', None))
        next_due_date = data.get('next_due_date', getattr(self.instance, 'next_due_date', start_date))
        
        if start_date and end_date:
            if end_date < start_date:
                raise serializers.ValidationError({
                    'end_date': 'تاريخ النهاية لا يمكن أن يكون قبل تاريخ البداية'
                })
        
        if start_date and next_due_date:
            if next_due_date < start_date:
                raise serializers.ValidationError({
                    'next_due_date': 'تاريخ الاستحقاق التالي لا يمكن أن يكون قبل تاريخ البداية'
                })
        
        recurrence_type = data.get('recurrence_type', getattr(self.instance, 'recurrence_type', 'monthly'))
        custom_days = data.get('custom_days', getattr(self.instance, 'custom_days', None))
        
        if recurrence_type == 'custom' and not custom_days:
            raise serializers.ValidationError({
                'custom_days': 'يجب تحديد عدد الأيام عند اختيار نوع التكرار المخصص'
            })
        
        if recurrence_type != 'custom' and custom_days:
            raise serializers.ValidationError({
                'custom_days': 'عدد الأيام المخصصة يجب أن يكون فارغاً إلا عند اختيار نوع التكرار المخصص'
            })
        
        request = self.context.get('request')
        for field in ('category', 'expense_category'):
            category = data.get(field)
            if category and request and category.user_id != request.user.pk:
                raise serializers.ValidationError({field: 'Category does not belong to the user.'})
        return data

    def update(self, instance, validated_data):
        if 'next_due_date' in validated_data and validated_data['next_due_date'] != instance.next_due_date:
            validated_data['anchor_day'] = validated_data['next_due_date'].day
        return super().update(instance, validated_data)


class AssetTypeSerializer(serializers.ModelSerializer):
    """Asset type serializer"""
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = AssetType
        fields = [
            'id', 'user', 'name', 'description', 'depreciation_method',
            'default_depreciation_rate', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class AssetSerializer(serializers.ModelSerializer):
    """Asset serializer"""
    user = serializers.StringRelatedField(read_only=True)
    asset_type_name = serializers.CharField(source='asset_type.name', read_only=True, allow_null=True)
    linked_debt_name = serializers.CharField(source='linked_debt.name', read_only=True, allow_null=True)
    
    # Read-only properties
    net_value = serializers.SerializerMethodField()
    appreciation_rate = serializers.SerializerMethodField()
    total_return = serializers.SerializerMethodField()
    
    class Meta:
        model = Asset
        fields = [
            'id', 'user', 'name', 'description', 'asset_type', 'asset_type_name',
            'purchase_date', 'purchase_price', 'currency', 'purchase_source',
            'current_value', 'location', 'serial_number', 'status',
            'warranty_expiry', 'notes', 'linked_debt', 'linked_debt_name',
            'total_maintenance_cost', 'total_depreciation',
            'net_value', 'appreciation_rate', 'total_return',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'total_maintenance_cost', 'total_depreciation', 'created_at', 'updated_at']
    
    def get_net_value(self, obj):
        from .services.currency_exchange import ExchangeRateUnavailable

        try:
            return float(obj.net_value)
        except ExchangeRateUnavailable:
            return None

    def get_appreciation_rate(self, obj):
        """Get appreciation rate property"""
        return float(obj.appreciation_rate)
    
    def get_total_return(self, obj):
        """Get total return property"""
        return float(obj.total_return)
    
    def validate(self, data):
        """Validate asset data"""
        request = self.context.get('request')
        for field in ('linked_debt', 'asset_type'):
            reference = data.get(field)
            if reference is not None and request and reference.user_id != request.user.pk:
                raise serializers.ValidationError({field: 'Related record does not belong to the user.'})
        purchase_date = data.get('purchase_date')
        warranty_expiry = data.get('warranty_expiry')
        purchase_price = data.get('purchase_price')
        current_value = data.get('current_value')
        
        if purchase_date and warranty_expiry:
            if warranty_expiry < purchase_date:
                raise serializers.ValidationError({
                    'warranty_expiry': 'تاريخ انتهاء الضمان لا يمكن أن يكون قبل تاريخ الشراء'
                })
        
        if purchase_price and current_value:
            if purchase_price < 0 or current_value < 0:
                raise serializers.ValidationError({
                    'purchase_price': 'السعر والقيمة يجب أن يكونا أكبر من أو يساوي الصفر',
                    'current_value': 'السعر والقيمة يجب أن يكونا أكبر من أو يساوي الصفر'
                })
        
        return data


class AssetValueHistorySerializer(serializers.ModelSerializer):
    """Asset value history serializer"""
    asset_name = serializers.CharField(source='asset.name', read_only=True)
    
    class Meta:
        model = AssetValueHistory
        fields = [
            'id', 'asset', 'asset_name', 'value_date', 'value', 'currency',
            'change_reason', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def validate(self, data):
        """Validate value history data"""
        value_date = data.get('value_date')
        asset = data.get('asset')
        
        if asset and value_date:
            if value_date < asset.purchase_date:
                raise serializers.ValidationError({
                    'value_date': 'تاريخ القيمة لا يمكن أن يكون قبل تاريخ الشراء'
                })
        
        asset = data.get('asset', getattr(self.instance, 'asset', None))
        currency = data.get('currency', getattr(self.instance, 'currency', None))
        if asset and currency and currency != asset.currency:
            raise serializers.ValidationError({'currency': 'History currency must match the asset currency.'})
        return data


class AssetDepreciationSerializer(serializers.ModelSerializer):
    """Asset depreciation serializer"""
    asset_name = serializers.CharField(source='asset.name', read_only=True)
    
    class Meta:
        model = AssetDepreciation
        fields = [
            'id', 'asset', 'asset_name', 'depreciation_date', 'depreciation_amount',
            'remaining_value', 'method', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def validate(self, data):
        """Validate depreciation data"""
        depreciation_date = data.get('depreciation_date')
        asset = data.get('asset')
        
        if asset and depreciation_date:
            if depreciation_date < asset.purchase_date:
                raise serializers.ValidationError({
                    'depreciation_date': 'تاريخ الإهلاك لا يمكن أن يكون قبل تاريخ الشراء'
                })
        
        return data


class AssetMaintenanceSerializer(serializers.ModelSerializer):
    """Asset maintenance serializer"""
    asset_name = serializers.CharField(source='asset.name', read_only=True)
    
    class Meta:
        model = AssetMaintenance
        fields = [
            'id', 'asset', 'asset_name', 'maintenance_date', 'maintenance_type',
            'cost', 'currency', 'description', 'service_provider',
            'warranty_covered', 'next_maintenance_date', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate(self, data):
        """Validate maintenance data"""
        maintenance_date = data.get('maintenance_date')
        next_maintenance_date = data.get('next_maintenance_date')
        asset = data.get('asset')
        
        if asset and maintenance_date:
            if maintenance_date < asset.purchase_date:
                raise serializers.ValidationError({
                    'maintenance_date': 'تاريخ الصيانة لا يمكن أن يكون قبل تاريخ الشراء'
                })
        
        if maintenance_date and next_maintenance_date:
            if next_maintenance_date < maintenance_date:
                raise serializers.ValidationError({
                    'next_maintenance_date': 'تاريخ الصيانة القادمة لا يمكن أن يكون قبل تاريخ الصيانة الحالية'
                })
        
        return data


class AssetInsuranceSerializer(serializers.ModelSerializer):
    """Asset insurance serializer"""
    asset_name = serializers.CharField(source='asset.name', read_only=True)
    is_expiring_soon = serializers.SerializerMethodField()
    
    class Meta:
        model = AssetInsurance
        fields = [
            'id', 'asset', 'asset_name', 'insurance_provider', 'policy_number',
            'coverage_amount', 'premium_amount', 'premium_frequency',
            'start_date', 'expiry_date', 'is_active', 'is_expiring_soon',
            'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_is_expiring_soon(self, obj):
        """Get is_expiring_soon property"""
        return obj.is_expiring_soon
    
    def validate(self, data):
        """Validate insurance data"""
        start_date = data.get('start_date')
        expiry_date = data.get('expiry_date')
        asset = data.get('asset')
        
        if start_date and expiry_date:
            if expiry_date < start_date:
                raise serializers.ValidationError({
                    'expiry_date': 'تاريخ الانتهاء لا يمكن أن يكون قبل تاريخ البدء'
                })
        
        if asset and start_date:
            if start_date < asset.purchase_date:
                raise serializers.ValidationError({
                    'start_date': 'تاريخ بدء التأمين لا يمكن أن يكون قبل تاريخ الشراء'
                })
        
        return data

