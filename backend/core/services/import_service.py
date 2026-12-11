"""
Advanced import service for importing data from Excel, CSV, and JSON formats
"""
import json
import csv
import io
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Optional, Any, Tuple
from django.contrib.auth.models import User
from core.models import UserPreferences
from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook

from core.models import (
    Goal, IncomeSource, IncomeEntry, ExpenseCategory, ExpenseEntry,
    Project, Budget, Invoice, ReportSnapshot, Debt, DebtPayment, RecurringInvoice,
    AssetType, Asset, AssetValueHistory, AssetDepreciation, AssetMaintenance, AssetInsurance
)


class ImportService:
    """Service for importing user data from various formats"""
    
    @staticmethod
    def import_from_excel(
        user: User,
        file_content: bytes,
        merge_strategy: str = 'smart'
    ) -> Dict[str, Any]:
        """
        Import data from Excel file
        
        Args:
            user: User instance
            file_content: Excel file content as bytes
            merge_strategy: 'smart' (update existing, add new), 'replace' (replace all), 'add' (add only)
            
        Returns:
            Dictionary with import results (added, updated, errors)
        """
        result = {
            'added': {},
            'updated': {},
            'errors': []
        }
        
        try:
            # Validate file content is not empty
            if not file_content or len(file_content) == 0:
                return {
                    'added': {},
                    'updated': {},
                    'errors': ['File is empty or corrupted']
                }
            
            # Try to load workbook
            try:
                wb = load_workbook(io.BytesIO(file_content), data_only=True)
            except Exception as e:
                return {
                    'added': {},
                    'updated': {},
                    'errors': [f'Invalid Excel file format: {str(e)}']
                }
            
            # Validate workbook has at least one sheet
            if not wb.sheetnames:
                return {
                    'added': {},
                    'updated': {},
                    'errors': ['Excel file contains no sheets']
                }
            
            with transaction.atomic():
                # Import Goals
                if 'Goals' in wb.sheetnames:
                    added, updated, errors = ImportService._import_goals_from_excel(
                        user, wb['Goals'], merge_strategy
                    )
                    result['added']['goals'] = added
                    result['updated']['goals'] = updated
                    result['errors'].extend(errors)
                
                # Import Income Sources
                if 'Income Sources' in wb.sheetnames:
                    added, updated, errors = ImportService._import_income_sources_from_excel(
                        user, wb['Income Sources'], merge_strategy
                    )
                    result['added']['income_sources'] = added
                    result['updated']['income_sources'] = updated
                    result['errors'].extend(errors)
                
                # Import Income Entries
                if 'Income Entries' in wb.sheetnames:
                    added, updated, errors = ImportService._import_income_entries_from_excel(
                        user, wb['Income Entries'], merge_strategy
                    )
                    result['added']['income_entries'] = added
                    result['updated']['income_entries'] = updated
                    result['errors'].extend(errors)
                
                # Import Expense Categories
                if 'Expense Categories' in wb.sheetnames:
                    added, updated, errors = ImportService._import_expense_categories_from_excel(
                        user, wb['Expense Categories'], merge_strategy
                    )
                    result['added']['expense_categories'] = added
                    result['updated']['expense_categories'] = updated
                    result['errors'].extend(errors)
                
                # Import Expense Entries
                if 'Expense Entries' in wb.sheetnames:
                    added, updated, errors = ImportService._import_expense_entries_from_excel(
                        user, wb['Expense Entries'], merge_strategy
                    )
                    result['added']['expense_entries'] = added
                    result['updated']['expense_entries'] = updated
                    result['errors'].extend(errors)
                
                # Import Budgets
                if 'Budgets' in wb.sheetnames:
                    added, updated, errors = ImportService._import_budgets_from_excel(
                        user, wb['Budgets'], merge_strategy
                    )
                    result['added']['budgets'] = added
                    result['updated']['budgets'] = updated
                    result['errors'].extend(errors)
                
                # Import Invoices
                if 'Invoices' in wb.sheetnames:
                    added, updated, errors = ImportService._import_invoices_from_excel(
                        user, wb['Invoices'], merge_strategy
                    )
                    result['added']['invoices'] = added
                    result['updated']['invoices'] = updated
                    result['errors'].extend(errors)
                
                # Import Projects
                if 'Projects' in wb.sheetnames:
                    added, updated, errors = ImportService._import_projects_from_excel(
                        user, wb['Projects'], merge_strategy
                    )
                    result['added']['projects'] = added
                    result['updated']['projects'] = updated
                    result['errors'].extend(errors)
                
                # Import Debts
                if 'Debts' in wb.sheetnames:
                    added, updated, errors = ImportService._import_debts_from_excel(
                        user, wb['Debts'], merge_strategy
                    )
                    result['added']['debts'] = added
                    result['updated']['debts'] = updated
                    result['errors'].extend(errors)
                
                # Import Debt Payments
                if 'Debt Payments' in wb.sheetnames:
                    added, updated, errors = ImportService._import_debt_payments_from_excel(
                        user, wb['Debt Payments'], merge_strategy
                    )
                    result['added']['debt_payments'] = added
                    result['updated']['debt_payments'] = updated
                    result['errors'].extend(errors)
                
                # Import Subscriptions
                if 'Subscriptions' in wb.sheetnames:
                    added, updated, errors = ImportService._import_subscriptions_from_excel(
                        user, wb['Subscriptions'], merge_strategy
                    )
                    result['added']['subscriptions'] = added
                    result['updated']['subscriptions'] = updated
                    result['errors'].extend(errors)
                
                # Import Assets
                if 'Assets' in wb.sheetnames:
                    added, updated, errors = ImportService._import_assets_from_excel(
                        user, wb['Assets'], merge_strategy
                    )
                    result['added']['assets'] = added
                    result['updated']['assets'] = updated
                    result['errors'].extend(errors)
                
                # Import Asset Value History
                if 'Asset Value History' in wb.sheetnames:
                    added, updated, errors = ImportService._import_asset_value_history_from_excel(
                        user, wb['Asset Value History'], merge_strategy
                    )
                    result['added']['asset_value_history'] = added
                    result['updated']['asset_value_history'] = updated
                    result['errors'].extend(errors)
                
                # Import Asset Maintenance
                if 'Asset Maintenance' in wb.sheetnames:
                    added, updated, errors = ImportService._import_asset_maintenance_from_excel(
                        user, wb['Asset Maintenance'], merge_strategy
                    )
                    result['added']['asset_maintenance'] = added
                    result['updated']['asset_maintenance'] = updated
                    result['errors'].extend(errors)
                
                # Import Asset Insurance
                if 'Asset Insurance' in wb.sheetnames:
                    added, updated, errors = ImportService._import_asset_insurance_from_excel(
                        user, wb['Asset Insurance'], merge_strategy
                    )
                    result['added']['asset_insurance'] = added
                    result['updated']['asset_insurance'] = updated
                    result['errors'].extend(errors)
        
        except Exception as e:
            result['errors'].append(f"Error reading Excel file: {str(e)}")
        
        return result
    
    @staticmethod
    def _import_goals_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import goals from Excel sheet with batch processing for performance"""
        from .currency_exchange import user_currency

        currency_column = next((index for index, cell in enumerate(ws[1]) if cell.value == 'Currency'), None)
        added = 0
        updated = 0
        errors = []
        
        # Skip header row
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        # Batch size for bulk operations (process in chunks for better performance)
        BATCH_SIZE = 100
        goals_to_create = []
        
        for row_idx, row in enumerate(rows, start=2):
            if not row or all(value is None or value == '' for value in row):  # Skip empty rows
                continue
            
            try:
                goal_id = int(row[0]) if row[0] else None
                title = str(row[1]) if row[1] else ''
                description = str(row[2]) if row[2] else ''
                target_amount = Decimal(str(row[3])) if row[3] else Decimal('0')
                current_amount = Decimal(str(row[4])) if row[4] else Decimal('0')
                start_date = ImportService._parse_date(row[6])
                end_date = ImportService._parse_date(row[7])
                status = ImportService._get_choice_value(row[8], Goal.STATUS_CHOICES, 'active')
                category = ImportService._get_choice_value(row[9], Goal.CATEGORY_CHOICES, 'saving')
                
                # Find existing goal
                currency = row[currency_column] if currency_column is not None else None
                existing = None
                if goal_id:
                    try:
                        existing = Goal.objects.get(id=goal_id, user=user)
                    except Goal.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    # Try to find by title + start_date
                    existing = Goal.objects.filter(
                        user=user, title=title, start_date=start_date
                    ).first()
                
                if existing and merge_strategy != 'add':
                    # Update existing
                    existing.title = title
                    existing.description = description
                    existing.target_amount = target_amount
                    existing.current_amount = current_amount
                    existing.start_date = start_date
                    existing.end_date = end_date
                    existing.status = status
                    existing.category = category
                    if currency in dict(UserPreferences.CURRENCY_CHOICES):
                        existing.currency = currency
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    # Collect for batch creation
                    goals_to_create.append(Goal(
                        user=user, title=title, description=description,
                        target_amount=target_amount, current_amount=current_amount,
                        start_date=start_date, end_date=end_date,
                        status=status, category=category,
                        currency=currency if currency in dict(UserPreferences.CURRENCY_CHOICES) else user_currency(user)
                    ))
                    added += 1
            
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        # Batch create remaining goals for better performance
        if goals_to_create:
            Goal.objects.bulk_create(goals_to_create, batch_size=BATCH_SIZE)
        
        return added, updated, errors
    
    @staticmethod
    def _import_income_sources_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import income sources from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not row or all(value is None or value == '' for value in row):
                continue
            
            try:
                source_id = int(row[0]) if row[0] else None
                name = str(row[1]) if row[1] else ''
                type_val = ImportService._get_choice_value(row[2], IncomeSource.TYPE_CHOICES, 'other')
                currency = str(row[3]) if row[3] else 'USD'
                
                existing = None
                if source_id:
                    try:
                        existing = IncomeSource.objects.get(id=source_id, user=user)
                    except IncomeSource.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = IncomeSource.objects.filter(user=user, name=name).first()
                
                if existing and merge_strategy != 'add':
                    existing.name = name
                    existing.type = type_val
                    existing.currency = currency
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    IncomeSource.objects.create(
                        user=user, name=name, type=type_val, currency=currency
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Income Sources Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_income_entries_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import income entries from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not row or all(value is None or value == '' for value in row):
                continue
            
            try:
                entry_id = int(row[0]) if row[0] else None
                source_id = int(row[1]) if row[1] else None
                amount = Decimal(str(row[3])) if row[3] else Decimal('0')
                currency = str(row[4]) if row[4] else 'USD'
                entry_date = ImportService._parse_date(row[5])
                project_id = int(row[6]) if row[6] else None
                notes = str(row[8]) if row[8] else ''
                
                # Get or create source
                try:
                    source = IncomeSource.objects.get(id=source_id, user=user)
                except IncomeSource.DoesNotExist:
                    errors.append(f"Income Entries Row {row_idx}: Source ID {source_id} not found")
                    continue
                
                # Get project if provided
                project = None
                if project_id:
                    try:
                        project = Project.objects.get(id=project_id, user=user)
                    except Project.DoesNotExist:
                        pass
                
                existing = None
                if entry_id:
                    try:
                        existing = IncomeEntry.objects.get(id=entry_id, user=user)
                    except IncomeEntry.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = IncomeEntry.objects.filter(
                        user=user, source=source, date=entry_date, amount=amount, currency=currency
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.source = source
                    existing.amount = amount
                    existing.currency = currency
                    existing.date = entry_date
                    existing.project = project
                    existing.notes = notes
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    IncomeEntry.objects.create(
                        user=user, source=source, amount=amount, currency=currency,
                        date=entry_date, project=project, notes=notes
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Income Entries Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_expense_categories_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import expense categories from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not row or all(value is None or value == '' for value in row):
                continue
            
            try:
                category_id = int(row[0]) if row[0] else None
                name = str(row[1]) if row[1] else ''
                type_val = ImportService._get_choice_value(row[2], ExpenseCategory.TYPE_CHOICES, 'variable')
                monthly_limit = Decimal(str(row[3])) if row[3] else None
                
                existing = None
                if category_id:
                    try:
                        existing = ExpenseCategory.objects.get(id=category_id, user=user)
                    except ExpenseCategory.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = ExpenseCategory.objects.filter(user=user, name=name).first()
                
                if existing and merge_strategy != 'add':
                    existing.name = name
                    existing.type = type_val
                    existing.monthly_limit = monthly_limit
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    ExpenseCategory.objects.create(
                        user=user, name=name, type=type_val, monthly_limit=monthly_limit
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Expense Categories Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_expense_entries_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import expense entries from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not row or all(value is None or value == '' for value in row):
                continue
            
            try:
                entry_id = int(row[0]) if row[0] else None
                category_id = int(row[1]) if row[1] else None
                amount = Decimal(str(row[3])) if row[3] else Decimal('0')
                currency = str(row[4]) if row[4] else 'USD'
                entry_date = ImportService._parse_date(row[5])
                notes = str(row[6]) if row[6] else ''
                
                try:
                    category = ExpenseCategory.objects.get(id=category_id, user=user)
                except ExpenseCategory.DoesNotExist:
                    errors.append(f"Expense Entries Row {row_idx}: Category ID {category_id} not found")
                    continue
                
                existing = None
                if entry_id:
                    try:
                        existing = ExpenseEntry.objects.get(id=entry_id, user=user)
                    except ExpenseEntry.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = ExpenseEntry.objects.filter(
                        user=user, category=category, date=entry_date, amount=amount, currency=currency
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.category = category
                    existing.amount = amount
                    existing.currency = currency
                    existing.date = entry_date
                    existing.notes = notes
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    ExpenseEntry.objects.create(
                        user=user, category=category, amount=amount, currency=currency,
                        date=entry_date, notes=notes
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Expense Entries Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_budgets_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import budgets from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not row or all(value is None or value == '' for value in row):
                continue
            
            try:
                budget_id = int(row[0]) if row[0] else None
                name = str(row[1]) if row[1] else ''
                amount = Decimal(str(row[2])) if row[2] else Decimal('0')
                currency = str(row[3]) if row[3] else 'USD'
                period = str(row[4]) if row[4] else 'monthly'
                start_date = ImportService._parse_date(row[5])
                end_date = ImportService._parse_date(row[6])
                category_id = int(row[11]) if row[11] else None
                is_active = bool(row[10]) if row[10] is not None else True
                
                category = None
                if category_id:
                    try:
                        category = ExpenseCategory.objects.get(id=category_id, user=user)
                    except ExpenseCategory.DoesNotExist:
                        pass
                
                existing = None
                if budget_id:
                    try:
                        existing = Budget.objects.get(id=budget_id, user=user)
                    except Budget.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = Budget.objects.filter(
                        user=user, name=name, start_date=start_date
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.name = name
                    existing.amount = amount
                    existing.currency = currency
                    existing.period = period
                    existing.start_date = start_date
                    existing.end_date = end_date
                    existing.category = category
                    existing.is_active = is_active
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    Budget.objects.create(
                        user=user, name=name, amount=amount, currency=currency,
                        period=period, start_date=start_date, end_date=end_date,
                        category=category, is_active=is_active
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Budgets Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_invoices_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import invoices from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not row or all(value is None or value == '' for value in row):
                continue
            
            try:
                with transaction.atomic():
                    invoice_id = int(row[0]) if row[0] else None
                    invoice_number = str(row[1]) if row[1] else ''
                    client_name = str(row[2]) if row[2] else ''
                    client_email = str(row[3]) if row[3] else ''
                    amount = Decimal(str(row[4])) if row[4] else Decimal('0')
                    currency = str(row[5]) if row[5] else 'USD'
                    tax_percentage = Decimal(str(row[6])) if row[6] else None
                    # row[7] is tax_amount (calculated property, skip)
                    discount_percentage = Decimal(str(row[8])) if row[8] else Decimal('0')
                    # row[9] is discount_amount (calculated property, skip)
                    # row[10] is total_amount (calculated property, skip)
                    status = ImportService._get_choice_value(row[11], Invoice.STATUS_CHOICES, 'draft')
                    issue_date = ImportService._parse_date(row[12])
                    due_date = ImportService._parse_date(row[13])
                    paid_date = ImportService._parse_date(row[14]) if row[14] else None
                    project_id = int(row[15]) if row[15] else None
                    # row[16] is project_title (for reference only, skip)
                    notes = str(row[17]) if row[17] else ''
                    
                    # Validate required fields
                    if not invoice_number:
                        raise ValueError("Invoice number is required")
                    if not issue_date:
                        raise ValueError("Issue date is required")
                    if not due_date:
                        raise ValueError("Due date is required")
                    
                    project = None
                    if project_id:
                        try:
                            project = Project.objects.get(id=project_id, user=user)
                        except Project.DoesNotExist:
                            pass
                    
                    existing = None
                    if invoice_id:
                        try:
                            existing = Invoice.objects.get(id=invoice_id, user=user)
                        except Invoice.DoesNotExist:
                            pass
                    
                    if not existing and merge_strategy != 'replace':
                        existing = Invoice.objects.filter(
                            user=user, invoice_number=invoice_number
                        ).first()
                    
                    if existing and merge_strategy != 'add':
                        existing.client_name = client_name
                        existing.client_email = client_email
                        existing.amount = amount
                        existing.currency = currency
                        existing.tax_percentage = tax_percentage
                        existing.discount_percentage = discount_percentage
                        existing.status = status
                        existing.issue_date = issue_date
                        existing.due_date = due_date
                        existing.paid_date = paid_date
                        existing.project = project
                        existing.notes = notes
                        existing.save()
                        updated += 1
                    elif merge_strategy != 'replace':
                        Invoice.objects.create(
                            user=user, invoice_number=invoice_number, client_name=client_name,
                            client_email=client_email, amount=amount, currency=currency,
                            tax_percentage=tax_percentage, discount_percentage=discount_percentage,
                            status=status, issue_date=issue_date, due_date=due_date,
                            paid_date=paid_date, project=project, notes=notes
                        )
                        added += 1
            except Exception as e:
                errors.append(f"Invoices Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_projects_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import projects from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not row or all(value is None or value == '' for value in row):
                continue
            
            try:
                with transaction.atomic():
                    project_id = int(row[0]) if row[0] else None
                    client_name = str(row[1]) if row[1] else ''
                    title = str(row[2]) if row[2] else ''
                    budget = Decimal(str(row[3])) if row[3] else Decimal('0')
                    cost_estimate = Decimal(str(row[4])) if row[4] else Decimal('0')
                    status = ImportService._get_choice_value(row[5], Project.STATUS_CHOICES, 'planning')
                    start_date = ImportService._parse_date(row[6]) if row[6] else None
                    end_date = ImportService._parse_date(row[7]) if row[7] else None
                    
                    # Validate required fields
                    if not title:
                        raise ValueError("Title is required")
                    
                    existing = None
                    if project_id:
                        try:
                            existing = Project.objects.get(id=project_id, user=user)
                        except Project.DoesNotExist:
                            pass
                    
                    if not existing and merge_strategy != 'replace':
                        existing = Project.objects.filter(
                            user=user, title=title, client_name=client_name
                        ).first()
                    
                    if existing and merge_strategy != 'add':
                        existing.client_name = client_name
                        existing.title = title
                        existing.budget = budget
                        existing.cost_estimate = cost_estimate
                        existing.status = status
                        existing.start_date = start_date
                        existing.end_date = end_date
                        existing.save()
                        updated += 1
                    elif merge_strategy != 'replace':
                        Project.objects.create(
                            user=user, client_name=client_name, title=title,
                            budget=budget, cost_estimate=cost_estimate, status=status,
                            start_date=start_date, end_date=end_date
                        )
                        added += 1
            except Exception as e:
                errors.append(f"Projects Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def import_from_csv(
        user: User,
        file_content: bytes,
        filename: str,
        merge_strategy: str = 'smart'
    ) -> Dict[str, Any]:
        """
        Import data from CSV file(s)
        
        Args:
            user: User instance
            file_content: CSV file content as bytes
            filename: Original filename to detect data type
            merge_strategy: 'smart', 'replace', or 'add'
            
        Returns:
            Dictionary with import results
        """
        result = {
            'added': {},
            'updated': {},
            'errors': []
        }
        
        try:
            # Try to detect data type from filename
            data_type = None
            filename_lower = filename.lower()
            if 'goal' in filename_lower:
                data_type = 'goals'
            elif 'income' in filename_lower and 'source' in filename_lower:
                data_type = 'income_sources'
            elif 'income' in filename_lower and 'entr' in filename_lower:
                data_type = 'income_entries'
            elif 'expense' in filename_lower and 'categor' in filename_lower:
                data_type = 'expense_categories'
            elif 'expense' in filename_lower and 'entr' in filename_lower:
                data_type = 'expense_entries'
            elif 'budget' in filename_lower:
                data_type = 'budgets'
            elif 'invoice' in filename_lower:
                data_type = 'invoices'
            elif 'project' in filename_lower:
                data_type = 'projects'
            
            # Read CSV
            text_content = file_content.decode('utf-8-sig')  # Handle BOM
            reader = csv.DictReader(io.StringIO(text_content))
            
            with transaction.atomic():
                if data_type == 'goals':
                    added, updated, errors = ImportService._import_goals_from_csv(
                        user, reader, merge_strategy
                    )
                    result['added']['goals'] = added
                    result['updated']['goals'] = updated
                    result['errors'].extend(errors)
                # Add other types as needed
                else:
                    result['errors'].append(f"Unknown data type for file: {filename}")
        
        except Exception as e:
            result['errors'].append(f"Error reading CSV file: {str(e)}")
        
        return result
    
    @staticmethod
    def _import_goals_from_csv(user: User, reader, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import goals from CSV reader"""
        added = 0
        updated = 0
        errors = []
        
        for row_idx, row in enumerate(reader, start=2):
            try:
                goal_id = int(row.get('ID', 0)) if row.get('ID') else None
                title = row.get('Title', '')
                description = row.get('Description', '')
                target_amount = Decimal(row.get('Target Amount', '0'))
                current_amount = Decimal(row.get('Current Amount', '0'))
                start_date = ImportService._parse_date(row.get('Start Date'))
                end_date = ImportService._parse_date(row.get('End Date'))
                status = ImportService._get_choice_value(row.get('Status'), Goal.STATUS_CHOICES, 'active')
                category = ImportService._get_choice_value(row.get('Category'), Goal.CATEGORY_CHOICES, 'saving')
                
                existing = None
                if goal_id:
                    try:
                        existing = Goal.objects.get(id=goal_id, user=user)
                    except Goal.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = Goal.objects.filter(
                        user=user, title=title, start_date=start_date
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.title = title
                    existing.description = description
                    existing.target_amount = target_amount
                    existing.current_amount = current_amount
                    existing.start_date = start_date
                    existing.end_date = end_date
                    existing.status = status
                    existing.category = category
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    Goal.objects.create(
                        user=user, title=title, description=description,
                        target_amount=target_amount, current_amount=current_amount,
                        start_date=start_date, end_date=end_date,
                        status=status, category=category
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def import_from_json(
        user: User,
        file_content: bytes,
        merge_strategy: str = 'smart'
    ) -> Dict[str, Any]:
        """
        Import data from JSON file
        
        Args:
            user: User instance
            file_content: JSON file content as bytes
            merge_strategy: 'smart', 'replace', or 'add'
            
        Returns:
            Dictionary with import results
        """
        result = {
            'added': {},
            'updated': {},
            'errors': []
        }
        
        try:
            data = json.loads(file_content.decode('utf-8'))
            
            # Handle both single user and array format
            if isinstance(data, list):
                user_data = data[0] if data else {}
            else:
                user_data = data
            
            with transaction.atomic():
                # Import goals
                if 'goals' in user_data:
                    added, updated, errors = ImportService._import_goals_from_json(
                        user, user_data['goals'], merge_strategy
                    )
                    result['added']['goals'] = added
                    result['updated']['goals'] = updated
                    result['errors'].extend(errors)
                
                # Import income sources
                if 'income_sources' in user_data:
                    added, updated, errors = ImportService._import_income_sources_from_json(
                        user, user_data['income_sources'], merge_strategy
                    )
                    result['added']['income_sources'] = added
                    result['updated']['income_sources'] = updated
                    result['errors'].extend(errors)
                
                # Import income entries
                if 'income_entries' in user_data:
                    added, updated, errors = ImportService._import_income_entries_from_json(
                        user, user_data['income_entries'], merge_strategy
                    )
                    result['added']['income_entries'] = added
                    result['updated']['income_entries'] = updated
                    result['errors'].extend(errors)
                
                # Import expense categories
                if 'expense_categories' in user_data:
                    added, updated, errors = ImportService._import_expense_categories_from_json(
                        user, user_data['expense_categories'], merge_strategy
                    )
                    result['added']['expense_categories'] = added
                    result['updated']['expense_categories'] = updated
                    result['errors'].extend(errors)
                
                # Import expense entries
                if 'expense_entries' in user_data:
                    added, updated, errors = ImportService._import_expense_entries_from_json(
                        user, user_data['expense_entries'], merge_strategy
                    )
                    result['added']['expense_entries'] = added
                    result['updated']['expense_entries'] = updated
                    result['errors'].extend(errors)
                
                # Import budgets
                if 'budgets' in user_data:
                    added, updated, errors = ImportService._import_budgets_from_json(
                        user, user_data['budgets'], merge_strategy
                    )
                    result['added']['budgets'] = added
                    result['updated']['budgets'] = updated
                    result['errors'].extend(errors)
                
                # Import invoices
                if 'invoices' in user_data:
                    added, updated, errors = ImportService._import_invoices_from_json(
                        user, user_data['invoices'], merge_strategy
                    )
                    result['added']['invoices'] = added
                    result['updated']['invoices'] = updated
                    result['errors'].extend(errors)
                
                # Import projects
                if 'projects' in user_data:
                    added, updated, errors = ImportService._import_projects_from_json(
                        user, user_data['projects'], merge_strategy
                    )
                    result['added']['projects'] = added
                    result['updated']['projects'] = updated
                    result['errors'].extend(errors)
                
                # Import subscriptions
                if 'subscriptions' in user_data:
                    added, updated, errors = ImportService._import_subscriptions_from_json(
                        user, user_data['subscriptions'], merge_strategy
                    )
                    result['added']['subscriptions'] = added
                    result['updated']['subscriptions'] = updated
                    result['errors'].extend(errors)
                
                # Import Assets
                if 'assets' in user_data:
                    added, updated, errors = ImportService._import_assets_from_json(
                        user, user_data['assets'], merge_strategy
                    )
                    result['added']['assets'] = added
                    result['updated']['assets'] = updated
                    result['errors'].extend(errors)
                
                # Import Asset Value History
                if 'asset_value_history' in user_data:
                    added, updated, errors = ImportService._import_asset_value_history_from_json(
                        user, user_data['asset_value_history'], merge_strategy
                    )
                    result['added']['asset_value_history'] = added
                    result['updated']['asset_value_history'] = updated
                    result['errors'].extend(errors)
                
                # Import Asset Maintenance
                if 'asset_maintenance' in user_data:
                    added, updated, errors = ImportService._import_asset_maintenance_from_json(
                        user, user_data['asset_maintenance'], merge_strategy
                    )
                    result['added']['asset_maintenance'] = added
                    result['updated']['asset_maintenance'] = updated
                    result['errors'].extend(errors)
                
                # Import Asset Insurance
                if 'asset_insurance' in user_data:
                    added, updated, errors = ImportService._import_asset_insurance_from_json(
                        user, user_data['asset_insurance'], merge_strategy
                    )
                    result['added']['asset_insurance'] = added
                    result['updated']['asset_insurance'] = updated
                    result['errors'].extend(errors)
        
        except Exception as e:
            result['errors'].append(f"Error reading JSON file: {str(e)}")
        
        return result
    
    @staticmethod
    def _import_goals_from_json(user: User, goals_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import goals from JSON data"""
        added = 0
        updated = 0
        errors = []
        
        for item in goals_data:
            try:
                goal_id = item.get('id')
                title = item.get('title', '')
                description = item.get('description', '')
                target_amount = Decimal(str(item.get('target_amount', 0)))
                current_amount = Decimal(str(item.get('current_amount', 0)))
                start_date = ImportService._parse_date(item.get('start_date'))
                end_date = ImportService._parse_date(item.get('end_date'))
                status = item.get('status', 'active')
                category = item.get('category', 'saving')
                currency = item.get('currency')
                currency = currency if currency in dict(UserPreferences.CURRENCY_CHOICES) else None
                
                existing = None
                if goal_id:
                    try:
                        existing = Goal.objects.get(id=goal_id, user=user)
                    except Goal.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = Goal.objects.filter(
                        user=user, title=title, start_date=start_date
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.title = title
                    existing.description = description
                    existing.target_amount = target_amount
                    existing.current_amount = current_amount
                    existing.start_date = start_date
                    existing.end_date = end_date
                    existing.status = status
                    existing.category = category
                    if currency:
                        existing.currency = currency
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    Goal.objects.create(
                        user=user, title=title, description=description,
                        target_amount=target_amount, current_amount=current_amount,
                        start_date=start_date, end_date=end_date,
                        status=status, category=category, currency=currency or ''
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Goal import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_income_sources_from_json(user: User, sources_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import income sources from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in sources_data:
            try:
                source_id = item.get('id')
                name = item.get('name', '')
                type_val = item.get('type', 'other')
                currency = item.get('currency', 'USD')
                
                existing = None
                if source_id:
                    try:
                        existing = IncomeSource.objects.get(id=source_id, user=user)
                    except IncomeSource.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = IncomeSource.objects.filter(user=user, name=name).first()
                
                if existing and merge_strategy != 'add':
                    existing.name = name
                    existing.type = type_val
                    existing.currency = currency
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    IncomeSource.objects.create(
                        user=user, name=name, type=type_val, currency=currency
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Income source import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_income_entries_from_json(user: User, entries_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import income entries from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in entries_data:
            try:
                entry_id = item.get('id')
                source_id = item.get('source_id')
                amount = Decimal(str(item.get('amount', 0)))
                currency = item.get('currency', 'USD')
                entry_date = ImportService._parse_date(item.get('date'))
                project_id = item.get('project_id')
                notes = item.get('notes', '')
                
                references = IncomeSource.objects.filter(user=user)
                reference_name = item.get('source_name')
                source = references.filter(name=reference_name).first() if reference_name else references.filter(pk=source_id).first()
                if source is None:
                    errors.append(f"Source on imported entry not found: {source_id}")
                    continue

                
                project = None
                if project_id:
                    try:
                        project = Project.objects.get(id=project_id, user=user)
                    except Project.DoesNotExist:
                        pass
                
                existing = None
                if entry_id:
                    try:
                        existing = IncomeEntry.objects.get(id=entry_id, user=user)
                    except IncomeEntry.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = IncomeEntry.objects.filter(
                        user=user, source=source, date=entry_date, amount=amount, currency=currency
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.source = source
                    existing.amount = amount
                    existing.currency = currency
                    existing.date = entry_date
                    existing.project = project
                    existing.notes = notes
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    IncomeEntry.objects.create(
                        user=user, source=source, amount=amount, currency=currency,
                        date=entry_date, project=project, notes=notes
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Income entry import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_expense_categories_from_json(user: User, categories_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import expense categories from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in categories_data:
            try:
                category_id = item.get('id')
                name = item.get('name', '')
                type_val = item.get('type', 'variable')
                monthly_limit = Decimal(str(item.get('monthly_limit'))) if item.get('monthly_limit') else None
                
                existing = None
                if category_id:
                    try:
                        existing = ExpenseCategory.objects.get(id=category_id, user=user)
                    except ExpenseCategory.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = ExpenseCategory.objects.filter(user=user, name=name).first()
                
                if existing and merge_strategy != 'add':
                    existing.name = name
                    existing.type = type_val
                    existing.monthly_limit = monthly_limit
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    ExpenseCategory.objects.create(
                        user=user, name=name, type=type_val, monthly_limit=monthly_limit
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Expense category import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_expense_entries_from_json(user: User, entries_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import expense entries from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in entries_data:
            try:
                entry_id = item.get('id')
                category_id = item.get('category_id')
                amount = Decimal(str(item.get('amount', 0)))
                currency = item.get('currency', 'USD')
                entry_date = ImportService._parse_date(item.get('date'))
                notes = item.get('notes', '')
                
                references = ExpenseCategory.objects.filter(user=user)
                reference_name = item.get('category_name')
                category = references.filter(name=reference_name).first() if reference_name else references.filter(pk=category_id).first()
                if category is None:
                    errors.append(f"Category on imported entry not found: {category_id}")
                    continue

                
                existing = None
                if entry_id:
                    try:
                        existing = ExpenseEntry.objects.get(id=entry_id, user=user)
                    except ExpenseEntry.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = ExpenseEntry.objects.filter(
                        user=user, category=category, date=entry_date, amount=amount, currency=currency
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.category = category
                    existing.amount = amount
                    existing.currency = currency
                    existing.date = entry_date
                    existing.notes = notes
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    ExpenseEntry.objects.create(
                        user=user, category=category, amount=amount, currency=currency,
                        date=entry_date, notes=notes
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Expense entry import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_budgets_from_json(user: User, budgets_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import budgets from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in budgets_data:
            try:
                budget_id = item.get('id')
                name = item.get('name', '')
                amount = Decimal(str(item.get('amount', 0)))
                currency = item.get('currency', 'USD')
                period = item.get('period', 'monthly')
                start_date = ImportService._parse_date(item.get('start_date'))
                end_date = ImportService._parse_date(item.get('end_date'))
                category_id = item.get('category_id')
                is_active = item.get('is_active', True)
                
                category = None
                if category_id:
                    try:
                        category = ExpenseCategory.objects.get(id=category_id, user=user)
                    except ExpenseCategory.DoesNotExist:
                        pass
                
                existing = None
                if budget_id:
                    try:
                        existing = Budget.objects.get(id=budget_id, user=user)
                    except Budget.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = Budget.objects.filter(
                        user=user, name=name, start_date=start_date
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.name = name
                    existing.amount = amount
                    existing.currency = currency
                    existing.period = period
                    existing.start_date = start_date
                    existing.end_date = end_date
                    existing.category = category
                    existing.is_active = is_active
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    Budget.objects.create(
                        user=user, name=name, amount=amount, currency=currency,
                        period=period, start_date=start_date, end_date=end_date,
                        category=category, is_active=is_active
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Budget import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_invoices_from_json(user: User, invoices_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import invoices from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in invoices_data:
            try:
                invoice_id = item.get('id')
                invoice_number = item.get('invoice_number', '')
                client_name = item.get('client_name', '')
                client_email = item.get('client_email', '')
                amount = Decimal(str(item.get('amount', 0)))
                currency = item.get('currency', 'USD')
                tax_percentage = Decimal(str(item.get('tax_percentage'))) if item.get('tax_percentage') else None
                discount_percentage = Decimal(str(item.get('discount_percentage'))) if item.get('discount_percentage') else None
                status = item.get('status', 'draft')
                issue_date = ImportService._parse_date(item.get('issue_date'))
                due_date = ImportService._parse_date(item.get('due_date'))
                paid_date = ImportService._parse_date(item.get('paid_date')) if item.get('paid_date') else None
                project_id = item.get('project_id')
                notes = item.get('notes', '')
                
                project = None
                if project_id:
                    try:
                        project = Project.objects.get(id=project_id, user=user)
                    except Project.DoesNotExist:
                        pass
                
                existing = None
                if invoice_id:
                    try:
                        existing = Invoice.objects.get(id=invoice_id, user=user)
                    except Invoice.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = Invoice.objects.filter(
                        user=user, invoice_number=invoice_number
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.client_name = client_name
                    existing.client_email = client_email
                    existing.amount = amount
                    existing.currency = currency
                    existing.tax_percentage = tax_percentage
                    existing.discount_percentage = discount_percentage
                    existing.status = status
                    existing.issue_date = issue_date
                    existing.due_date = due_date
                    existing.paid_date = paid_date
                    existing.project = project
                    existing.notes = notes
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    Invoice.objects.create(
                        user=user, invoice_number=invoice_number, client_name=client_name,
                        client_email=client_email, amount=amount, currency=currency,
                        tax_percentage=tax_percentage, discount_percentage=discount_percentage,
                        status=status, issue_date=issue_date, due_date=due_date,
                        paid_date=paid_date, project=project, notes=notes
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Invoice import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_projects_from_json(user: User, projects_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import projects from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in projects_data:
            try:
                project_id = item.get('id')
                client_name = item.get('client_name', '')
                title = item.get('title', '')
                budget = Decimal(str(item.get('budget', 0)))
                cost_estimate = Decimal(str(item.get('cost_estimate', 0)))
                status = item.get('status', 'planning')
                start_date = ImportService._parse_date(item.get('start_date')) if item.get('start_date') else None
                end_date = ImportService._parse_date(item.get('end_date')) if item.get('end_date') else None
                
                existing = None
                if project_id:
                    try:
                        existing = Project.objects.get(id=project_id, user=user)
                    except Project.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = Project.objects.filter(
                        user=user, title=title, client_name=client_name
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.client_name = client_name
                    existing.title = title
                    existing.budget = budget
                    existing.cost_estimate = cost_estimate
                    existing.status = status
                    existing.start_date = start_date
                    existing.end_date = end_date
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    Project.objects.create(
                        user=user, client_name=client_name, title=title,
                        budget=budget, cost_estimate=cost_estimate, status=status,
                        start_date=start_date, end_date=end_date
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Project import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_subscriptions_from_json(user: User, subscriptions_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import subscriptions from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in subscriptions_data:
            try:
                subscription_id = item.get('id')
                name = item.get('name', '')
                description = item.get('description', '')
                amount = Decimal(str(item.get('amount', 0)))
                currency = item.get('currency', 'USD')
                category_id = item.get('category')
                recurrence_type = item.get('recurrence_type', 'monthly')
                custom_days = item.get('custom_days')
                start_date = ImportService._parse_date(item.get('start_date')) if item.get('start_date') else None
                end_date = ImportService._parse_date(item.get('end_date')) if item.get('end_date') else None
                next_due_date = ImportService._parse_date(item.get('next_due_date')) if item.get('next_due_date') else start_date
                is_active = item.get('is_active', True)
                status = item.get('status', 'active')
                auto_create_expense = item.get('auto_create_expense', True)
                expense_category_id = item.get('expense_category')
                notify_days_before = item.get('notify_days_before', [])
                provider_name = item.get('provider_name', '')
                provider_contact = item.get('provider_contact', '')
                notes = item.get('notes', '')
                
                if not name or not start_date:
                    errors.append(f"Subscription import error: Missing required fields (name, start_date)")
                    continue
                
                # Get category
                category = None
                if category_id:
                    try:
                        category = ExpenseCategory.objects.get(id=category_id, user=user)
                    except ExpenseCategory.DoesNotExist:
                        pass
                
                # Get expense category
                expense_category = None
                if expense_category_id:
                    try:
                        expense_category = ExpenseCategory.objects.get(id=expense_category_id, user=user)
                    except ExpenseCategory.DoesNotExist:
                        pass
                
                # Ensure next_due_date is set
                if not next_due_date:
                    next_due_date = start_date
                
                existing = None
                if subscription_id:
                    try:
                        existing = RecurringInvoice.objects.get(id=subscription_id, user=user)
                    except RecurringInvoice.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = RecurringInvoice.objects.filter(
                        user=user, name=name, start_date=start_date
                    ).first()
                
                if existing and merge_strategy != 'add':
                    existing.name = name
                    existing.description = description
                    existing.amount = amount
                    existing.currency = currency
                    existing.category = category
                    existing.recurrence_type = recurrence_type
                    existing.custom_days = int(custom_days) if custom_days else None
                    existing.start_date = start_date
                    existing.end_date = end_date
                    existing.next_due_date = next_due_date
                    existing.is_active = is_active
                    existing.status = status
                    existing.auto_create_expense = auto_create_expense
                    existing.expense_category = expense_category
                    existing.notify_days_before = notify_days_before if isinstance(notify_days_before, list) else []
                    existing.provider_name = provider_name
                    existing.provider_contact = provider_contact
                    existing.notes = notes
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    RecurringInvoice.objects.create(
                         
                        user=user, name=name, description=description, amount=amount,
                        currency=currency, category=category, recurrence_type=recurrence_type,
                        custom_days=int(custom_days) if custom_days else None,
                        start_date=start_date, end_date=end_date, next_due_date=next_due_date,
                        is_active=is_active, status=status, auto_create_expense=auto_create_expense,
                        expense_category=expense_category, notify_days_before=notify_days_before if isinstance(notify_days_before, list) else [],
                        provider_name=provider_name, provider_contact=provider_contact, notes=notes
                    )
                    added += 1
            
            except Exception as e:
                errors.append(f"Subscription import error: {str(e)}")
        
        return added, updated, errors
    
    # Helper methods
    @staticmethod
    def _parse_date(date_value: Any) -> Optional[date]:
        """Parse date from various formats"""
        if not date_value:
            return None
        
        if isinstance(date_value, date):
            return date_value
        
        if isinstance(date_value, datetime):
            return date_value.date()
        
        if isinstance(date_value, str):
            # Try common date formats
            formats = ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d %H:%M:%S']
            for fmt in formats:
                try:
                    dt = datetime.strptime(date_value, fmt)
                    return dt.date()
                except ValueError:
                    continue
        
        return None
    
    @staticmethod
    def _get_choice_value(value: Any, choices: List[Tuple], default: str) -> str:
        """Get choice value from display name or value"""
        if not value:
            return default
        
        value_str = str(value).lower()
        
        # Check if it's already a valid choice value
        for choice_value, choice_display in choices:
            if choice_value.lower() == value_str:
                return choice_value
        
        # Check if it matches a display name
        for choice_value, choice_display in choices:
            if choice_display.lower() == value_str:
                return choice_value
        
        return default
    
    @staticmethod
    def _import_debts_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import debts from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        # Skip header row
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not any(row):  # Skip empty rows
                continue
            
            try:
                # Expected columns: ID, Name, Debt Type, Total Amount, Remaining Amount,
                # Monthly Payment, Due Date, Start Date, End Date, Currency, Payment Schedule, Is Active, Notes
                debt_id = row[0] if len(row) > 0 else None
                name = row[1] if len(row) > 1 else None
                debt_type = row[2] if len(row) > 2 else 'personal_loan'
                total_amount = row[3] if len(row) > 3 else None
                remaining_amount = row[4] if len(row) > 4 else total_amount
                monthly_payment = row[5] if len(row) > 5 else None
                due_date = row[6] if len(row) > 6 else None
                start_date = row[7] if len(row) > 7 else None
                end_date = row[8] if len(row) > 8 else None
                currency = row[9] if len(row) > 9 else 'USD'
                payment_schedule = row[10] if len(row) > 10 else 'monthly'
                is_active = row[11] if len(row) > 11 else True
                notes = row[12] if len(row) > 12 else ''
                
                if not name or not total_amount or not start_date:
                    errors.append(f"Row {row_idx}: Missing required fields (name, total_amount, start_date)")
                    continue
                
                # Convert dates
                if isinstance(due_date, str) and due_date:
                    due_date = datetime.strptime(due_date, '%Y-%m-%d').date()
                elif isinstance(due_date, datetime):
                    due_date = due_date.date()
                
                if isinstance(start_date, str) and start_date:
                    start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                elif isinstance(start_date, datetime):
                    start_date = start_date.date()
                
                if isinstance(end_date, str) and end_date:
                    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                elif isinstance(end_date, datetime):
                    end_date = end_date.date()
                
                # Convert amounts
                try:
                    total_amount = Decimal(str(total_amount))
                    remaining_amount = Decimal(str(remaining_amount)) if remaining_amount else total_amount
                    monthly_payment = Decimal(str(monthly_payment)) if monthly_payment else None
                except (ValueError, InvalidOperation) as e:
                    errors.append(f"Row {row_idx}: Invalid amount format: {str(e)}")
                    continue
                
                # Get choice values
                debt_type = ImportService._get_choice_value(
                    debt_type, Debt.DEBT_TYPE_CHOICES, 'personal_loan'
                )
                currency = ImportService._get_choice_value(
                    currency, Debt.CURRENCY_CHOICES, 'USD'
                )
                payment_schedule = ImportService._get_choice_value(
                    payment_schedule, Debt.PAYMENT_SCHEDULE_CHOICES, 'monthly'
                )
                
                # Check if debt exists
                existing_debt = None
                if debt_id and merge_strategy != 'add':
                    try:
                        existing_debt = Debt.objects.get(id=int(debt_id), user=user)
                    except (Debt.DoesNotExist, ValueError):
                        pass
                
                if existing_debt and merge_strategy != 'add':
                    # Update existing
                    existing_debt.name = name
                    existing_debt.debt_type = debt_type
                    existing_debt.total_amount = total_amount
                    existing_debt.remaining_amount = remaining_amount
                    existing_debt.monthly_payment = monthly_payment
                    existing_debt.due_date = due_date
                    existing_debt.start_date = start_date
                    existing_debt.end_date = end_date
                    existing_debt.currency = currency
                    existing_debt.payment_schedule = payment_schedule
                    existing_debt.is_active = bool(is_active)
                    existing_debt.notes = str(notes) if notes else ''
                    existing_debt.save()
                    updated += 1
                else:
                    # Create new
                    Debt.objects.create(
                        user=user,
                        name=name,
                        debt_type=debt_type,
                        total_amount=total_amount,
                        remaining_amount=remaining_amount,
                        monthly_payment=monthly_payment,
                        due_date=due_date,
                        start_date=start_date,
                        end_date=end_date,
                        currency=currency,
                        payment_schedule=payment_schedule,
                        is_active=bool(is_active),
                        notes=str(notes) if notes else ''
                    )
                    added += 1
                    
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_debt_payments_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import debt payments from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        # Skip header row
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not any(row):  # Skip empty rows
                continue
            
            try:
                # Expected columns: ID, Debt ID, Debt Name, Amount, Payment Date, Notes
                payment_id = row[0] if len(row) > 0 else None
                debt_id = row[1] if len(row) > 1 else None
                debt_name = row[2] if len(row) > 2 else None
                amount = row[3] if len(row) > 3 else None
                payment_date = row[4] if len(row) > 4 else None
                notes = row[5] if len(row) > 5 else ''
                
                if not amount or not payment_date:
                    errors.append(f"Row {row_idx}: Missing required fields (amount, payment_date)")
                    continue
                
                # Find debt
                debt = None
                if debt_id:
                    try:
                        debt = Debt.objects.get(id=int(debt_id), user=user)
                    except (Debt.DoesNotExist, ValueError):
                        pass
                
                if not debt and debt_name:
                    # Try to find by name
                    debt = Debt.objects.filter(user=user, name=debt_name).first()
                
                if not debt:
                    errors.append(f"Row {row_idx}: Debt not found (ID: {debt_id}, Name: {debt_name})")
                    continue
                
                # Convert date
                if isinstance(payment_date, str) and payment_date:
                    payment_date = datetime.strptime(payment_date, '%Y-%m-%d').date()
                elif isinstance(payment_date, datetime):
                    payment_date = payment_date.date()
                
                # Convert amount
                try:
                    amount = Decimal(str(amount))
                except (ValueError, InvalidOperation) as e:
                    errors.append(f"Row {row_idx}: Invalid amount format: {str(e)}")
                    continue
                
                # Check if payment exists
                existing_payment = None
                if payment_id and merge_strategy != 'add':
                    try:
                        existing_payment = DebtPayment.objects.get(id=int(payment_id), debt__user=user)
                    except (DebtPayment.DoesNotExist, ValueError):
                        pass
                
                if existing_payment and merge_strategy != 'add':
                    # Update existing
                    existing_payment.amount = amount
                    existing_payment.payment_date = payment_date
                    existing_payment.notes = str(notes) if notes else ''
                    existing_payment.save()
                    updated += 1
                else:
                    # Create new
                    DebtPayment.objects.create(
                        debt=debt,
                        amount=amount,
                        payment_date=payment_date,
                        notes=str(notes) if notes else ''
                    )
                    added += 1
                    
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_subscriptions_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import subscriptions from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        # Skip header row
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        
        for row_idx, row in enumerate(rows, start=2):
            if not any(row):  # Skip empty rows
                continue
            
            try:
                # Expected columns: ID, Name, Description, Amount, Currency, Category, Recurrence Type, Custom Days,
                # Start Date, End Date, Next Due Date, Is Active, Status, Auto Create Expense, Expense Category,
                # Notify Days Before, Provider Name, Provider Contact, Notes
                sub_id = row[0] if len(row) > 0 else None
                name = row[1] if len(row) > 1 else None
                description = row[2] if len(row) > 2 else ''
                amount = row[3] if len(row) > 3 else None
                currency = row[4] if len(row) > 4 else 'USD'
                category_name = row[5] if len(row) > 5 else None
                recurrence_type = row[6] if len(row) > 6 else 'monthly'
                custom_days = row[7] if len(row) > 7 else None
                start_date = row[8] if len(row) > 8 else None
                end_date = row[9] if len(row) > 9 else None
                next_due_date = row[10] if len(row) > 10 else None
                is_active = row[11] if len(row) > 11 else True
                status = row[12] if len(row) > 12 else 'active'
                auto_create_expense = row[13] if len(row) > 13 else True
                expense_category_name = row[14] if len(row) > 14 else None
                notify_days_before = row[15] if len(row) > 15 else []
                provider_name = row[16] if len(row) > 16 else ''
                provider_contact = row[17] if len(row) > 17 else ''
                notes = row[18] if len(row) > 18 else ''
                
                if not name or not amount or not start_date:
                    errors.append(f"Row {row_idx}: Missing required fields (name, amount, start_date)")
                    continue
                
                # Convert dates
                if isinstance(start_date, str) and start_date:
                    start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                elif isinstance(start_date, datetime):
                    start_date = start_date.date()
                
                if end_date:
                    if isinstance(end_date, str) and end_date:
                        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                    elif isinstance(end_date, datetime):
                        end_date = end_date.date()
                
                if next_due_date:
                    if isinstance(next_due_date, str) and next_due_date:
                        next_due_date = datetime.strptime(next_due_date, '%Y-%m-%d').date()
                    elif isinstance(next_due_date, datetime):
                        next_due_date = next_due_date.date()
                else:
                    next_due_date = start_date
                
                # Convert amount
                try:
                    amount = Decimal(str(amount))
                except (ValueError, InvalidOperation) as e:
                    errors.append(f"Row {row_idx}: Invalid amount format: {str(e)}")
                    continue
                
                # Get category
                category = None
                if category_name:
                    category = ExpenseCategory.objects.filter(user=user, name=category_name).first()
                
                # Get expense category
                expense_category = None
                if expense_category_name:
                    expense_category = ExpenseCategory.objects.filter(user=user, name=expense_category_name).first()
                
                # Convert notify_days_before
                if isinstance(notify_days_before, str):
                    try:
                        notify_days_before = json.loads(notify_days_before)
                    except:
                        notify_days_before = []
                elif not isinstance(notify_days_before, list):
                    notify_days_before = []
                
                # Check if subscription exists
                existing_sub = None
                if sub_id and merge_strategy != 'add':
                    try:
                        existing_sub = RecurringInvoice.objects.get(id=int(sub_id), user=user)
                    except (RecurringInvoice.DoesNotExist, ValueError):
                        pass
                
                if existing_sub and merge_strategy != 'add':
                    # Update existing
                    existing_sub.name = name
                    existing_sub.description = str(description) if description else ''
                    existing_sub.amount = amount
                    existing_sub.currency = currency
                    existing_sub.category = category
                    existing_sub.recurrence_type = recurrence_type
                    existing_sub.custom_days = int(custom_days) if custom_days else None
                    existing_sub.start_date = start_date
                    existing_sub.end_date = end_date
                    existing_sub.next_due_date = next_due_date
                    existing_sub.is_active = bool(is_active)
                    existing_sub.status = status
                    existing_sub.auto_create_expense = bool(auto_create_expense)
                    existing_sub.expense_category = expense_category
                    existing_sub.notify_days_before = notify_days_before
                    existing_sub.provider_name = str(provider_name) if provider_name else ''
                    existing_sub.provider_contact = str(provider_contact) if provider_contact else ''
                    existing_sub.notes = str(notes) if notes else ''
                    existing_sub.save()
                    updated += 1
                else:
                    # Create new
                    RecurringInvoice.objects.create(
                        user=user,
                        name=name,
                        description=str(description) if description else '',
                        amount=amount,
                        currency=currency,
                        category=category,
                        recurrence_type=recurrence_type,
                        custom_days=int(custom_days) if custom_days else None,
                        start_date=start_date,
                        end_date=end_date,
                        next_due_date=next_due_date,
                        is_active=bool(is_active),
                        status=status,
                        auto_create_expense=bool(auto_create_expense),
                        expense_category=expense_category,
                        notify_days_before=notify_days_before,
                        provider_name=str(provider_name) if provider_name else '',
                        provider_contact=str(provider_contact) if provider_contact else '',
                        notes=str(notes) if notes else ''
                    )
                    added += 1
                    
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        return added, updated, errors


    @staticmethod
    def _import_assets_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import assets from Excel sheet"""
        added = 0
        updated = 0
        errors = []
        
        headers = [cell.value for cell in ws[1]]
        
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            try:
                if not row[0]:  # Skip empty rows
                    continue
                
                asset_id = row[0]
                name = row[1] if len(row) > 1 else ''
                description = row[2] if len(row) > 2 else ''
                asset_type_name = row[3] if len(row) > 3 else ''
                purchase_date = ImportService._parse_date(row[4]) if len(row) > 4 and row[4] else None
                purchase_price = Decimal(str(row[5])) if len(row) > 5 and row[5] else Decimal('0')
                currency = row[6] if len(row) > 6 else 'USD'
                purchase_source = row[7] if len(row) > 7 else ''
                current_value = Decimal(str(row[8])) if len(row) > 8 else purchase_price
                location = row[9] if len(row) > 9 else ''
                serial_number = row[10] if len(row) > 10 else ''
                status = row[11] if len(row) > 11 else 'active'
                warranty_expiry = ImportService._parse_date(row[12]) if len(row) > 12 and row[12] else None
                linked_debt_name = row[13] if len(row) > 13 else ''
                
                if not name or not purchase_date:
                    errors.append(f"Row {row_idx}: Missing required fields (name, purchase_date)")
                    continue
                
                # Get asset type
                asset_type = None
                if asset_type_name:
                    asset_type = AssetType.objects.filter(user=user, name=asset_type_name).first()
                    if not asset_type:
                        asset_type = AssetType.objects.create(user=user, name=asset_type_name)
                
                # Get linked debt
                linked_debt = None
                if linked_debt_name:
                    linked_debt = Debt.objects.filter(user=user, name=linked_debt_name).first()
                
                existing = None
                if asset_id:
                    try:
                        existing = Asset.objects.get(id=asset_id, user=user)
                    except Asset.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = Asset.objects.filter(user=user, name=name, purchase_date=purchase_date).first()
                
                if existing and merge_strategy != 'add':
                    existing.name = name
                    existing.description = description
                    existing.asset_type = asset_type
                    existing.purchase_date = purchase_date
                    existing.purchase_price = purchase_price
                    existing.currency = currency
                    existing.purchase_source = purchase_source
                    existing.current_value = current_value
                    existing.location = location
                    existing.serial_number = serial_number
                    existing.status = status
                    existing.warranty_expiry = warranty_expiry
                    existing.linked_debt = linked_debt
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    Asset.objects.create(
                        user=user, name=name, description=description, asset_type=asset_type,
                        purchase_date=purchase_date, purchase_price=purchase_price, currency=currency,
                        purchase_source=purchase_source, current_value=current_value, location=location,
                        serial_number=serial_number, status=status, warranty_expiry=warranty_expiry,
                        linked_debt=linked_debt
                    )
                    added += 1
                    
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_assets_from_json(user: User, assets_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import assets from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in assets_data:
            try:
                asset_id = item.get('id')
                name = item.get('name', '')
                description = item.get('description', '')
                asset_type_id = item.get('asset_type_id')
                purchase_date = ImportService._parse_date(item.get('purchase_date')) if item.get('purchase_date') else None
                purchase_price = Decimal(str(item.get('purchase_price', 0)))
                currency = item.get('currency', 'USD')
                purchase_source = item.get('purchase_source', '')
                current_value = Decimal(str(item.get('current_value', purchase_price)))
                location = item.get('location', '')
                serial_number = item.get('serial_number', '')
                status = item.get('status', 'active')
                warranty_expiry = ImportService._parse_date(item.get('warranty_expiry')) if item.get('warranty_expiry') else None
                linked_debt_id = item.get('linked_debt_id')
                
                if not name or not purchase_date:
                    errors.append(f"Asset import error: Missing required fields (name, purchase_date)")
                    continue
                
                # Get asset type
                asset_type = None
                if asset_type_id:
                    try:
                        asset_type = AssetType.objects.get(id=asset_type_id, user=user)
                    except AssetType.DoesNotExist:
                        pass
                
                # Get linked debt
                linked_debt = None
                if linked_debt_id:
                    try:
                        linked_debt = Debt.objects.get(id=linked_debt_id, user=user)
                    except Debt.DoesNotExist:
                        pass
                
                existing = None
                if asset_id:
                    try:
                        existing = Asset.objects.get(id=asset_id, user=user)
                    except Asset.DoesNotExist:
                        pass
                
                if not existing and merge_strategy != 'replace':
                    existing = Asset.objects.filter(user=user, name=name, purchase_date=purchase_date).first()
                
                if existing and merge_strategy != 'add':
                    existing.name = name
                    existing.description = description
                    existing.asset_type = asset_type
                    existing.purchase_date = purchase_date
                    existing.purchase_price = purchase_price
                    existing.currency = currency
                    existing.purchase_source = purchase_source
                    existing.current_value = current_value
                    existing.location = location
                    existing.serial_number = serial_number
                    existing.status = status
                    existing.warranty_expiry = warranty_expiry
                    existing.linked_debt = linked_debt
                    existing.save()
                    updated += 1
                elif merge_strategy != 'replace':
                    Asset.objects.create(
                        user=user, name=name, description=description, asset_type=asset_type,
                        purchase_date=purchase_date, purchase_price=purchase_price, currency=currency,
                        purchase_source=purchase_source, current_value=current_value, location=location,
                        serial_number=serial_number, status=status, warranty_expiry=warranty_expiry,
                        linked_debt=linked_debt
                    )
                    added += 1
                    
            except Exception as e:
                errors.append(f"Asset import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_asset_value_history_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import asset value history from Excel"""
        added = 0
        updated = 0
        errors = []
        
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            try:
                if not row[0]:
                    continue
                
                asset_id = row[2] if len(row) > 2 else None
                value_date = ImportService._parse_date(row[3]) if len(row) > 3 and row[3] else None
                value = Decimal(str(row[4])) if len(row) > 4 and row[4] else Decimal('0')
                currency = row[5] if len(row) > 5 else 'USD'
                change_reason = row[6] if len(row) > 6 else 'manual'
                notes = row[7] if len(row) > 7 else ''
                
                if not asset_id or not value_date:
                    errors.append(f"Row {row_idx}: Missing required fields")
                    continue
                
                try:
                    asset = Asset.objects.get(id=asset_id, user=user)
                except Asset.DoesNotExist:
                    errors.append(f"Row {row_idx}: Asset not found")
                    continue
                
                AssetValueHistory.objects.create(
                    asset=asset, value_date=value_date, value=value,
                    currency=currency, change_reason=change_reason, notes=notes
                )
                added += 1
                
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_asset_value_history_from_json(user: User, history_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import asset value history from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in history_data:
            try:
                asset_id = item.get('asset')
                value_date = ImportService._parse_date(item.get('value_date')) if item.get('value_date') else None
                value = Decimal(str(item.get('value', 0)))
                currency = item.get('currency', 'USD')
                change_reason = item.get('change_reason', 'manual')
                notes = item.get('notes', '')
                
                if not asset_id or not value_date:
                    errors.append(f"Value history import error: Missing required fields")
                    continue
                
                try:
                    asset = Asset.objects.get(id=asset_id, user=user)
                except Asset.DoesNotExist:
                    errors.append(f"Value history import error: Asset not found")
                    continue
                
                AssetValueHistory.objects.create(
                    asset=asset, value_date=value_date, value=value,
                    currency=currency, change_reason=change_reason, notes=notes
                )
                added += 1
                
            except Exception as e:
                errors.append(f"Value history import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_asset_maintenance_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import asset maintenance from Excel"""
        added = 0
        updated = 0
        errors = []
        
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            try:
                if not row[0]:
                    continue
                
                asset_id = row[1] if len(row) > 1 else None
                maintenance_date = ImportService._parse_date(row[3]) if len(row) > 3 and row[3] else None
                maintenance_type = row[4] if len(row) > 4 else 'routine'
                cost = Decimal(str(row[5])) if len(row) > 5 and row[5] else Decimal('0')
                currency = row[6] if len(row) > 6 else 'USD'
                description = row[7] if len(row) > 7 else ''
                service_provider = row[8] if len(row) > 8 else ''
                warranty_covered = bool(row[9]) if len(row) > 9 else False
                next_maintenance_date = ImportService._parse_date(row[10]) if len(row) > 10 and row[10] else None
                
                if not asset_id or not maintenance_date:
                    errors.append(f"Row {row_idx}: Missing required fields")
                    continue
                
                try:
                    asset = Asset.objects.get(id=asset_id, user=user)
                except Asset.DoesNotExist:
                    errors.append(f"Row {row_idx}: Asset not found")
                    continue
                
                AssetMaintenance.objects.create(
                    asset=asset, maintenance_date=maintenance_date, maintenance_type=maintenance_type,
                    cost=cost, currency=currency, description=description, service_provider=service_provider,
                    warranty_covered=warranty_covered, next_maintenance_date=next_maintenance_date
                )
                added += 1
                
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_asset_maintenance_from_json(user: User, maintenance_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import asset maintenance from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in maintenance_data:
            try:
                asset_id = item.get('asset')
                maintenance_date = ImportService._parse_date(item.get('maintenance_date')) if item.get('maintenance_date') else None
                maintenance_type = item.get('maintenance_type', 'routine')
                cost = Decimal(str(item.get('cost', 0)))
                currency = item.get('currency', 'USD')
                description = item.get('description', '')
                service_provider = item.get('service_provider', '')
                warranty_covered = item.get('warranty_covered', False)
                next_maintenance_date = ImportService._parse_date(item.get('next_maintenance_date')) if item.get('next_maintenance_date') else None
                
                if not asset_id or not maintenance_date:
                    errors.append(f"Maintenance import error: Missing required fields")
                    continue
                
                try:
                    asset = Asset.objects.get(id=asset_id, user=user)
                except Asset.DoesNotExist:
                    errors.append(f"Maintenance import error: Asset not found")
                    continue
                
                AssetMaintenance.objects.create(
                    asset=asset, maintenance_date=maintenance_date, maintenance_type=maintenance_type,
                    cost=cost, currency=currency, description=description, service_provider=service_provider,
                    warranty_covered=warranty_covered, next_maintenance_date=next_maintenance_date
                )
                added += 1
                
            except Exception as e:
                errors.append(f"Maintenance import error: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_asset_insurance_from_excel(user: User, ws, merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import asset insurance from Excel"""
        added = 0
        updated = 0
        errors = []
        
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            try:
                if not row[0]:
                    continue
                
                asset_id = row[1] if len(row) > 1 else None
                insurance_provider = row[3] if len(row) > 3 else ''
                policy_number = row[4] if len(row) > 4 else ''
                coverage_amount = Decimal(str(row[5])) if len(row) > 5 and row[5] else Decimal('0')
                premium_amount = Decimal(str(row[6])) if len(row) > 6 and row[6] else Decimal('0')
                premium_frequency = row[7] if len(row) > 7 else 'yearly'
                start_date = ImportService._parse_date(row[8]) if len(row) > 8 and row[8] else None
                expiry_date = ImportService._parse_date(row[9]) if len(row) > 9 and row[9] else None
                is_active = bool(row[10]) if len(row) > 10 else True
                notes = row[11] if len(row) > 11 else ''
                
                if not asset_id or not insurance_provider or not start_date or not expiry_date:
                    errors.append(f"Row {row_idx}: Missing required fields")
                    continue
                
                try:
                    asset = Asset.objects.get(id=asset_id, user=user)
                except Asset.DoesNotExist:
                    errors.append(f"Row {row_idx}: Asset not found")
                    continue
                
                AssetInsurance.objects.create(
                    asset=asset, insurance_provider=insurance_provider, policy_number=policy_number,
                    coverage_amount=coverage_amount, premium_amount=premium_amount,
                    premium_frequency=premium_frequency, start_date=start_date, expiry_date=expiry_date,
                    is_active=is_active, notes=notes
                )
                added += 1
                
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        return added, updated, errors
    
    @staticmethod
    def _import_asset_insurance_from_json(user: User, insurance_data: List[Dict], merge_strategy: str) -> Tuple[int, int, List[str]]:
        """Import asset insurance from JSON"""
        added = 0
        updated = 0
        errors = []
        
        for item in insurance_data:
            try:
                asset_id = item.get('asset')
                insurance_provider = item.get('insurance_provider', '')
                policy_number = item.get('policy_number', '')
                coverage_amount = Decimal(str(item.get('coverage_amount', 0)))
                premium_amount = Decimal(str(item.get('premium_amount', 0)))
                premium_frequency = item.get('premium_frequency', 'yearly')
                start_date = ImportService._parse_date(item.get('start_date')) if item.get('start_date') else None
                expiry_date = ImportService._parse_date(item.get('expiry_date')) if item.get('expiry_date') else None
                is_active = item.get('is_active', True)
                notes = item.get('notes', '')
                
                if not asset_id or not insurance_provider or not start_date or not expiry_date:
                    errors.append(f"Insurance import error: Missing required fields")
                    continue
                
                try:
                    asset = Asset.objects.get(id=asset_id, user=user)
                except Asset.DoesNotExist:
                    errors.append(f"Insurance import error: Asset not found")
                    continue
                
                AssetInsurance.objects.create(
                    asset=asset, insurance_provider=insurance_provider, policy_number=policy_number,
                    coverage_amount=coverage_amount, premium_amount=premium_amount,
                    premium_frequency=premium_frequency, start_date=start_date, expiry_date=expiry_date,
                    is_active=is_active, notes=notes
                )
                added += 1
                
            except Exception as e:
                errors.append(f"Insurance import error: {str(e)}")
        
        return added, updated, errors
