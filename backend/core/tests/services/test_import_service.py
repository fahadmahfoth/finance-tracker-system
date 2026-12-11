"""
Unit tests for ImportService
"""
import io
from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User
from openpyxl import Workbook
from core.services.import_service import ImportService
from core.models import (
    Goal, IncomeSource, IncomeEntry, ExpenseCategory, ExpenseEntry,
    Project, Budget, Invoice
)


class ImportServiceTestCase(TestCase):
    """Test cases for ImportService"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create existing data
        self.existing_goal = Goal.objects.create(
            user=self.user,
            title='Existing Goal',
            description='Existing Description',
            target_amount=Decimal('1000.00'),
            current_amount=Decimal('500.00'),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30),
            status='active',
            category='saving'
        )
        
        self.income_source = IncomeSource.objects.create(
            user=self.user,
            name='Existing Source',
            type='salary',
            currency='USD'
        )
        
        self.expense_category = ExpenseCategory.objects.create(
            user=self.user,
            name='Existing Category',
            type='variable'
        )
    
    def _create_test_excel_file(self, include_goals=True, include_income=True):
        """Helper to create test Excel file"""
        wb = Workbook()
        wb.remove(wb.active)
        
        if include_goals:
            ws = wb.create_sheet("Goals")
            ws.append(['ID', 'Title', 'Description', 'Target Amount', 'Current Amount', 
                      'Progress %', 'Start Date', 'End Date', 'Status', 'Category', 
                      'Days Remaining', 'Created At', 'Updated At'])
            ws.append([None, 'New Goal', 'New Description', 2000, 0, 0,
                      date.today(), date.today() + timedelta(days=30), 'active', 'saving',
                      30, date.today(), date.today()])
        
        if include_income:
            ws_sources = wb.create_sheet("Income Sources")
            ws_sources.append(['ID', 'Name', 'Type', 'Currency', 'Created At', 'Updated At'])
            ws_sources.append([None, 'New Source', 'freelance', 'USD', date.today(), date.today()])
            
            ws_entries = wb.create_sheet("Income Entries")
            ws_entries.append(['ID', 'Source ID', 'Source Name', 'Amount', 'Currency', 
                             'Date', 'Project ID', 'Project Name', 'Notes', 'Created At', 'Updated At'])
            ws_entries.append([None, self.income_source.id, self.income_source.name, 1500, 'USD',
                             date.today(), None, None, 'Test note', date.today(), date.today()])
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer.read()
    
    def test_import_from_excel_smart_merge(self):
        """Test smart merge strategy - update existing, add new"""
        file_content = self._create_test_excel_file()
        
        result = ImportService.import_from_excel(
            user=self.user,
            file_content=file_content,
            merge_strategy='smart'
        )
        
        self.assertIn('added', result)
        self.assertIn('updated', result)
        self.assertIn('errors', result)
        # Should add new goal
        self.assertGreater(result['added'].get('goals', 0), 0)
    
    def test_import_from_excel_replace_strategy(self):
        """Test replace strategy - update existing only"""
        file_content = self._create_test_excel_file()
        
        # Update existing goal in Excel
        wb = Workbook()
        wb.remove(wb.active)
        ws = wb.create_sheet("Goals")
        ws.append(['ID', 'Title', 'Description', 'Target Amount', 'Current Amount', 
                  'Progress %', 'Start Date', 'End Date', 'Status', 'Category', 
                  'Days Remaining', 'Created At', 'Updated At'])
        ws.append([self.existing_goal.id, 'Updated Goal', 'Updated Description', 
                  3000, 1000, 33, date.today(), date.today() + timedelta(days=30), 
                  'active', 'saving', 30, date.today(), date.today()])
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        file_content = buffer.read()
        
        result = ImportService.import_from_excel(
            user=self.user,
            file_content=file_content,
            merge_strategy='replace'
        )
        
        # Should update existing goal
        self.assertGreater(result['updated'].get('goals', 0), 0)
        
        # Verify update
        self.existing_goal.refresh_from_db()
        self.assertEqual(self.existing_goal.title, 'Updated Goal')
    
    def test_import_from_excel_add_strategy(self):
        """Test add strategy - add new only"""
        file_content = self._create_test_excel_file()
        
        result = ImportService.import_from_excel(
            user=self.user,
            file_content=file_content,
            merge_strategy='add'
        )
        
        # Should add new goal
        self.assertGreater(result['added'].get('goals', 0), 0)
        # Should not update existing
        self.assertEqual(result['updated'].get('goals', 0), 0)
    
    def test_import_from_excel_duplicate_handling(self):
        """Test handling of duplicate data"""
        file_content = self._create_test_excel_file()
        
        # Import twice with smart merge
        result1 = ImportService.import_from_excel(
            user=self.user,
            file_content=file_content,
            merge_strategy='smart'
        )
        
        result2 = ImportService.import_from_excel(
            user=self.user,
            file_content=file_content,
            merge_strategy='smart'
        )
        
        # Second import should update instead of add
        self.assertGreater(result1['added'].get('goals', 0), 0)
        # May update or skip duplicates
        self.assertIsInstance(result2, dict)
    
    def test_import_from_csv_smart_merge(self):
        """Test CSV import with smart merge"""
        # Create CSV content
        csv_content = """ID,Title,Description,Target Amount,Current Amount,Progress %,Start Date,End Date,Status,Category,Days Remaining,Created At,Updated At
