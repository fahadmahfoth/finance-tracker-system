from django.contrib import admin
from .models import (
    UserProfile, Goal, IncomeSource, IncomeEntry,
    ExpenseCategory, ExpenseEntry, Project, ReportSnapshot, AutoReportSettings,
    UserPreferences, CurrencyExchangeRate, ActivityLog, Notification, Budget, Invoice,
    UserBehaviorProfile, UserRecommendation, AdminReport, MLModel, Debt, DebtPayment,
    RecurringInvoice, AssetType, Asset, AssetValueHistory, AssetDepreciation,
    AssetMaintenance, AssetInsurance
)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'full_name', 'role', 'created_at']
    list_filter = ['role', 'created_at']
    search_fields = ['user__username', 'full_name']


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'target_amount', 'current_amount', 'status', 'category', 'end_date']
    list_filter = ['status', 'category', 'created_at']
    search_fields = ['title', 'user__username']


@admin.register(IncomeSource)
class IncomeSourceAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'type', 'currency']
    list_filter = ['type', 'currency']
    search_fields = ['name', 'user__username']


@admin.register(IncomeEntry)
class IncomeEntryAdmin(admin.ModelAdmin):
    list_display = ['source', 'user', 'amount', 'currency', 'date']
    list_filter = ['currency', 'date']
    search_fields = ['source__name', 'user__username']
    date_hierarchy = 'date'


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'type', 'monthly_limit']
    list_filter = ['type']
    search_fields = ['name', 'user__username']


@admin.register(ExpenseEntry)
class ExpenseEntryAdmin(admin.ModelAdmin):
    list_display = ['category', 'user', 'amount', 'currency', 'date']
    list_filter = ['currency', 'date']
    search_fields = ['category__name', 'user__username']
    date_hierarchy = 'date'


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['title', 'client_name', 'user', 'budget', 'status', 'start_date']
    list_filter = ['status', 'created_at']
    search_fields = ['title', 'client_name', 'user__username']


@admin.register(ReportSnapshot)
class ReportSnapshotAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'period_start', 'period_end', 'total_income', 'total_expense', 'net_balance', 'generated_at']
    list_filter = ['generated_at']
    search_fields = ['title', 'user__username']
    date_hierarchy = 'generated_at'


@admin.register(AutoReportSettings)
class AutoReportSettingsAdmin(admin.ModelAdmin):
    list_display = ['user', 'enabled', 'created_at', 'updated_at']
    list_filter = ['enabled']
    search_fields = ['user__username']


@admin.register(UserPreferences)
class UserPreferencesAdmin(admin.ModelAdmin):
    list_display = ['user', 'default_currency', 'timezone', 'date_format']
    list_filter = ['default_currency', 'timezone']
    search_fields = ['user__username']


@admin.register(CurrencyExchangeRate)
class CurrencyExchangeRateAdmin(admin.ModelAdmin):
    list_display = ['from_currency', 'to_currency', 'rate', 'date']
    list_filter = ['from_currency', 'to_currency', 'date']
    search_fields = ['from_currency', 'to_currency']


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'action', 'model_name', 'ip_address', 'created_at']
    list_filter = ['action', 'model_name', 'created_at']
    search_fields = ['user__username', 'description']
    date_hierarchy = 'created_at'


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'type', 'title', 'is_read', 'created_at']
    list_filter = ['type', 'is_read', 'created_at']
    search_fields = ['user__username', 'title', 'message']
    date_hierarchy = 'created_at'


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'amount', 'currency', 'period', 'is_active']
    list_filter = ['period', 'currency', 'is_active']
    search_fields = ['name', 'user__username']


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'client_name', 'amount', 'currency', 'status', 'issue_date', 'due_date']
    list_filter = ['status', 'currency', 'issue_date']
    search_fields = ['invoice_number', 'client_name', 'user__username']
    date_hierarchy = 'issue_date'


@admin.register(UserBehaviorProfile)
class UserBehaviorProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'financial_health_score', 'risk_level', 'avg_monthly_income', 'avg_monthly_expense', 'last_updated']
    list_filter = ['risk_level', 'activity_frequency', 'last_updated']
    search_fields = ['user__username']
    readonly_fields = ['last_updated', 'data_points_count', 'model_version']
    date_hierarchy = 'last_updated'


@admin.register(UserRecommendation)
class UserRecommendationAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'recommendation_type', 'priority', 'is_read', 'is_applied', 'created_at']
    list_filter = ['recommendation_type', 'priority', 'is_read', 'is_applied', 'created_at']
    search_fields = ['user__username', 'title', 'message']
    date_hierarchy = 'created_at'


