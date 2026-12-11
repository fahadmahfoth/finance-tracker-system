from django.db.models import F
"""
Advanced export service for exporting data to Excel, CSV, and JSON formats
"""
import json
import csv
import io
from datetime import datetime, date
from decimal import Decimal
from typing import Dict, List, Optional, Any, Tuple
from django.contrib.auth.models import User
from django.db.models import QuerySet
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from core.models import (
    Goal, IncomeSource, IncomeEntry, ExpenseCategory, ExpenseEntry,
    Project, Budget, Invoice, ReportSnapshot, Debt, DebtPayment, RecurringInvoice,
    AssetType, Asset, AssetValueHistory, AssetDepreciation, AssetMaintenance, AssetInsurance
)


def _remove_timezone(dt):
    """Remove timezone info from datetime object for Excel compatibility"""
    if dt is None:
        return None
    if isinstance(dt, datetime):
        # If datetime is timezone-aware, convert to naive
        if dt.tzinfo is not None:
            return dt.replace(tzinfo=None)
        return dt
    return dt


class ExportService:
    """Service for exporting user data to various formats"""
    
    # Color scheme for Excel
    HEADER_FILL = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
    BORDER = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    @staticmethod
    def export_to_excel(
        user: User,
        include_goals: bool = True,
        include_income: bool = True,
        include_expenses: bool = True,
        include_budgets: bool = True,
        include_invoices: bool = True,
        include_projects: bool = True,
        include_reports: bool = False,
        include_debts: bool = True,
        include_subscriptions: bool = True,
        include_assets: bool = True,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None
    ) -> io.BytesIO:
        """
        Export user data to Excel format with multiple sheets
        
        Args:
            user: User instance
            include_*: Flags to include specific data types
            date_from: Optional start date filter
            date_to: Optional end date filter
            
        Returns:
            BytesIO buffer containing Excel file
            
        Raises:
            ValueError: If date range is invalid or no data selected
        """
        # Validate date range
        if date_from and date_to and date_from > date_to:
            raise ValueError("Start date cannot be after end date")
        
        # Validate at least one data type is selected
        if not any([include_goals, include_income, include_expenses, include_budgets, include_invoices, include_projects, include_reports, include_debts, include_subscriptions, include_assets]):
            raise ValueError("At least one data type must be selected for export")
        
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet
        
        # Add metadata
        wb.properties.creator = f"Finance Tracker - {user.username}"
        wb.properties.created = timezone.now()
        
        # Export Goals
        if include_goals:
            ExportService._export_goals_to_excel(wb, user, date_from, date_to)
        
        # Export Income
        if include_income:
            ExportService._export_income_to_excel(wb, user, date_from, date_to)
        
        # Export Expenses
        if include_expenses:
            ExportService._export_expenses_to_excel(wb, user, date_from, date_to)
        
        # Export Budgets
        if include_budgets:
            ExportService._export_budgets_to_excel(wb, user, date_from, date_to)
        
        # Export Invoices
        if include_invoices:
            ExportService._export_invoices_to_excel(wb, user, date_from, date_to)
        
        # Export Projects
        if include_projects:
            ExportService._export_projects_to_excel(wb, user)
        
        # Export Reports
        if include_reports:
            ExportService._export_reports_to_excel(wb, user, date_from, date_to)
        
        # Export Debts
        if include_debts:
            ExportService._export_debts_to_excel(wb, user, date_from, date_to)
        
        # Export Subscriptions
        if include_subscriptions:
            ExportService._export_subscriptions_to_excel(wb, user, date_from, date_to)
        
        # Export Assets
        if include_assets:
            ExportService._export_assets_to_excel(wb, user, date_from, date_to)
        
        # Save to BytesIO
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output
    
    @staticmethod
    def _export_goals_to_excel(wb: Workbook, user: User, date_from: Optional[date], date_to: Optional[date]):
        """Export goals to Excel sheet"""
        ws = wb.create_sheet("Goals")
        
        # Headers
        headers = ['ID', 'Title', 'Description', 'Target Amount', 'Current Amount', 
                  'Progress %', 'Start Date', 'End Date', 'Status', 'Category', 
                  'Days Remaining', 'Created At', 'Updated At', 'Currency']
        ws.append(headers)
        
        # Style header row
        for cell in ws[1]:
            cell.font = ExportService.HEADER_FONT
            cell.fill = ExportService.HEADER_FILL
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = ExportService.BORDER
        
        # Get data
        queryset = Goal.objects.filter(user=user)
        if date_from:
            queryset = queryset.filter(start_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(end_date__lte=date_to)
        
        # Add data rows
        for goal in queryset:
            row = [
                goal.id,
                goal.title,
                goal.description,
                float(goal.target_amount),
                float(goal.current_amount),
                goal.progress_percentage,
                goal.start_date,
                goal.end_date,
                goal.get_status_display(),
                goal.get_category_display(),
                goal.days_remaining,
                _remove_timezone(goal.created_at),
                _remove_timezone(goal.updated_at),
                goal.currency,
            ]
            ws.append(row)
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Freeze first row
        ws.freeze_panes = 'A2'
    
    @staticmethod
    def _export_income_to_excel(wb: Workbook, user: User, date_from: Optional[date], date_to: Optional[date]):
        """Export income sources and entries to Excel"""
        # Income Sources sheet
        ws_sources = wb.create_sheet("Income Sources")
        headers = ['ID', 'Name', 'Type', 'Currency', 'Created At', 'Updated At']
        ws_sources.append(headers)
        
        for cell in ws_sources[1]:
            cell.font = ExportService.HEADER_FONT
            cell.fill = ExportService.HEADER_FILL
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = ExportService.BORDER
        
        sources = IncomeSource.objects.filter(user=user)
        for source in sources:
            ws_sources.append([
                source.id, source.name, source.get_type_display(),
                source.currency, _remove_timezone(source.created_at), _remove_timezone(source.updated_at)
            ])
        
        # Income Entries sheet
        ws_entries = wb.create_sheet("Income Entries")
        headers = ['ID', 'Source ID', 'Source Name', 'Amount', 'Currency', 
                  'Date', 'Project ID', 'Project Name', 'Notes', 'Created At', 'Updated At']
        ws_entries.append(headers)
        
        for cell in ws_entries[1]:
            cell.font = ExportService.HEADER_FONT
            cell.fill = ExportService.HEADER_FILL
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = ExportService.BORDER
        
        entries = IncomeEntry.objects.filter(user=user).select_related('source', 'project')
        if date_from:
            entries = entries.filter(date__gte=date_from)
        if date_to:
            entries = entries.filter(date__lte=date_to)
        
        for entry in entries:
            ws_entries.append([
                entry.id,
                entry.source.id,
                entry.source.name,
                float(entry.amount),
                entry.currency,
                entry.date,
                entry.project.id if entry.project else None,
                entry.project.title if entry.project else None,
                entry.notes,
                _remove_timezone(entry.created_at),
                _remove_timezone(entry.updated_at)
            ])
        
        # Auto-adjust widths
        for ws in [ws_sources, ws_entries]:
            for column in ws.columns:
                max_length = 0
                column_letter = get_column_letter(column[0].column)
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
            
            ws.freeze_panes = 'A2'
    
    @staticmethod
    def _export_expenses_to_excel(wb: Workbook, user: User, date_from: Optional[date], date_to: Optional[date]):
        """Export expense categories and entries to Excel"""
        # Expense Categories sheet
        ws_categories = wb.create_sheet("Expense Categories")
        headers = ['ID', 'Name', 'Type', 'Monthly Limit', 'Created At', 'Updated At']
        ws_categories.append(headers)
        
        for cell in ws_categories[1]:
            cell.font = ExportService.HEADER_FONT
            cell.fill = ExportService.HEADER_FILL
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = ExportService.BORDER
        
        categories = ExpenseCategory.objects.filter(user=user)
        for category in categories:
            ws_categories.append([
                category.id, category.name, category.get_type_display(),
                float(category.monthly_limit) if category.monthly_limit else None,
                _remove_timezone(category.created_at), _remove_timezone(category.updated_at)
            ])
        
        # Expense Entries sheet
        ws_entries = wb.create_sheet("Expense Entries")
        headers = ['ID', 'Category ID', 'Category Name', 'Amount', 'Currency', 
                  'Date', 'Notes', 'Created At', 'Updated At']
        ws_entries.append(headers)
        
        for cell in ws_entries[1]:
            cell.font = ExportService.HEADER_FONT
            cell.fill = ExportService.HEADER_FILL
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = ExportService.BORDER
        
        entries = ExpenseEntry.objects.filter(user=user).select_related('category')
        if date_from:
            entries = entries.filter(date__gte=date_from)
        if date_to:
            entries = entries.filter(date__lte=date_to)
        
        for entry in entries:
            ws_entries.append([
                entry.id,
                entry.category.id,
                entry.category.name,
                float(entry.amount),
                entry.currency,
                entry.date,
                entry.notes,
                _remove_timezone(entry.created_at),
                _remove_timezone(entry.updated_at)
            ])
        
        # Auto-adjust widths
        for ws in [ws_categories, ws_entries]:
            for column in ws.columns:
                max_length = 0
                column_letter = get_column_letter(column[0].column)
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
            
            ws.freeze_panes = 'A2'
    
    @staticmethod
    def _export_budgets_to_excel(wb: Workbook, user: User, date_from: Optional[date], date_to: Optional[date]):
        """Export budgets to Excel"""
        ws = wb.create_sheet("Budgets")
        headers = ['ID', 'Name', 'Amount', 'Currency', 'Period', 'Start Date', 
                  'End Date', 'Spent Amount', 'Remaining Amount', 'Progress %', 
                  'Is Active', 'Category ID', 'Category Name', 'Created At', 'Updated At']
        ws.append(headers)
        
        for cell in ws[1]:
            cell.font = ExportService.HEADER_FONT
            cell.fill = ExportService.HEADER_FILL
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = ExportService.BORDER
        
        budgets = Budget.objects.filter(user=user).select_related('category')
        if date_from:
            budgets = budgets.filter(start_date__gte=date_from)
        if date_to:
            budgets = budgets.filter(end_date__lte=date_to)
        
        for budget in budgets:
            ws.append([
                budget.id,
                budget.name,
                float(budget.amount),
                budget.currency,
                budget.period,
                budget.start_date,
                budget.end_date,
                float(budget.spent_amount),
                float(budget.remaining_amount),
                budget.progress_percentage,
                budget.is_active,
                budget.category.id if budget.category else None,
                budget.category.name if budget.category else None,
                _remove_timezone(budget.created_at),
                _remove_timezone(budget.updated_at)
            ])
        
        # Auto-adjust widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        ws.freeze_panes = 'A2'
    
    @staticmethod
    def _export_invoices_to_excel(wb: Workbook, user: User, date_from: Optional[date], date_to: Optional[date]):
        """Export invoices to Excel"""
        ws = wb.create_sheet("Invoices")
        headers = ['ID', 'Invoice Number', 'Client Name', 'Client Email', 'Amount', 
                  'Currency', 'Tax %', 'Tax Amount', 'Discount %', 'Discount Amount', 
                  'Total Amount', 'Status', 'Issue Date', 'Due Date', 'Paid Date', 
                  'Project ID', 'Project Name', 'Notes', 'Created At', 'Updated At']
        ws.append(headers)
        
        for cell in ws[1]:
            cell.font = ExportService.HEADER_FONT
            cell.fill = ExportService.HEADER_FILL
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = ExportService.BORDER
        
        invoices = Invoice.objects.filter(user=user).select_related('project')
        if date_from:
            invoices = invoices.filter(issue_date__gte=date_from)
        if date_to:
            invoices = invoices.filter(issue_date__lte=date_to)
        
        for invoice in invoices:
            ws.append([
                invoice.id,
                invoice.invoice_number,
                invoice.client_name,
                invoice.client_email,
                float(invoice.amount),
                invoice.currency,
                float(invoice.tax_percentage) if invoice.tax_percentage else None,
                float(invoice.tax_amount) if invoice.tax_amount else None,
                float(invoice.discount_percentage) if invoice.discount_percentage else None,
                float(invoice.discount_amount) if invoice.discount_amount else None,
                float(invoice.total_amount),
                invoice.get_status_display(),
                invoice.issue_date,
                invoice.due_date,
                _remove_timezone(invoice.paid_date) if invoice.paid_date else None,
                invoice.project.id if invoice.project else None,
                invoice.project.title if invoice.project else None,
                invoice.notes,
                _remove_timezone(invoice.created_at),
                _remove_timezone(invoice.updated_at)
            ])
        
        # Auto-adjust widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        ws.freeze_panes = 'A2'
    
    @staticmethod
    def _export_projects_to_excel(wb: Workbook, user: User):
        """Export projects to Excel"""
        ws = wb.create_sheet("Projects")
        headers = ['ID', 'Client Name', 'Title', 'Budget', 'Cost Estimate', 
                  'Status', 'Start Date', 'End Date', 'Created At', 'Updated At']
        ws.append(headers)
        
        for cell in ws[1]:
            cell.font = ExportService.HEADER_FONT
            cell.fill = ExportService.HEADER_FILL
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = ExportService.BORDER
        
        projects = Project.objects.filter(user=user)
        for project in projects:
            ws.append([
                project.id,
                project.client_name,
                project.title,
                float(project.budget),
                float(project.cost_estimate),
                project.get_status_display(),
                project.start_date,
                project.end_date,
                _remove_timezone(project.created_at),
                _remove_timezone(project.updated_at)
            ])
        
        # Auto-adjust widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        ws.freeze_panes = 'A2'
    
    @staticmethod
    def _export_reports_to_excel(wb: Workbook, user: User, date_from: Optional[date], date_to: Optional[date]):
        """Export report snapshots to Excel"""
        ws = wb.create_sheet("Reports")
        headers = ['ID', 'Title', 'Period Start', 'Period End', 'Total Income', 
                  'Total Expense', 'Net Balance', 'Base Currency', 'Created At']
        ws.append(headers)
        
        for cell in ws[1]:
            cell.font = ExportService.HEADER_FONT
            cell.fill = ExportService.HEADER_FILL
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = ExportService.BORDER
        
        reports = ReportSnapshot.objects.filter(user=user)
        if date_from:
            reports = reports.filter(period_start__gte=date_from)
        if date_to:
            reports = reports.filter(period_end__lte=date_to)
        
        for report in reports:
            ws.append([
                report.id,
                report.title,
                report.period_start,
                report.period_end,
                float(report.total_income),
                float(report.total_expense),
                float(report.net_balance),
                report.base_currency or report.currency,
                _remove_timezone(report.created_at)
            ])
        
        # Auto-adjust widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        ws.freeze_panes = 'A2'
    
    @staticmethod
    def export_to_csv(
        user: User,
        include_goals: bool = True,
        include_income: bool = True,
        include_expenses: bool = True,
        include_budgets: bool = True,
        include_invoices: bool = True,
        include_projects: bool = True,
        include_reports: bool = False,
        include_debts: bool = True,
        include_subscriptions: bool = True,
        include_assets: bool = True,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        separate_files: bool = False
    ) -> Dict[str, io.StringIO]:
        """
        Export user data to CSV format
        
        Args:
            user: User instance
            include_*: Flags to include specific data types
            date_from: Optional start date filter
            date_to: Optional end date filter
            separate_files: If True, return separate CSV for each data type
            
        Returns:
            Dictionary mapping data type names to StringIO buffers
            
        Raises:
            ValueError: If date range is invalid or no data selected
        """
        # Validate date range
        if date_from and date_to and date_from > date_to:
            raise ValueError("Start date cannot be after end date")
        
        # Validate at least one data type is selected
        if not any([include_goals, include_income, include_expenses, include_budgets, include_invoices, include_projects, include_reports, include_debts, include_subscriptions, include_assets]):
            raise ValueError("At least one data type must be selected for export")
        result = {}
        
        if include_goals:
            result['goals'] = ExportService._export_goals_to_csv(user, date_from, date_to)
        
        if include_income:
            sources, entries = ExportService._export_income_to_csv(user, date_from, date_to)
            result['income_sources'] = sources
            result['income_entries'] = entries
        
        if include_expenses:
            categories, entries = ExportService._export_expenses_to_csv(user, date_from, date_to)
            result['expense_categories'] = categories
            result['expense_entries'] = entries
        
        if include_budgets:
            result['budgets'] = ExportService._export_budgets_to_csv(user, date_from, date_to)
        
        if include_invoices:
            result['invoices'] = ExportService._export_invoices_to_csv(user, date_from, date_to)
        
        if include_projects:
            result['projects'] = ExportService._export_projects_to_csv(user)
        
        if include_reports:
            result['reports'] = ExportService._export_reports_to_csv(user, date_from, date_to)
        
        if include_debts:
            debts, payments = ExportService._export_debts_to_csv(user, date_from, date_to)
            result['debts'] = debts
            result['debt_payments'] = payments
        
        if include_subscriptions:
            result['subscriptions'] = ExportService._export_subscriptions_to_csv(user, date_from, date_to)
        
        if include_assets:
            assets, value_history, maintenance, insurance = ExportService._export_assets_to_csv(user, date_from, date_to)
            result['assets'] = assets
            result['asset_value_history'] = value_history
            result['asset_maintenance'] = maintenance
            result['asset_insurance'] = insurance
        
        return result
    
    @staticmethod
    def _export_goals_to_csv(user: User, date_from: Optional[date], date_to: Optional[date]) -> io.StringIO:
        """Export goals to CSV"""
        output = io.StringIO()
        writer = csv.writer(output)
        
        writer.writerow(['ID', 'Title', 'Description', 'Target Amount', 'Current Amount', 
                        'Progress %', 'Start Date', 'End Date', 'Status', 'Category', 
                        'Days Remaining', 'Created At', 'Updated At'])
        
        queryset = Goal.objects.filter(user=user)
        if date_from:
            queryset = queryset.filter(start_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(end_date__lte=date_to)
        
        for goal in queryset:
            writer.writerow([
                goal.id, goal.title, goal.description,
                goal.target_amount, goal.current_amount,
                goal.progress_percentage, goal.start_date, goal.end_date,
                goal.get_status_display(), goal.get_category_display(),
                goal.days_remaining, goal.created_at, goal.updated_at
            ])
        
        output.seek(0)
        return output
    
    @staticmethod
    def _export_income_to_csv(user: User, date_from: Optional[date], date_to: Optional[date]) -> tuple:
        """Export income sources and entries to CSV"""
        # Sources
        sources_output = io.StringIO()
        writer = csv.writer(sources_output)
        writer.writerow(['ID', 'Name', 'Type', 'Currency', 'Created At', 'Updated At'])
        
        sources = IncomeSource.objects.filter(user=user)
        for source in sources:
            writer.writerow([
                source.id, source.name, source.get_type_display(),
                source.currency, source.created_at, source.updated_at
            ])
        sources_output.seek(0)
        
        # Entries
        entries_output = io.StringIO()
        writer = csv.writer(entries_output)
        writer.writerow(['ID', 'Source ID', 'Source Name', 'Amount', 'Currency', 
                        'Date', 'Project ID', 'Project Name', 'Notes', 'Created At', 'Updated At'])
        
        entries = IncomeEntry.objects.filter(user=user).select_related('source', 'project')
        if date_from:
            entries = entries.filter(date__gte=date_from)
        if date_to:
            entries = entries.filter(date__lte=date_to)
        
        for entry in entries:
            writer.writerow([
                entry.id, entry.source.id, entry.source.name,
                entry.amount, entry.currency, entry.date,
                entry.project.id if entry.project else None,
                entry.project.title if entry.project else None,
                entry.notes, entry.created_at, entry.updated_at
            ])
        entries_output.seek(0)
        
        return sources_output, entries_output
    
    @staticmethod
    def _export_expenses_to_csv(user: User, date_from: Optional[date], date_to: Optional[date]) -> tuple:
        """Export expense categories and entries to CSV"""
        # Categories
        categories_output = io.StringIO()
        writer = csv.writer(categories_output)
        writer.writerow(['ID', 'Name', 'Type', 'Monthly Limit', 'Created At', 'Updated At'])
        
        categories = ExpenseCategory.objects.filter(user=user)
        for category in categories:
            writer.writerow([
                category.id, category.name, category.get_type_display(),
                category.monthly_limit, category.created_at, category.updated_at
            ])
        categories_output.seek(0)
        
        # Entries
        entries_output = io.StringIO()
        writer = csv.writer(entries_output)
        writer.writerow(['ID', 'Category ID', 'Category Name', 'Amount', 'Currency', 
                        'Date', 'Notes', 'Created At', 'Updated At'])
        
        entries = ExpenseEntry.objects.filter(user=user).select_related('category')
        if date_from:
            entries = entries.filter(date__gte=date_from)
        if date_to:
            entries = entries.filter(date__lte=date_to)
        
        for entry in entries:
            writer.writerow([
                entry.id, entry.category.id, entry.category.name,
                entry.amount, entry.currency, entry.date,
                entry.notes, entry.created_at, entry.updated_at
            ])
        entries_output.seek(0)
        
        return categories_output, entries_output
    
    @staticmethod
    def _export_budgets_to_csv(user: User, date_from: Optional[date], date_to: Optional[date]) -> io.StringIO:
        """Export budgets to CSV"""
        output = io.StringIO()
        writer = csv.writer(output)
        
        writer.writerow(['ID', 'Name', 'Amount', 'Currency', 'Period', 'Start Date', 
                       'End Date', 'Spent Amount', 'Remaining Amount', 'Progress %', 
                       'Is Active', 'Category ID', 'Category Name', 'Created At', 'Updated At'])
        
        budgets = Budget.objects.filter(user=user).select_related('category')
        if date_from:
            budgets = budgets.filter(start_date__gte=date_from)
        if date_to:
            budgets = budgets.filter(end_date__lte=date_to)
        
        for budget in budgets:
            writer.writerow([
                budget.id, budget.name, budget.amount, budget.currency,
                budget.period, budget.start_date, budget.end_date,
                budget.spent_amount, budget.remaining_amount, budget.progress_percentage,
                budget.is_active, budget.category.id if budget.category else None,
                budget.category.name if budget.category else None,
                budget.created_at, budget.updated_at
            ])
        
        output.seek(0)
        return output
    
    @staticmethod
    def _export_invoices_to_csv(user: User, date_from: Optional[date], date_to: Optional[date]) -> io.StringIO:
        """Export invoices to CSV"""
        output = io.StringIO()
        writer = csv.writer(output)
        
        writer.writerow(['ID', 'Invoice Number', 'Client Name', 'Client Email', 'Amount', 
                        'Currency', 'Tax %', 'Tax Amount', 'Discount %', 'Discount Amount', 
                        'Total Amount', 'Status', 'Issue Date', 'Due Date', 'Paid Date', 
                        'Project ID', 'Project Name', 'Notes', 'Created At', 'Updated At'])
        
        invoices = Invoice.objects.filter(user=user).select_related('project')
        if date_from:
            invoices = invoices.filter(issue_date__gte=date_from)
        if date_to:
            invoices = invoices.filter(issue_date__lte=date_to)
        
        for invoice in invoices:
            writer.writerow([
                invoice.id, invoice.invoice_number, invoice.client_name, invoice.client_email,
                invoice.amount, invoice.currency, invoice.tax_percentage, invoice.tax_amount,
                invoice.discount_percentage, invoice.discount_amount, invoice.total_amount,
                invoice.get_status_display(), invoice.issue_date, invoice.due_date, invoice.paid_date,
                invoice.project.id if invoice.project else None,
                invoice.project.title if invoice.project else None,
                invoice.notes, invoice.created_at, invoice.updated_at
            ])
        
        output.seek(0)
        return output
    
    @staticmethod
    def _export_projects_to_csv(user: User) -> io.StringIO:
        """Export projects to CSV"""
        output = io.StringIO()
        writer = csv.writer(output)
        
        writer.writerow(['ID', 'Client Name', 'Title', 'Budget', 'Cost Estimate', 
                        'Status', 'Start Date', 'End Date', 'Created At', 'Updated At'])
        
        projects = Project.objects.filter(user=user)
        for project in projects:
            writer.writerow([
                project.id, project.client_name, project.title,
                project.budget, project.cost_estimate, project.get_status_display(),
                project.start_date, project.end_date, project.created_at, project.updated_at
            ])
        
        output.seek(0)
        return output
    
    @staticmethod
    def _export_reports_to_csv(user: User, date_from: Optional[date], date_to: Optional[date]) -> io.StringIO:
        """Export reports to CSV"""
        output = io.StringIO()
        writer = csv.writer(output)
        
        writer.writerow(['ID', 'Title', 'Period Start', 'Period End', 'Total Income', 
                        'Total Expense', 'Net Balance', 'Base Currency', 'Created At'])
        
        reports = ReportSnapshot.objects.filter(user=user)
        if date_from:
            reports = reports.filter(period_start__gte=date_from)
        if date_to:
            reports = reports.filter(period_end__lte=date_to)
        
        for report in reports:
            writer.writerow([
                report.id, report.title, report.period_start, report.period_end,
                report.total_income, report.total_expense, report.net_balance,
                report.base_currency or report.currency, report.created_at
            ])
        
        output.seek(0)
        return output
    
    @staticmethod
    def export_to_json(
        user: User,
        include_goals: bool = True,
        include_income: bool = True,
        include_expenses: bool = True,
        include_budgets: bool = True,
        include_invoices: bool = True,
        include_projects: bool = True,
        include_reports: bool = False,
        include_debts: bool = True,
        include_subscriptions: bool = True,
        include_assets: bool = True,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None
    ) -> Dict[str, Any]:
        """
        Export user data to JSON format
        
        Args:
            user: User instance
            include_*: Flags to include specific data types
            date_from: Optional start date filter
            date_to: Optional end date filter
            
        Returns:
            Dictionary containing all exported data
            
        Raises:
            ValueError: If date range is invalid or no data selected
        """
        # Validate date range
        if date_from and date_to and date_from > date_to:
            raise ValueError("Start date cannot be after end date")
        
        # Validate at least one data type is selected
        if not any([include_goals, include_income, include_expenses, include_budgets, include_invoices, include_projects, include_reports, include_debts, include_subscriptions, include_assets]):
            raise ValueError("At least one data type must be selected for export")
        data = {
            'exported_at': timezone.now().isoformat(),
            'user': {
                'username': user.username,
                'email': user.email
            }
        }
        
        if include_goals:
            queryset = Goal.objects.filter(user=user)
            if date_from:
                queryset = queryset.filter(start_date__gte=date_from)
            if date_to:
                queryset = queryset.filter(end_date__lte=date_to)
            data['goals'] = list(queryset.values())
        
        if include_income:
            sources = IncomeSource.objects.filter(user=user)
            data['income_sources'] = list(sources.values())
            
            entries = IncomeEntry.objects.filter(user=user).select_related('source', 'project')
            if date_from:
                entries = entries.filter(date__gte=date_from)
            if date_to:
                entries = entries.filter(date__lte=date_to)
            data['income_entries'] = list(entries.annotate(source_name=F('source__name')).values('id', 'source_id', 'source_name', 'amount', 'date', 
                                                         'currency', 'project_id', 'notes', 
                                                         'created_at', 'updated_at'))
        
        if include_expenses:
            categories = ExpenseCategory.objects.filter(user=user)
            data['expense_categories'] = list(categories.values())
            
            entries = ExpenseEntry.objects.filter(user=user).select_related('category')
            if date_from:
                entries = entries.filter(date__gte=date_from)
            if date_to:
                entries = entries.filter(date__lte=date_to)
            data['expense_entries'] = list(entries.annotate(category_name=F('category__name')).values('id', 'category_id', 'category_name', 'amount', 'date',
                                                          'currency', 'notes', 'created_at', 'updated_at'))
        
        if include_budgets:
            budgets = Budget.objects.filter(user=user).select_related('category')
            if date_from:
                budgets = budgets.filter(start_date__gte=date_from)
            if date_to:
                budgets = budgets.filter(end_date__lte=date_to)
            data['budgets'] = list(budgets.values('id', 'name', 'amount', 'currency', 'period',
                                                  'start_date', 'end_date', 'category_id',
                                                  'is_active', 'created_at', 'updated_at'))
        
        if include_invoices:
            invoices = Invoice.objects.filter(user=user).select_related('project')
            if date_from:
                invoices = invoices.filter(issue_date__gte=date_from)
            if date_to:
                invoices = invoices.filter(issue_date__lte=date_to)
            data['invoices'] = list(invoices.values())
        
        if include_projects:
            projects = Project.objects.filter(user=user)
            data['projects'] = list(projects.values())
        
        if include_reports:
            reports = ReportSnapshot.objects.filter(user=user)
            if date_from:
                reports = reports.filter(period_start__gte=date_from)
            if date_to:
                reports = reports.filter(period_end__lte=date_to)
            data['reports'] = list(reports.values())
        
        if include_debts:
            debts = Debt.objects.filter(user=user)
            if date_from:
                debts = debts.filter(start_date__gte=date_from)
            if date_to:
                debts = debts.filter(start_date__lte=date_to)
            data['debts'] = list(debts.values())
            
            payments = DebtPayment.objects.filter(debt__user=user)
            if date_from:
                payments = payments.filter(payment_date__gte=date_from)
            if date_to:
                payments = payments.filter(payment_date__lte=date_to)
            data['debt_payments'] = list(payments.values('id', 'debt_id', 'amount', 'payment_date', 'notes', 'created_at'))
        
        if include_subscriptions:
            subscriptions = RecurringInvoice.objects.filter(user=user).select_related('category', 'expense_category')
            if date_from:
                subscriptions = subscriptions.filter(start_date__gte=date_from)
            if date_to:
                subscriptions = subscriptions.filter(start_date__lte=date_to)
            data['subscriptions'] = list(subscriptions.values(
                'id', 'name', 'description', 'amount', 'currency', 'category_id',
                'recurrence_type', 'custom_days', 'start_date', 'end_date',
                'next_due_date', 'is_active', 'status', 'auto_create_expense',
                'expense_category_id', 'notify_days_before', 'provider_name',
                'provider_contact', 'notes', 'total_generated', 'last_generated_date',
                'created_at', 'updated_at'
            ))
        
        if include_assets:
            asset_types = AssetType.objects.filter(user=user)
            data['asset_types'] = list(asset_types.values())
            
            assets = Asset.objects.filter(user=user).select_related('asset_type', 'linked_debt')
            if date_from:
                assets = assets.filter(purchase_date__gte=date_from)
            if date_to:
                assets = assets.filter(purchase_date__lte=date_to)
            data['assets'] = list(assets.values(
                'id', 'name', 'description', 'asset_type_id', 'purchase_date', 'purchase_price',
                'currency', 'purchase_source', 'current_value', 'location', 'serial_number',
                'status', 'warranty_expiry', 'notes', 'linked_debt_id', 'total_maintenance_cost',
                'total_depreciation', 'created_at', 'updated_at'
            ))
            
            value_history = AssetValueHistory.objects.filter(asset__user=user).select_related('asset')
            if date_from:
                value_history = value_history.filter(value_date__gte=date_from)
            if date_to:
                value_history = value_history.filter(value_date__lte=date_to)
            data['asset_value_history'] = list(value_history.values())
            
            maintenance = AssetMaintenance.objects.filter(asset__user=user).select_related('asset')
            if date_from:
                maintenance = maintenance.filter(maintenance_date__gte=date_from)
            if date_to:
                maintenance = maintenance.filter(maintenance_date__lte=date_to)
            data['asset_maintenance'] = list(maintenance.values())
            
            insurance = AssetInsurance.objects.filter(asset__user=user).select_related('asset')
            if date_from:
                insurance = insurance.filter(start_date__gte=date_from)
            if date_to:
                insurance = insurance.filter(expiry_date__lte=date_to)
            data['asset_insurance'] = list(insurance.values())
        
        # Convert Decimal and date objects to strings
        def default_serializer(obj):
            if isinstance(obj, (Decimal, date, datetime)):
                return str(obj)
            raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
        
        return json.loads(json.dumps(data, default=default_serializer))
    
    @staticmethod
    def _export_debts_to_excel(wb: Workbook, user: User, date_from: Optional[date], date_to: Optional[date]):
        """Export debts to Excel sheet"""
        ws = wb.create_sheet("Debts")
        
        headers = ['ID', 'Name', 'Debt Type', 'Total Amount', 'Remaining Amount', 
                  'Monthly Payment', 'Due Date', 'Start Date', 'End Date', 
                  'Currency', 'Payment Schedule', 'Is Active', 'Notes', 
                  'Created At', 'Updated At']
        
        ws.append(headers)
        
        # Style header row
        for cell in ws[1]:
            cell.fill = ExportService.HEADER_FILL
            cell.font = ExportService.HEADER_FONT
            cell.border = ExportService.BORDER
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        debts = Debt.objects.filter(user=user)
        if date_from:
            debts = debts.filter(start_date__gte=date_from)
        if date_to:
            debts = debts.filter(start_date__lte=date_to)
        
        for debt in debts:
            ws.append([
                debt.id, debt.name, debt.debt_type, debt.total_amount, debt.remaining_amount,
                debt.monthly_payment, debt.due_date, debt.start_date, debt.end_date,
                debt.currency, debt.payment_schedule, debt.is_active, debt.notes,
                _remove_timezone(debt.created_at), _remove_timezone(debt.updated_at)
            ])
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        ws.freeze_panes = 'A2'
        
        # Export debt payments to separate sheet
        ws_payments = wb.create_sheet("Debt Payments")
        
        payment_headers = ['ID', 'Debt ID', 'Debt Name', 'Amount', 'Payment Date', 'Notes', 'Created At']
        ws_payments.append(payment_headers)
        
        # Style header row
        for cell in ws_payments[1]:
            cell.fill = ExportService.HEADER_FILL
            cell.font = ExportService.HEADER_FONT
            cell.border = ExportService.BORDER
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        payments = DebtPayment.objects.filter(debt__user=user).select_related('debt')
        if date_from:
            payments = payments.filter(payment_date__gte=date_from)
        if date_to:
            payments = payments.filter(payment_date__lte=date_to)
        
        for payment in payments:
            ws_payments.append([
                payment.id, payment.debt.id, payment.debt.name, payment.amount,
                payment.payment_date, payment.notes, _remove_timezone(payment.created_at)
            ])
        
        # Auto-adjust column widths
        for column in ws_payments.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws_payments.column_dimensions[column_letter].width = adjusted_width
        
        ws_payments.freeze_panes = 'A2'
    
    @staticmethod
    def _export_debts_to_csv(user: User, date_from: Optional[date], date_to: Optional[date]) -> Tuple[io.StringIO, io.StringIO]:
        """Export debts and payments to CSV"""
        debts_output = io.StringIO()
        debts_writer = csv.writer(debts_output)
        
        debts_writer.writerow(['ID', 'Name', 'Debt Type', 'Total Amount', 'Remaining Amount',
                              'Monthly Payment', 'Due Date', 'Start Date', 'End Date',
                              'Currency', 'Payment Schedule', 'Is Active', 'Notes',
                              'Created At', 'Updated At'])
        
        debts = Debt.objects.filter(user=user)
        if date_from:
            debts = debts.filter(start_date__gte=date_from)
        if date_to:
            debts = debts.filter(start_date__lte=date_to)
        
        for debt in debts:
            debts_writer.writerow([
                debt.id, debt.name, debt.debt_type, debt.total_amount, debt.remaining_amount,
                debt.monthly_payment, debt.due_date, debt.start_date, debt.end_date,
                debt.currency, debt.payment_schedule, debt.is_active, debt.notes,
                debt.created_at, debt.updated_at
            ])
        debts_output.seek(0)
        
        payments_output = io.StringIO()
        payments_writer = csv.writer(payments_output)
        
        payments_writer.writerow(['ID', 'Debt ID', 'Debt Name', 'Amount', 'Payment Date', 'Notes', 'Created At'])
        
        payments = DebtPayment.objects.filter(debt__user=user).select_related('debt')
        if date_from:
            payments = payments.filter(payment_date__gte=date_from)
        if date_to:
            payments = payments.filter(payment_date__lte=date_to)
        
        for payment in payments:
            payments_writer.writerow([
                payment.id, payment.debt.id, payment.debt.name, payment.amount,
                payment.payment_date, payment.notes, payment.created_at
            ])
        payments_output.seek(0)
        
        return debts_output, payments_output
    
    @staticmethod
    def _export_subscriptions_to_excel(wb: Workbook, user: User, date_from: Optional[date], date_to: Optional[date]):
        """Export recurring invoices/subscriptions to Excel sheet"""
        ws = wb.create_sheet("Subscriptions")
        
        headers = ['ID', 'Name', 'Description', 'Amount', 'Currency', 'Category',
                  'Recurrence Type', 'Custom Days', 'Start Date', 'End Date', 'Next Due Date',
                  'Is Active', 'Status', 'Auto Create Expense', 'Expense Category',
                  'Notify Days Before', 'Provider Name', 'Provider Contact', 'Notes',
                  'Total Generated', 'Last Generated Date', 'Created At', 'Updated At']
        
        ws.append(headers)
        
        # Style header row
        for cell in ws[1]:
            cell.fill = ExportService.HEADER_FILL
            cell.font = ExportService.HEADER_FONT
            cell.border = ExportService.BORDER
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        subscriptions = RecurringInvoice.objects.filter(user=user)
        if date_from:
            subscriptions = subscriptions.filter(start_date__gte=date_from)
        if date_to:
            subscriptions = subscriptions.filter(start_date__lte=date_to)
        
        for sub in subscriptions:
            ws.append([
                sub.id, sub.name, sub.description, sub.amount, sub.currency,
                sub.category.name if sub.category else '',
                sub.recurrence_type, sub.custom_days, sub.start_date, sub.end_date, sub.next_due_date,
                sub.is_active, sub.status, sub.auto_create_expense,
                sub.expense_category.name if sub.expense_category else '',
                str(sub.notify_days_before), sub.provider_name, sub.provider_contact, sub.notes,
                sub.total_generated, sub.last_generated_date,
                _remove_timezone(sub.created_at), _remove_timezone(sub.updated_at)
            ])
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        ws.freeze_panes = 'A2'
    
    @staticmethod
    def _export_subscriptions_to_csv(user: User, date_from: Optional[date], date_to: Optional[date]) -> str:
        """Export recurring invoices/subscriptions to CSV"""
        output = io.StringIO()
        writer = csv.writer(output)
        
        headers = ['ID', 'Name', 'Description', 'Amount', 'Currency', 'Category',
                  'Recurrence Type', 'Custom Days', 'Start Date', 'End Date', 'Next Due Date',
                  'Is Active', 'Status', 'Auto Create Expense', 'Expense Category',
                  'Notify Days Before', 'Provider Name', 'Provider Contact', 'Notes',
                  'Total Generated', 'Last Generated Date', 'Created At', 'Updated At']
        
        writer.writerow(headers)
        
        subscriptions = RecurringInvoice.objects.filter(user=user).select_related('category', 'expense_category')
        if date_from:
            subscriptions = subscriptions.filter(start_date__gte=date_from)
        if date_to:
            subscriptions = subscriptions.filter(start_date__lte=date_to)
        
        for sub in subscriptions:
            writer.writerow([
                sub.id, sub.name, sub.description, sub.amount, sub.currency,
                sub.category.name if sub.category else '',
                sub.recurrence_type, sub.custom_days, sub.start_date, sub.end_date, sub.next_due_date,
                sub.is_active, sub.status, sub.auto_create_expense,
                sub.expense_category.name if sub.expense_category else '',
                ','.join(map(str, sub.notify_days_before)) if isinstance(sub.notify_days_before, list) else str(sub.notify_days_before),
                sub.provider_name, sub.provider_contact, sub.notes,
                sub.total_generated, sub.last_generated_date,
                sub.created_at.isoformat() if sub.created_at else '',
                sub.updated_at.isoformat() if sub.updated_at else ''
            ])
        
        return output.getvalue()
    
    @staticmethod
    def _export_assets_to_excel(wb: Workbook, user: User, date_from: Optional[date], date_to: Optional[date]):
        """Export assets to Excel sheet"""
        ws = wb.create_sheet("Assets")
        
        headers = ['ID', 'Name', 'Description', 'Asset Type', 'Purchase Date', 'Purchase Price',
                  'Currency', 'Purchase Source', 'Current Value', 'Location', 'Serial Number',
                  'Status', 'Warranty Expiry', 'Linked Debt', 'Total Maintenance Cost',
                  'Total Depreciation', 'Created At', 'Updated At']
        
        ws.append(headers)
        
        # Style header row
        for cell in ws[1]:
            cell.fill = ExportService.HEADER_FILL
            cell.font = ExportService.HEADER_FONT
            cell.border = ExportService.BORDER
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        assets = Asset.objects.filter(user=user).select_related('asset_type', 'linked_debt')
        if date_from:
            assets = assets.filter(purchase_date__gte=date_from)
        if date_to:
            assets = assets.filter(purchase_date__lte=date_to)
        
        for asset in assets:
            ws.append([
                asset.id, asset.name, asset.description,
                asset.asset_type.name if asset.asset_type else '',
                asset.purchase_date, asset.purchase_price, asset.currency,
                asset.purchase_source, asset.current_value, asset.location,
                asset.serial_number, asset.status, asset.warranty_expiry,
                asset.linked_debt.name if asset.linked_debt else '',
                asset.total_maintenance_cost, asset.total_depreciation,
                _remove_timezone(asset.created_at), _remove_timezone(asset.updated_at)
            ])
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        ws.freeze_panes = 'A2'
    
    @staticmethod
    def _export_assets_to_csv(user: User, date_from: Optional[date], date_to: Optional[date]) -> Tuple[io.StringIO, io.StringIO, io.StringIO, io.StringIO]:
        """Export assets to CSV - returns (assets, value_history, maintenance, insurance)"""
        assets_output = io.StringIO()
        assets_writer = csv.writer(assets_output)
        
        assets_writer.writerow(['ID', 'Name', 'Description', 'Asset Type', 'Purchase Date', 'Purchase Price',
                               'Currency', 'Purchase Source', 'Current Value', 'Location', 'Serial Number',
                               'Status', 'Warranty Expiry', 'Linked Debt', 'Total Maintenance Cost',
                               'Total Depreciation', 'Created At', 'Updated At'])
        
        assets = Asset.objects.filter(user=user).select_related('asset_type', 'linked_debt')
        if date_from:
            assets = assets.filter(purchase_date__gte=date_from)
        if date_to:
            assets = assets.filter(purchase_date__lte=date_to)
        
        for asset in assets:
            assets_writer.writerow([
                asset.id, asset.name, asset.description,
                asset.asset_type.name if asset.asset_type else '',
                asset.purchase_date, asset.purchase_price, asset.currency,
                asset.purchase_source, asset.current_value, asset.location,
                asset.serial_number, asset.status, asset.warranty_expiry,
                asset.linked_debt.name if asset.linked_debt else '',
                asset.total_maintenance_cost, asset.total_depreciation,
                asset.created_at, asset.updated_at
            ])
        assets_output.seek(0)
        
        # Value history
        history_output = io.StringIO()
        history_writer = csv.writer(history_output)
        history_writer.writerow(['ID', 'Asset ID', 'Asset Name', 'Value Date', 'Value', 'Currency',
                               'Change Reason', 'Notes', 'Created At'])
        
        value_history = AssetValueHistory.objects.filter(asset__user=user).select_related('asset')
        if date_from:
            value_history = value_history.filter(value_date__gte=date_from)
        if date_to:
            value_history = value_history.filter(value_date__lte=date_to)
        
        for history in value_history:
            history_writer.writerow([
                history.id, history.asset.id, history.asset.name, history.value_date,
                history.value, history.currency, history.change_reason, history.notes,
                history.created_at
            ])
        history_output.seek(0)
        
        # Maintenance
        maintenance_output = io.StringIO()
        maintenance_writer = csv.writer(maintenance_output)
        maintenance_writer.writerow(['ID', 'Asset ID', 'Asset Name', 'Maintenance Date', 'Maintenance Type',
                                    'Cost', 'Currency', 'Description', 'Service Provider', 'Warranty Covered',
                                    'Next Maintenance Date', 'Created At', 'Updated At'])
        
        maintenance = AssetMaintenance.objects.filter(asset__user=user).select_related('asset')
        if date_from:
            maintenance = maintenance.filter(maintenance_date__gte=date_from)
        if date_to:
            maintenance = maintenance.filter(maintenance_date__lte=date_to)
        
        for maint in maintenance:
            maintenance_writer.writerow([
                maint.id, maint.asset.id, maint.asset.name, maint.maintenance_date,
                maint.maintenance_type, maint.cost, maint.currency, maint.description,
                maint.service_provider, maint.warranty_covered, maint.next_maintenance_date,
                maint.created_at, maint.updated_at
            ])
        maintenance_output.seek(0)
        
        # Insurance
        insurance_output = io.StringIO()
        insurance_writer = csv.writer(insurance_output)
        insurance_writer.writerow(['ID', 'Asset ID', 'Asset Name', 'Insurance Provider', 'Policy Number',
                                  'Coverage Amount', 'Premium Amount', 'Premium Frequency', 'Start Date',
                                  'Expiry Date', 'Is Active', 'Notes', 'Created At', 'Updated At'])
        
        insurance = AssetInsurance.objects.filter(asset__user=user).select_related('asset')
        if date_from:
            insurance = insurance.filter(start_date__gte=date_from)
        if date_to:
            insurance = insurance.filter(expiry_date__lte=date_to)
        
        for ins in insurance:
            insurance_writer.writerow([
                ins.id, ins.asset.id, ins.asset.name, ins.insurance_provider, ins.policy_number,
                ins.coverage_amount, ins.premium_amount, ins.premium_frequency, ins.start_date,
                ins.expiry_date, ins.is_active, ins.notes, ins.created_at, ins.updated_at
            ])
        insurance_output.seek(0)
        
        return assets_output, history_output, maintenance_output, insurance_output

