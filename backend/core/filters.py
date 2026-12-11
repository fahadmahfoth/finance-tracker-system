from django_filters import rest_framework as filters
from django.db.models import Q
from .models import Goal, IncomeEntry, ExpenseEntry, Project, ReportSnapshot, Budget, Invoice, Notification, Debt, DebtPayment, RecurringInvoice, Asset, AssetType


class GoalFilter(filters.FilterSet):
    """Filter for goals"""
    start_date_after = filters.DateFilter(field_name='start_date', lookup_expr='gte')
    start_date_before = filters.DateFilter(field_name='start_date', lookup_expr='lte')
    end_date_after = filters.DateFilter(field_name='end_date', lookup_expr='gte')
    end_date_before = filters.DateFilter(field_name='end_date', lookup_expr='lte')
    min_target = filters.NumberFilter(field_name='target_amount', lookup_expr='gte')
    max_target = filters.NumberFilter(field_name='target_amount', lookup_expr='lte')
    
    class Meta:
        model = Goal
        fields = ['status', 'category', 'start_date_after', 'start_date_before', 
                  'end_date_after', 'end_date_before', 'min_target', 'max_target']


class IncomeEntryFilter(filters.FilterSet):
    """Filter for income entries"""
    date_after = filters.DateFilter(field_name='date', lookup_expr='gte')
    date_before = filters.DateFilter(field_name='date', lookup_expr='lte')
    min_amount = filters.NumberFilter(field_name='amount', lookup_expr='gte')
    max_amount = filters.NumberFilter(field_name='amount', lookup_expr='lte')
    search = filters.CharFilter(field_name='notes', lookup_expr='icontains')
    
    class Meta:
        model = IncomeEntry
        fields = ['source', 'currency', 'project', 'date_after', 'date_before', 
                  'min_amount', 'max_amount', 'search']


class ExpenseEntryFilter(filters.FilterSet):
    """Filter for expense entries"""
    date_after = filters.DateFilter(field_name='date', lookup_expr='gte')
    date_before = filters.DateFilter(field_name='date', lookup_expr='lte')
    min_amount = filters.NumberFilter(field_name='amount', lookup_expr='gte')
    max_amount = filters.NumberFilter(field_name='amount', lookup_expr='lte')
    search = filters.CharFilter(field_name='notes', lookup_expr='icontains')
    
    class Meta:
        model = ExpenseEntry
        fields = ['category', 'currency', 'date_after', 'date_before', 
                  'min_amount', 'max_amount', 'search']


class ProjectFilter(filters.FilterSet):
    """Filter for projects"""
    start_date_after = filters.DateFilter(field_name='start_date', lookup_expr='gte')
    start_date_before = filters.DateFilter(field_name='start_date', lookup_expr='lte')
    min_budget = filters.NumberFilter(field_name='budget', lookup_expr='gte')
    max_budget = filters.NumberFilter(field_name='budget', lookup_expr='lte')
    search = filters.CharFilter(method='search_filter')
    
    def search_filter(self, queryset, name, value):
        return queryset.filter(
            Q(title__icontains=value) | Q(client_name__icontains=value)
        )
    
    class Meta:
        model = Project
        fields = ['status', 'start_date_after', 'start_date_before', 
                  'min_budget', 'max_budget', 'search']


class ReportSnapshotFilter(filters.FilterSet):
    """Filter for reports"""
    period_after = filters.DateFilter(field_name='period_start', lookup_expr='gte')
    period_before = filters.DateFilter(field_name='period_end', lookup_expr='lte')
    
    class Meta:
        model = ReportSnapshot
        fields = ['base_currency', 'period_after', 'period_before']


class BudgetFilter(filters.FilterSet):
    """Filter for budgets"""
    start_date_after = filters.DateFilter(field_name='start_date', lookup_expr='gte')
    start_date_before = filters.DateFilter(field_name='start_date', lookup_expr='lte')
    min_amount = filters.NumberFilter(field_name='amount', lookup_expr='gte')
    max_amount = filters.NumberFilter(field_name='amount', lookup_expr='lte')
    
    class Meta:
        model = Budget
        fields = ['period', 'currency', 'is_active', 'category',
                  'start_date_after', 'start_date_before', 'min_amount', 'max_amount']


class InvoiceFilter(filters.FilterSet):
    """Filter for invoices"""
    issue_date_after = filters.DateFilter(field_name='issue_date', lookup_expr='gte')
    issue_date_before = filters.DateFilter(field_name='issue_date', lookup_expr='lte')
    due_date_after = filters.DateFilter(field_name='due_date', lookup_expr='gte')
    due_date_before = filters.DateFilter(field_name='due_date', lookup_expr='lte')
    min_amount = filters.NumberFilter(field_name='amount', lookup_expr='gte')
    max_amount = filters.NumberFilter(field_name='amount', lookup_expr='lte')
    search = filters.CharFilter(method='search_filter')
    
    def search_filter(self, queryset, name, value):
        return queryset.filter(
            Q(invoice_number__icontains=value) | Q(client_name__icontains=value)
        )
    
    class Meta:
        model = Invoice
        fields = ['status', 'currency', 'issue_date_after', 'issue_date_before',
                  'due_date_after', 'due_date_before', 'min_amount', 'max_amount', 'search']