@admin.register(AdminReport)
class AdminReportAdmin(admin.ModelAdmin):
    list_display = ['title', 'report_type', 'period_start', 'period_end', 'generated_at']
    list_filter = ['report_type', 'generated_at']
    search_fields = ['title', 'summary']
    date_hierarchy = 'generated_at'
    readonly_fields = ['generated_at']


@admin.register(MLModel)
class MLModelAdmin(admin.ModelAdmin):
    list_display = ['name', 'model_type', 'version', 'is_active', 'training_date', 'accuracy_score', 'training_samples']
    list_filter = ['model_type', 'is_active', 'training_date']
    search_fields = ['name', 'version']
    readonly_fields = ['training_date']
    date_hierarchy = 'training_date'


@admin.register(Debt)
class DebtAdmin(admin.ModelAdmin):
    """Admin for Debt model - Islamic system (no interest)"""
    list_display = ['name', 'user', 'debt_type', 'total_amount', 'remaining_amount', 'currency', 'is_active', 'start_date', 'due_date']
    list_filter = ['debt_type', 'currency', 'payment_schedule', 'is_active', 'start_date']
    search_fields = ['name', 'user__username', 'notes']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'start_date'
    fieldsets = (
        ('معلومات أساسية', {
            'fields': ('user', 'name', 'debt_type', 'currency')
        }),
        ('المبالغ', {
            'fields': ('total_amount', 'remaining_amount', 'monthly_payment')
        }),
        ('التواريخ', {
            'fields': ('start_date', 'end_date', 'due_date')
        }),
        ('جدول السداد', {
            'fields': ('payment_schedule',)
        }),
        ('حالة', {
            'fields': ('is_active',)
        }),
        ('ملاحظات', {
            'fields': ('notes',)
        }),
        ('معلومات إضافية', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(DebtPayment)
class DebtPaymentAdmin(admin.ModelAdmin):
    """Admin for DebtPayment model - Islamic system (no interest)"""
    list_display = ['debt', 'amount', 'payment_date', 'created_at']
    list_filter = ['payment_date', 'created_at']
    search_fields = ['debt__name', 'debt__user__username', 'notes']
    readonly_fields = ['created_at']
    date_hierarchy = 'payment_date'
    fieldsets = (
        ('معلومات الدفعة', {
            'fields': ('debt', 'amount', 'payment_date')
        }),
        ('ملاحظات', {
            'fields': ('notes',)
        }),
        ('معلومات إضافية', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )


@admin.register(RecurringInvoice)
class RecurringInvoiceAdmin(admin.ModelAdmin):
    """Admin for RecurringInvoice/Subscription model"""
    list_display = ['name', 'user', 'amount', 'currency', 'recurrence_type', 'next_due_date', 'status', 'is_active']
    list_filter = ['recurrence_type', 'status', 'is_active', 'currency', 'auto_create_expense']
    search_fields = ['name', 'description', 'provider_name', 'user__username', 'notes']
    readonly_fields = ['created_at', 'updated_at', 'total_generated', 'last_generated_date']
    date_hierarchy = 'next_due_date'
    fieldsets = (
        ('معلومات أساسية', {
            'fields': ('user', 'name', 'description', 'amount', 'currency', 'category')
        }),
        ('إعدادات التكرار', {
            'fields': ('recurrence_type', 'custom_days', 'start_date', 'end_date', 'next_due_date')
        }),
        ('الحالة', {
            'fields': ('is_active', 'status')
        }),
        ('ربط تلقائي بالنفقات', {
            'fields': ('auto_create_expense', 'expense_category')
        }),
        ('إعدادات الإشعارات', {
            'fields': ('notify_days_before',)
        }),
        ('معلومات المزود', {
            'fields': ('provider_name', 'provider_contact')
        }),
        ('ملاحظات', {
            'fields': ('notes',)
        }),
        ('إحصائيات', {
            'fields': ('total_generated', 'last_generated_date'),
            'classes': ('collapse',)
        }),
        ('معلومات إضافية', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['generate_invoices', 'pause_subscriptions', 'resume_subscriptions']
    
    def generate_invoices(self, request, queryset):
        """Generate invoices for selected subscriptions"""
        from core.services.recurring_invoice_service import generate_invoice_for_subscription, create_expense_from_subscription
        count = 0
        for subscription in queryset:
            if subscription.is_active and subscription.status == 'active':
                invoice = generate_invoice_for_subscription(subscription)
                if invoice and subscription.auto_create_expense:
                    create_expense_from_subscription(subscription, invoice)
                count += 1
        self.message_user(request, f'Generated {count} invoices')
    generate_invoices.short_description = 'Generate invoices for selected subscriptions'
    
    def pause_subscriptions(self, request, queryset):
        """Pause selected subscriptions"""
        count = queryset.update(status='paused', is_active=False)
        self.message_user(request, f'Paused {count} subscriptions')
    pause_subscriptions.short_description = 'Pause selected subscriptions'
    
    def resume_subscriptions(self, request, queryset):
        """Resume selected subscriptions"""
        from core.services.recurring_invoice_service import calculate_next_due_date
        from django.utils import timezone
        count = 0
        for subscription in queryset:
            if subscription.status == 'paused':
                subscription.status = 'active'
                subscription.is_active = True
                today = timezone.now().date()
                if subscription.next_due_date < today:
                    subscription.next_due_date = calculate_next_due_date(subscription) or subscription.start_date
                subscription.save()
                count += 1
        self.message_user(request, f'Resumed {count} subscriptions')
    resume_subscriptions.short_description = 'Resume selected subscriptions'


@admin.register(AssetType)
class AssetTypeAdmin(admin.ModelAdmin):
    """Admin for AssetType model"""
    list_display = ['name', 'user', 'depreciation_method', 'default_depreciation_rate', 'is_active', 'created_at']
    list_filter = ['depreciation_method', 'is_active', 'created_at']
    search_fields = ['name', 'description', 'user__username']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    """Admin for Asset model"""
    list_display = ['name', 'user', 'asset_type', 'purchase_price', 'current_value', 'currency', 'status', 'purchase_date']
    list_filter = ['status', 'currency', 'asset_type', 'purchase_date']
    search_fields = ['name', 'description', 'location', 'serial_number', 'user__username']
    readonly_fields = ['created_at', 'updated_at', 'total_maintenance_cost', 'total_depreciation']
    date_hierarchy = 'purchase_date'
    fieldsets = (
        ('معلومات أساسية', {
            'fields': ('user', 'name', 'description', 'asset_type')
        }),
        ('معلومات الشراء', {
            'fields': ('purchase_date', 'purchase_price', 'currency', 'purchase_source')
        }),
        ('القيمة الحالية', {
            'fields': ('current_value',)
        }),
        ('تفاصيل إضافية', {
            'fields': ('location', 'serial_number', 'status', 'warranty_expiry', 'notes')
        }),
        ('ربط بالديون', {
            'fields': ('linked_debt',)
        }),
        ('إحصائيات', {
            'fields': ('total_maintenance_cost', 'total_depreciation')
        }),
    )


@admin.register(AssetValueHistory)
class AssetValueHistoryAdmin(admin.ModelAdmin):
    """Admin for AssetValueHistory model"""
    list_display = ['asset', 'value_date', 'value', 'currency', 'change_reason', 'created_at']
    list_filter = ['change_reason', 'currency', 'value_date']
    search_fields = ['asset__name', 'notes']
    readonly_fields = ['created_at']
    date_hierarchy = 'value_date'


@admin.register(AssetDepreciation)
class AssetDepreciationAdmin(admin.ModelAdmin):
    """Admin for AssetDepreciation model"""
    list_display = ['asset', 'depreciation_date', 'depreciation_amount', 'remaining_value', 'method', 'created_at']
    list_filter = ['method', 'depreciation_date']
    search_fields = ['asset__name', 'notes']
    readonly_fields = ['created_at']
    date_hierarchy = 'depreciation_date'


@admin.register(AssetMaintenance)
class AssetMaintenanceAdmin(admin.ModelAdmin):
    """Admin for AssetMaintenance model"""
    list_display = ['asset', 'maintenance_date', 'maintenance_type', 'cost', 'currency', 'service_provider', 'warranty_covered']
    list_filter = ['maintenance_type', 'currency', 'warranty_covered', 'maintenance_date']
    search_fields = ['asset__name', 'description', 'service_provider']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'maintenance_date'


@admin.register(AssetInsurance)
class AssetInsuranceAdmin(admin.ModelAdmin):
    """Admin for AssetInsurance model"""
    list_display = ['asset', 'insurance_provider', 'policy_number', 'coverage_amount', 'premium_amount', 'premium_frequency', 'expiry_date', 'is_active']
    list_filter = ['is_active', 'premium_frequency', 'expiry_date']
    search_fields = ['asset__name', 'insurance_provider', 'policy_number', 'notes']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'expiry_date'
