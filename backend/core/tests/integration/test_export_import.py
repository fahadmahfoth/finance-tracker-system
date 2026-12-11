"""
Integration tests for export and import functionality
"""
import io
import json
import zipfile
from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from openpyxl import load_workbook
from core.services.export_service import ExportService
from core.services.import_service import ImportService
from core.models import (
    Goal, IncomeSource, IncomeEntry, ExpenseCategory, ExpenseEntry,
    Project, Budget
)


class ExportImportIntegrationTestCase(TestCase):
    """Integration tests for export and import roundtrip"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        
        # Create comprehensive test data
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
    
    def test_export_then_import_excel_roundtrip(self):
        """Test exporting to Excel then importing back"""
        # Export data
        excel_buffer = ExportService.export_to_excel(
            user=self.user,
            include_goals=True,
            include_income=True,
            include_expenses=True,
            include_budgets=True
        )
        
        file_content = excel_buffer.read()
        self.assertGreater(len(file_content), 0)
        
        # Create new user to import into
        new_user = User.objects.create_user(
            username='newuser',
            email='new@example.com',
            password='testpass123'
        )
        
        # Import data
        result = ImportService.import_from_excel(
            user=new_user,
            file_content=file_content,
            merge_strategy='smart'
        )
        
        # Verify import results
        self.assertIn('added', result)
        self.assertIn('updated', result)
        self.assertGreater(result['added'].get('goals', 0), 0)
        
        # Verify data integrity
        imported_goals = Goal.objects.filter(user=new_user)
        self.assertGreater(imported_goals.count(), 0)
    
    def test_export_then_import_csv_roundtrip(self):
        """Test exporting to CSV then importing back"""
        # Export data
        csv_files = ExportService.export_to_csv(
            user=self.user,
            include_goals=True,
            include_income=True,
            separate_files=True
        )
        
        self.assertGreater(len(csv_files), 0)
        
        # For CSV, we'd need to test individual file imports
        # This is a simplified test
        if 'goals' in csv_files:
            csv_content = csv_files['goals'].getvalue()
            self.assertGreater(len(csv_content), 0)
    
    def test_export_then_import_json_roundtrip(self):
        """Test exporting to JSON then importing back"""
        # Export data
        json_data = ExportService.export_to_json(
            user=self.user,
            include_goals=True,
            include_income=True,
            include_expenses=True,
            include_budgets=True
        )
        
        self.assertIn('goals', json_data)
        self.assertIn('income_sources', json_data)
        
        # Create new user to import into
        new_user = User.objects.create_user(
            username='newuser2',
            email='new2@example.com',
            password='testpass123'
        )
        
        # Import data
        json_content = json.dumps(json_data).encode('utf-8')
        result = ImportService.import_from_json(
            user=new_user,
            file_content=json_content,
            merge_strategy='smart'
        )
        
        # Verify import results
        self.assertIn('added', result)
        self.assertGreater(result['added'].get('goals', 0), 0)
        
        # Verify data integrity
        imported_goals = Goal.objects.filter(user=new_user)
        self.assertGreater(imported_goals.count(), 0)
    
    def test_export_import_data_integrity(self):
        """Test that exported and imported data maintains integrity"""
        # Export
        json_data = ExportService.export_to_json(
            user=self.user,
            include_goals=True
        )
        
        original_goal_count = Goal.objects.filter(user=self.user).count()
        
        # Create new user and import
        new_user = User.objects.create_user(
            username='integrityuser',
            email='integrity@example.com',
            password='testpass123'
        )
        
        json_content = json.dumps(json_data).encode('utf-8')
        result = ImportService.import_from_json(
            user=new_user,
            file_content=json_content,
            merge_strategy='smart'
        )
        
        # Verify goal count matches
        imported_goal_count = Goal.objects.filter(user=new_user).count()
        self.assertEqual(imported_goal_count, original_goal_count)
        
        # Verify goal data matches
        imported_goal = Goal.objects.filter(user=new_user).first()
        self.assertIsNotNone(imported_goal)
        self.assertEqual(imported_goal.title, self.goal.title)
        self.assertEqual(imported_goal.target_amount, self.goal.target_amount)
    
    def test_export_import_with_authentication(self):
        """Test export and import endpoints require authentication"""
        # Test export without auth
        client = APIClient()
        response = client.get('/api/data/export/?format=json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
        # Test import without auth
        response = client.post('/api/data/import/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_export_import_large_dataset(self):
        """Test export and import with large dataset"""
        # Create large dataset
        for i in range(50):
            Goal.objects.create(
                user=self.user,
                title=f'Goal {i}',
                description=f'Description {i}',
                target_amount=Decimal(f'{1000 + i}.00'),
                current_amount=Decimal('0.00'),
                start_date=date.today(),
                end_date=date.today() + timedelta(days=30),
                status='active',
                category='saving'
            )
        
        # Export
        excel_buffer = ExportService.export_to_excel(
            user=self.user,
            include_goals=True
        )
        
        file_content = excel_buffer.read()
        self.assertGreater(len(file_content), 0)
        
        # Import into new user
        new_user = User.objects.create_user(
            username='largeuser',
            email='large@example.com',
            password='testpass123'
        )
        
        result = ImportService.import_from_excel(
            user=new_user,
            file_content=file_content,
            merge_strategy='smart'
        )
        
        # Verify all goals imported
        self.assertGreaterEqual(result['added'].get('goals', 0), 50)
    
    def test_export_import_multiple_users(self):
        """Test that export/import is user-specific"""
        # Create second user with different data
        user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='testpass123'
        )
        
        Goal.objects.create(
            user=user2,
            title='User2 Goal',
            description='User2 Description',
            target_amount=Decimal('2000.00'),
            current_amount=Decimal('0.00'),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30),
            status='active',
            category='saving'
        )
        
        # Export user1 data
        json_data = ExportService.export_to_json(
            user=self.user,
            include_goals=True
        )
        
        # Import into user2 (should add, not replace user2's data)
        original_user2_goals = Goal.objects.filter(user=user2).count()
        
        json_content = json.dumps(json_data).encode('utf-8')
        result = ImportService.import_from_json(
            user=user2,
            file_content=json_content,
            merge_strategy='smart'
        )
        
        # User2 should have both their original goal and imported goal
        final_user2_goals = Goal.objects.filter(user=user2).count()
        self.assertGreater(final_user2_goals, original_user2_goals)
    
    def test_export_import_currency_conversion(self):
        """Test export/import with different currencies"""
        # Create entry with different currency
        IncomeEntry.objects.create(
            user=self.user,
            source=self.income_source,
            amount=Decimal('1000.00'),
            currency='EUR',
            date=date.today()
        )
        
        # Export
        json_data = ExportService.export_to_json(
            user=self.user,
            include_income=True
        )
        
        # Verify currency is preserved
        self.assertIn('income_entries', json_data)
        eur_entry = next((e for e in json_data['income_entries'] if e.get('currency') == 'EUR'), None)
        self.assertIsNotNone(eur_entry)
        self.assertEqual(eur_entry['currency'], 'EUR')
        
        # Import into new user
        new_user = User.objects.create_user(
            username='currencyuser',
            email='currency@example.com',
            password='testpass123'
        )
        
        json_content = json.dumps(json_data).encode('utf-8')
        result = ImportService.import_from_json(
            user=new_user,
            file_content=json_content,
            merge_strategy='smart'
        )
        
        # Verify currency preserved
        imported_entry = IncomeEntry.objects.filter(user=new_user, currency='EUR').first()
        self.assertIsNotNone(imported_entry)
        self.assertEqual(imported_entry.currency, 'EUR')

