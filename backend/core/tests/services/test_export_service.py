"""
Unit tests for ExportService
"""
import io
from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User
from core.services.export_service import ExportService
from core.models import (
    Goal, IncomeSource, IncomeEntry, ExpenseCategory, ExpenseEntry,
    Project, Budget, Invoice
)


class ExportServiceTestCase(TestCase):
    """Test cases for ExportService"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create test data
        self.goal = Goal.objects.create(
            user=self.user,
            title='Test Goal',
            description='Test Description',
            target_amount=Decimal('1000.00'),
            current_amount=Decimal('500.00'),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30),
            status='active',
            category='saving'
        )
        
        self.income_source = IncomeSource.objects.create(
            user=self.user,
            name='Test Source',
            type='salary',
            currency='USD'
        )
        
        self.income_entry = IncomeEntry.objects.create(
            user=self.user,
            source=self.income_source,
            amount=Decimal('1000.00'),
            currency='USD',
            date=date.today()
        )
        
        self.expense_category = ExpenseCategory.objects.create(
            user=self.user,
            name='Test Category',
            type='variable'
        )
        
        self.expense_entry = ExpenseEntry.objects.create(
            user=self.user,
            category=self.expense_category,
            amount=Decimal('100.00'),
            currency='USD',
            date=date.today()
        )
        
        self.budget = Budget.objects.create(
            user=self.user,
            name='Test Budget',
            amount=Decimal('500.00'),
            currency='USD',
            period='monthly',
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30),
            is_active=True
        )
        
        self.project = Project.objects.create(
            user=self.user,
            client_name='Test Client',
            title='Test Project',
            budget=Decimal('5000.00'),
            cost_estimate=Decimal('4000.00'),
            status='active'
        )
    
    def test_export_to_excel_all_data_types(self):
        """Test exporting all data types to Excel"""
        excel_buffer = ExportService.export_to_excel(
            user=self.user,
            include_goals=True,
            include_income=True,
            include_expenses=True,
            include_budgets=True,
            include_invoices=True,
            include_projects=True,
            include_reports=False
        )
        
        self.assertIsInstance(excel_buffer, io.BytesIO)
        self.assertGreater(excel_buffer.getvalue().__len__(), 0)
    
    def test_export_to_excel_with_date_range(self):
        """Test exporting with date range filter"""
        date_from = date.today() - timedelta(days=7)
        date_to = date.today()
        
        excel_buffer = ExportService.export_to_excel(
            user=self.user,
            include_goals=True,
            include_income=True,
            include_expenses=True,
            date_from=date_from,
            date_to=date_to
        )
        
        self.assertIsInstance(excel_buffer, io.BytesIO)
        self.assertGreater(excel_buffer.getvalue().__len__(), 0)
    
    def test_export_to_excel_empty_data(self):
        """Test exporting when user has no data"""
        new_user = User.objects.create_user(
            username='emptyuser',
            email='empty@example.com',
            password='testpass123'
        )
        
        excel_buffer = ExportService.export_to_excel(
            user=new_user,
            include_goals=True,
            include_income=True,
            include_expenses=True
        )
        
        self.assertIsInstance(excel_buffer, io.BytesIO)
        # Should still create file even with no data
    
    def test_export_to_excel_validation_error(self):
        """Test validation errors in export"""
        # Test invalid date range
        with self.assertRaises(ValueError):
            ExportService.export_to_excel(
                user=self.user,
                date_from=date.today(),
                date_to=date.today() - timedelta(days=1)
            )
        
        # Test no data selected
        with self.assertRaises(ValueError):
            ExportService.export_to_excel(
                user=self.user,
                include_goals=False,
                include_income=False,
                include_expenses=False,
                include_budgets=False,
                include_invoices=False,
                include_projects=False,
                include_reports=False,
                include_debts=False,
                include_subscriptions=False,
                include_assets=False,
            )
    
    def test_export_to_csv_all_data_types(self):
        """Test exporting all data types to CSV"""
        csv_files = ExportService.export_to_csv(
            user=self.user,
            include_goals=True,
            include_income=True,
            include_expenses=True,
            include_budgets=True,
            include_invoices=True,
            include_projects=True,
            separate_files=True
        )
        
        self.assertIsInstance(csv_files, dict)
        self.assertGreater(len(csv_files), 0)
        self.assertIn('goals', csv_files)
        self.assertIn('income_entries', csv_files)
        self.assertIn('expense_entries', csv_files)
    
    def test_export_to_csv_separate_files(self):
        """Test CSV export with separate files"""
        csv_files = ExportService.export_to_csv(
            user=self.user,
            include_goals=True,
            include_income=True,
            separate_files=True
        )
        
        self.assertIsInstance(csv_files, dict)
        self.assertIn('goals', csv_files)
        self.assertIn('income_sources', csv_files)
        self.assertIn('income_entries', csv_files)
    
    def test_export_to_json_all_data_types(self):
        """Test exporting all data types to JSON"""
        data = ExportService.export_to_json(
            user=self.user,
            include_goals=True,
            include_income=True,
            include_expenses=True,
            include_budgets=True,
            include_invoices=True,
            include_projects=True
        )
        
        self.assertIsInstance(data, dict)
        self.assertIn('exported_at', data)
        self.assertIn('user', data)
        self.assertIn('goals', data)
        self.assertIn('income_sources', data)
        self.assertIn('income_entries', data)
    
    def test_export_to_json_date_range(self):
        """Test JSON export with date range"""
        date_from = date.today() - timedelta(days=7)
        date_to = date.today()
        
        data = ExportService.export_to_json(
            user=self.user,
            include_goals=True,
            include_income=True,
            date_from=date_from,
            date_to=date_to
        )
        
        self.assertIsInstance(data, dict)
        self.assertIn('goals', data)
        self.assertIn('income_entries', data)
    
    def test_export_to_json_validation_error(self):
        """Test validation errors in JSON export"""
        # Test invalid date range
        with self.assertRaises(ValueError):
            ExportService.export_to_json(
                user=self.user,
                date_from=date.today(),
                date_to=date.today() - timedelta(days=1)
            )
        
        # Test no data selected
        with self.assertRaises(ValueError):
            ExportService.export_to_json(
                user=self.user,
                include_goals=False,
                include_income=False,
                include_expenses=False,
                include_budgets=False,
                include_invoices=False,
                include_projects=False,
                include_reports=False,
                include_debts=False,
                include_subscriptions=False,
                include_assets=False,
            )
    
    def test_export_performance_large_dataset(self):
        """Test export performance with large dataset"""
        # Create multiple entries
        for i in range(100):
            IncomeEntry.objects.create(
                user=self.user,
                source=self.income_source,
                amount=Decimal(f'{100 + i}.00'),
                currency='USD',
                date=date.today() - timedelta(days=i)
            )
        
        # Should complete without errors
        excel_buffer = ExportService.export_to_excel(
            user=self.user,
            include_income=True
        )
        
        self.assertIsInstance(excel_buffer, io.BytesIO)
        self.assertGreater(excel_buffer.getvalue().__len__(), 0)