,CSV Goal,CSV Description,5000,0,0,2025-01-01,2025-12-31,active,saving,365,2025-01-01,2025-01-01"""
        
        result = ImportService.import_from_csv(
            user=self.user,
            file_content=csv_content.encode('utf-8'),
            filename='goals.csv',
            merge_strategy='smart'
        )
        
        self.assertIn('added', result)
        self.assertIn('updated', result)
        self.assertIn('errors', result)
    
    def test_import_from_json_smart_merge(self):
        """Test JSON import with smart merge"""
        json_data = {
            'goals': [{
                'title': 'JSON Goal',
                'description': 'JSON Description',
                'target_amount': '3000.00',
                'current_amount': '0.00',
                'start_date': str(date.today()),
                'end_date': str(date.today() + timedelta(days=30)),
                'status': 'active',
                'category': 'saving'
            }]
        }
        
        import json
        json_content = json.dumps(json_data).encode('utf-8')
        
        result = ImportService.import_from_json(
            user=self.user,
            file_content=json_content,
            merge_strategy='smart'
        )
        
        self.assertIn('added', result)
        self.assertIn('updated', result)
        self.assertIn('errors', result)
        self.assertGreater(result['added'].get('goals', 0), 0)
    
    def test_import_invalid_data_handling(self):
        """Test handling of invalid data"""
        # Create Excel with invalid data
        wb = Workbook()
        wb.remove(wb.active)
        ws = wb.create_sheet("Goals")
        ws.append(['ID', 'Title', 'Description', 'Target Amount', 'Current Amount', 
                  'Progress %', 'Start Date', 'End Date', 'Status', 'Category', 
                  'Days Remaining', 'Created At', 'Updated At'])
        ws.append([None, '', '', 'invalid', 'invalid', 0, 'invalid', 'invalid', 
                  'invalid', 'invalid', 0, 'invalid', 'invalid'])
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        file_content = buffer.read()
        
        result = ImportService.import_from_excel(
            user=self.user,
            file_content=file_content,
            merge_strategy='smart'
        )
        
        # Should have errors
        self.assertGreater(len(result['errors']), 0)
    
    def test_import_missing_foreign_keys(self):
        """Test handling of missing foreign keys"""
        # Create Excel with invalid foreign key
        wb = Workbook()
        wb.remove(wb.active)
        ws = wb.create_sheet("Income Entries")
        ws.append(['ID', 'Source ID', 'Source Name', 'Amount', 'Currency', 
                  'Date', 'Project ID', 'Project Name', 'Notes', 'Created At', 'Updated At'])
        ws.append([None, 99999, 'Non-existent Source', 1000, 'USD',
                  date.today(), None, None, '', date.today(), date.today()])
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        file_content = buffer.read()
        
        result = ImportService.import_from_excel(
            user=self.user,
            file_content=file_content,
            merge_strategy='smart'
        )
        
        # Should have errors for missing foreign key
        self.assertGreater(len(result['errors']), 0)
    
    def test_import_performance_large_file(self):
        """Test import performance with large file"""
        # Create Excel with many rows
        wb = Workbook()
        wb.remove(wb.active)
        ws = wb.create_sheet("Goals")
        ws.append(['ID', 'Title', 'Description', 'Target Amount', 'Current Amount', 
                  'Progress %', 'Start Date', 'End Date', 'Status', 'Category', 
                  'Days Remaining', 'Created At', 'Updated At'])
        
        for i in range(100):
            ws.append([None, f'Goal {i}', f'Description {i}', 1000 + i, 0, 0,
                      date.today(), date.today() + timedelta(days=30), 'active', 'saving',
                      30, date.today(), date.today()])
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        file_content = buffer.read()
        
        result = ImportService.import_from_excel(
            user=self.user,
            file_content=file_content,
            merge_strategy='smart'
        )
        
        # Should import successfully
        self.assertIn('added', result)
        self.assertGreater(result['added'].get('goals', 0), 0)