class NotificationFilter(filters.FilterSet):
    """Filter for notifications"""
    created_after = filters.DateFilter(field_name='created_at', lookup_expr='gte')
    created_before = filters.DateFilter(field_name='created_at', lookup_expr='lte')
    
    class Meta:
        model = Notification
        fields = ['type', 'is_read', 'related_model', 'created_after', 'created_before']


class DebtFilter(filters.FilterSet):
    """Filter for debts"""
    start_date_after = filters.DateFilter(field_name='start_date', lookup_expr='gte')
    start_date_before = filters.DateFilter(field_name='start_date', lookup_expr='lte')
    due_date_after = filters.DateFilter(field_name='due_date', lookup_expr='gte')
    due_date_before = filters.DateFilter(field_name='due_date', lookup_expr='lte')
    min_total = filters.NumberFilter(field_name='total_amount', lookup_expr='gte')
    max_total = filters.NumberFilter(field_name='total_amount', lookup_expr='lte')
    min_remaining = filters.NumberFilter(field_name='remaining_amount', lookup_expr='gte')
    max_remaining = filters.NumberFilter(field_name='remaining_amount', lookup_expr='lte')
    search = filters.CharFilter(field_name='name', lookup_expr='icontains')
    
    class Meta:
        model = Debt
        fields = ['debt_type', 'currency', 'payment_schedule', 'is_active',
                  'start_date_after', 'start_date_before', 'due_date_after', 'due_date_before',
                  'min_total', 'max_total', 'min_remaining', 'max_remaining', 'search']


class DebtPaymentFilter(filters.FilterSet):
    """Filter for debt payments"""
    payment_date_after = filters.DateFilter(field_name='payment_date', lookup_expr='gte')
    payment_date_before = filters.DateFilter(field_name='payment_date', lookup_expr='lte')
    min_amount = filters.NumberFilter(field_name='amount', lookup_expr='gte')
    max_amount = filters.NumberFilter(field_name='amount', lookup_expr='lte')
    search = filters.CharFilter(field_name='notes', lookup_expr='icontains')
    
    class Meta:
        model = DebtPayment
        fields = ['debt', 'payment_date_after', 'payment_date_before',
                  'min_amount', 'max_amount', 'search']


class RecurringInvoiceFilter(filters.FilterSet):
    """Filter for recurring invoices/subscriptions"""
    start_date_after = filters.DateFilter(field_name='start_date', lookup_expr='gte')
    start_date_before = filters.DateFilter(field_name='start_date', lookup_expr='lte')
    next_due_date_after = filters.DateFilter(field_name='next_due_date', lookup_expr='gte')
    next_due_date_before = filters.DateFilter(field_name='next_due_date', lookup_expr='lte')
    min_amount = filters.NumberFilter(field_name='amount', lookup_expr='gte')
    max_amount = filters.NumberFilter(field_name='amount', lookup_expr='lte')
    search = filters.CharFilter(field_name='name', lookup_expr='icontains')
    
    class Meta:
        model = RecurringInvoice
        fields = ['recurrence_type', 'status', 'is_active', 'currency', 'auto_create_expense',
                  'start_date_after', 'start_date_before',
                  'next_due_date_after', 'next_due_date_before',
                  'min_amount', 'max_amount', 'search']


class AssetFilter(filters.FilterSet):
    """Filter for assets"""
    purchase_date_after = filters.DateFilter(field_name='purchase_date', lookup_expr='gte')
    purchase_date_before = filters.DateFilter(field_name='purchase_date', lookup_expr='lte')
    min_value = filters.NumberFilter(field_name='current_value', lookup_expr='gte')
    max_value = filters.NumberFilter(field_name='current_value', lookup_expr='lte')
    min_purchase_price = filters.NumberFilter(field_name='purchase_price', lookup_expr='gte')
    max_purchase_price = filters.NumberFilter(field_name='purchase_price', lookup_expr='lte')
    has_linked_debt = filters.BooleanFilter(field_name='linked_debt', lookup_expr='isnull', exclude=True)
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = Asset
        fields = [
            'asset_type', 'status', 'currency',
            'purchase_date_after', 'purchase_date_before',
            'min_value', 'max_value', 'min_purchase_price', 'max_purchase_price',
            'has_linked_debt', 'search'
        ]
    
    def filter_search(self, queryset, name, value):
        """Search in name, description, location"""
        return queryset.filter(
            Q(name__icontains=value) |
            Q(description__icontains=value) |
            Q(location__icontains=value) |
            Q(serial_number__icontains=value)
        )

