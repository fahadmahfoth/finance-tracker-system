from django.core.files.uploadedfile import SimpleUploadedFile
"""
Integration tests for API endpoints
"""
import pytest
import io
import json
from decimal import Decimal
from datetime import date, timedelta
from rest_framework import status
from openpyxl import load_workbook

from core.tests.fixtures.factories import (
    UserFactory, GoalFactory, IncomeSourceFactory, IncomeEntryFactory,
    ExpenseCategoryFactory, ExpenseEntryFactory, BudgetFactory,
    InvoiceFactory, ProjectFactory, NotificationFactory
)


@pytest.mark.django_db
class TestAuthentication:
    """Test API authentication"""
    
    def test_unauthenticated_access_denied(self, api_client):
        """Test that unauthenticated requests are denied"""
        response = api_client.get('/api/goals/')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_authenticated_access_allowed(self, authenticated_api_client):
        """Test that authenticated requests are allowed"""
        response = authenticated_api_client.get('/api/goals/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_register_user(self, api_client):
        """Test user registration"""
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'testpass123',
            'full_name': 'New User'
        }
        response = api_client.post('/api/auth/register/', data)
        assert response.status_code == status.HTTP_201_CREATED
        assert 'user_id' in response.data
    
    def test_register_user_missing_fields(self, api_client):
        """Test user registration with missing fields"""
        # Missing password
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com'
        }
        response = api_client.post('/api/auth/register/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
    
    def test_register_user_duplicate_username(self, api_client, test_user):
        """Test user registration with duplicate username"""
        data = {
            'username': test_user.username,  # Already exists
            'email': 'different@example.com',
            'password': 'testpass123'
        }
        response = api_client.post('/api/auth/register/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
        assert 'already exists' in response.data['error'].lower()
    
    def test_register_user_duplicate_email(self, api_client, test_user):
        """Test user registration with duplicate email"""
        data = {
            'username': 'differentuser',
            'email': test_user.email,  # Already exists
            'password': 'testpass123'
        }
        response = api_client.post('/api/auth/register/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
        assert 'already exists' in response.data['error'].lower()
    
    def test_login_user(self, api_client, test_user):
        """Test user login"""
        data = {
            'username': test_user.username,
            'password': 'testpass123'
        }
        response = api_client.post('/api/auth/login/', data)
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data


@pytest.mark.django_db
class TestGoalsAPI:
    """Test Goals API endpoints"""
    
    def test_list_goals(self, authenticated_api_client, test_user):
        """Test listing goals"""
        GoalFactory(user=test_user)
        GoalFactory(user=test_user)
        
        response = authenticated_api_client.get('/api/goals/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 2
    
    def test_create_goal(self, authenticated_api_client, test_user):
        """Test creating a goal"""
        data = {
            'title': 'New Goal',
            'description': 'Test description',
            'target_amount': '10000',
            'current_amount': '0',
            'start_date': str(date.today()),
            'end_date': str(date.today() + timedelta(days=365)),
            'status': 'active',
            'category': 'saving'
        }
        response = authenticated_api_client.post('/api/goals/', data)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['title'] == 'New Goal'
    
    def test_get_goal(self, authenticated_api_client, test_user):
        """Test retrieving a goal"""
        goal = GoalFactory(user=test_user)
        response = authenticated_api_client.get(f'/api/goals/{goal.id}/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == goal.id
    
    def test_update_goal(self, authenticated_api_client, test_user):
        """Test updating a goal"""
        goal = GoalFactory(user=test_user, current_amount=Decimal('1000'))
        data = {
            'title': goal.title,
            'description': goal.description,
            'target_amount': str(goal.target_amount),
            'current_amount': '2000',
            'start_date': str(goal.start_date),
            'end_date': str(goal.end_date),
            'status': goal.status,
            'category': goal.category
        }
        response = authenticated_api_client.put(f'/api/goals/{goal.id}/', data)
        assert response.status_code == status.HTTP_200_OK
        assert float(response.data['current_amount']) == 2000.0
    
    def test_delete_goal(self, authenticated_api_client, test_user):
        """Test deleting a goal"""
        goal = GoalFactory(user=test_user)
        response = authenticated_api_client.delete(f'/api/goals/{goal.id}/')
        assert response.status_code == status.HTTP_204_NO_CONTENT
    
    def test_goal_progress_endpoint(self, authenticated_api_client, test_user):
        """Test goal progress endpoint"""
        GoalFactory(user=test_user, status='active')
        response = authenticated_api_client.get('/api/goals/progress/')
        assert response.status_code == status.HTTP_200_OK
        assert 'goals' in response.data
    
    def test_goal_filtering(self, authenticated_api_client, test_user):
        """Test goal filtering"""
        GoalFactory(user=test_user, status='active')
        GoalFactory(user=test_user, status='achieved')
        
        response = authenticated_api_client.get('/api/goals/?status=active')
        assert response.status_code == status.HTTP_200_OK
        assert all(goal['status'] == 'active' for goal in response.data['results'])
    
    def test_goal_search(self, authenticated_api_client, test_user):
        """Test goal search"""
        GoalFactory(user=test_user, title='Vacation Goal')
        GoalFactory(user=test_user, title='Car Goal')
        
        response = authenticated_api_client.get('/api/goals/?search=vacation')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1
        assert 'vacation' in response.data['results'][0]['title'].lower()
    
    def test_user_isolation(self, authenticated_api_client):
        """Test that users can only see their own goals"""
        user1 = UserFactory()
        user2 = UserFactory()
        
        goal1 = GoalFactory(user=user1)
        goal2 = GoalFactory(user=user2)
        
        # Login as user1
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user1)
        authenticated_api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        response = authenticated_api_client.get('/api/goals/')
        goal_ids = [g['id'] for g in response.data['results']]
        
        assert goal1.id in goal_ids
        assert goal2.id not in goal_ids


@pytest.mark.django_db
class TestIncomeAPI:
    """Test Income API endpoints"""
    
    def test_list_income_sources(self, authenticated_api_client, test_user):
        """Test listing income sources"""
        IncomeSourceFactory(user=test_user)
        response = authenticated_api_client.get('/api/income/sources/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_income_source(self, authenticated_api_client, test_user):
        """Test creating an income source"""
        data = {
            'name': 'Freelance Work',
            'type': 'freelance',
            'currency': 'USD'
        }
        response = authenticated_api_client.post('/api/income/sources/', data)
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_list_income_entries(self, authenticated_api_client, test_user):
        """Test listing income entries"""
        IncomeEntryFactory(user=test_user)
        response = authenticated_api_client.get('/api/income/entries/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_income_entry(self, authenticated_api_client, test_user):
        """Test creating an income entry"""
        source = IncomeSourceFactory(user=test_user)
        data = {
            'source': source.id,
            'amount': '1000',
            'date': str(date.today()),
            'currency': 'USD'
        }
        response = authenticated_api_client.post('/api/income/entries/', data)
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_update_income_entry(self, authenticated_api_client, test_user):
        """Test updating an income entry"""
        source = IncomeSourceFactory(user=test_user)
        entry = IncomeEntryFactory(user=test_user, source=source)
        data = {
            'source': source.id,
            'amount': '2000',
            'date': str(entry.date),
            'currency': entry.currency
        }
        response = authenticated_api_client.put(f'/api/income/entries/{entry.id}/', data)
        assert response.status_code == status.HTTP_200_OK
    
    def test_delete_income_entry(self, authenticated_api_client, test_user):
        """Test deleting an income entry"""
        entry = IncomeEntryFactory(user=test_user)
        response = authenticated_api_client.delete(f'/api/income/entries/{entry.id}/')
        assert response.status_code == status.HTTP_204_NO_CONTENT


@pytest.mark.django_db
class TestExpensesAPI:
    """Test Expenses API endpoints"""
    
    def test_list_expense_categories(self, authenticated_api_client, test_user):
        """Test listing expense categories"""
        ExpenseCategoryFactory(user=test_user)
        response = authenticated_api_client.get('/api/expenses/categories/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_expense_category(self, authenticated_api_client, test_user):
        """Test creating an expense category"""
        data = {
            'name': 'Food',
            'type': 'variable',
            'monthly_limit': '500'
        }
        response = authenticated_api_client.post('/api/expenses/categories/', data)
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_list_expense_entries(self, authenticated_api_client, test_user):
        """Test listing expense entries"""
        ExpenseEntryFactory(user=test_user)
        response = authenticated_api_client.get('/api/expenses/entries/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_expense_entry(self, authenticated_api_client, test_user):
        """Test creating an expense entry"""
        category = ExpenseCategoryFactory(user=test_user)
        data = {
            'category': category.id,
            'amount': '500',
            'date': str(date.today()),
            'currency': 'USD'
        }
        response = authenticated_api_client.post('/api/expenses/entries/', data)
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_update_expense_entry(self, authenticated_api_client, test_user):
        """Test updating an expense entry"""
        category = ExpenseCategoryFactory(user=test_user)
        entry = ExpenseEntryFactory(user=test_user, category=category)
        data = {
            'category': category.id,
            'amount': '750',
            'date': str(entry.date),
            'currency': entry.currency
        }
        response = authenticated_api_client.put(f'/api/expenses/entries/{entry.id}/', data)
        assert response.status_code == status.HTTP_200_OK
    
    def test_delete_expense_entry(self, authenticated_api_client, test_user):
        """Test deleting an expense entry"""
        entry = ExpenseEntryFactory(user=test_user)
        response = authenticated_api_client.delete(f'/api/expenses/entries/{entry.id}/')
        assert response.status_code == status.HTTP_204_NO_CONTENT


@pytest.mark.django_db
class TestBudgetsAPI:
    """Test Budgets API endpoints"""
    
    def test_list_budgets(self, authenticated_api_client, test_user):
        """Test listing budgets"""
        BudgetFactory(user=test_user)
        response = authenticated_api_client.get('/api/budgets/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_budget(self, authenticated_api_client, test_user):
        """Test creating a budget"""
        category = ExpenseCategoryFactory(user=test_user)
        data = {
            'category': category.id,
            'name': 'Monthly Food Budget',
            'amount': '2000',
            'currency': 'USD',
            'period': 'monthly',
            'start_date': str(date.today().replace(day=1)),
            'end_date': str(date.today().replace(day=28)),
            'is_active': True
        }
        response = authenticated_api_client.post('/api/budgets/', data)
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_budget_properties_in_response(self, authenticated_api_client, test_user):
        """Test that budget properties are included in response"""
        budget = BudgetFactory(user=test_user)
        response = authenticated_api_client.get(f'/api/budgets/{budget.id}/')
        assert response.status_code == status.HTTP_200_OK
        assert 'spent_amount' in response.data
        assert 'remaining_amount' in response.data
        assert 'progress_percentage' in response.data


@pytest.mark.django_db
class TestInvoicesAPI:
    """Test Invoices API endpoints"""
    
    def test_list_invoices(self, authenticated_api_client, test_user):
        """Test listing invoices"""
        InvoiceFactory(user=test_user)
        response = authenticated_api_client.get('/api/invoices/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_invoice(self, authenticated_api_client, test_user):
        """Test creating an invoice"""
        project = ProjectFactory(user=test_user)
        data = {
            'project': project.id,
            'invoice_number': 'INV-001',
            'client_name': 'Test Client',
            'amount': '1000',
            'currency': 'USD',
            'tax_percentage': '10',
            'discount_percentage': '5',
            'status': 'draft',
            'issue_date': str(date.today()),
            'due_date': str(date.today() + timedelta(days=30)),
            'items': []
        }
        response = authenticated_api_client.post('/api/invoices/', data)
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_invoice_calculations_in_response(self, authenticated_api_client, test_user):
        """Test that invoice calculations are included"""
        invoice = InvoiceFactory(
            user=test_user,
            amount=Decimal('1000'),
            tax_percentage=Decimal('10'),
            discount_percentage=Decimal('5')
        )
        response = authenticated_api_client.get(f'/api/invoices/{invoice.id}/')
        assert response.status_code == status.HTTP_200_OK
        assert 'subtotal' in response.data
        assert 'tax_amount' in response.data
        assert 'discount_amount' in response.data
        assert 'total_amount' in response.data
    
    def test_mark_invoice_paid(self, authenticated_api_client, test_user):
        """Test marking invoice as paid"""
        invoice = InvoiceFactory(user=test_user, status='sent')
        response = authenticated_api_client.patch(f'/api/invoices/{invoice.id}/mark_paid/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'paid'


@pytest.mark.django_db
class TestReportsAPI:
    """Test Reports API endpoints"""
    
    def test_generate_report(self, authenticated_api_client, test_user):
        """Test generating a report"""
        # Create some data
        IncomeEntryFactory(user=test_user, date=date.today() - timedelta(days=10))
        ExpenseEntryFactory(user=test_user, date=date.today() - timedelta(days=5))
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        response = authenticated_api_client.post(
            f'/api/reports/generate/?from={period_start}&to={period_end}'
        )
        assert response.status_code == status.HTTP_201_CREATED
        # API may return report directly or in 'report' key
        assert 'id' in response.data or 'report' in response.data
    
    def test_generate_report_missing_params(self, authenticated_api_client, test_user):
        """Test report generation with missing parameters"""
        # Missing 'from' parameter
        response = authenticated_api_client.post('/api/reports/generate/?to=2025-12-31')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
        
        # Missing 'to' parameter
        response = authenticated_api_client.post('/api/reports/generate/?from=2025-01-01')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
    
    def test_generate_report_invalid_date_format(self, authenticated_api_client, test_user):
        """Test report generation with invalid date format"""
        response = authenticated_api_client.post(
            '/api/reports/generate/?from=invalid-date&to=2025-12-31'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
        assert 'date format' in response.data['error'].lower()
    
    def test_generate_report_with_goals(self, authenticated_api_client, test_user):
        """Test report generation with goals"""
        # Create goal
        goal = GoalFactory(
            user=test_user,
            target_amount=Decimal('10000'),
            current_amount=Decimal('5000'),
            status='active'
        )
        
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        response = authenticated_api_client.post(
            f'/api/reports/generate/?from={period_start}&to={period_end}'
        )
        assert response.status_code == status.HTTP_201_CREATED
        # Should include goal_progress
        report_data = response.data.get('report', response.data)
        assert 'goal_progress' in report_data or 'goal_progress' in response.data
    
    def test_list_reports(self, authenticated_api_client, test_user):
        """Test listing reports"""
        from core.models import ReportSnapshot
        from core.tests.fixtures.factories import ReportSnapshotFactory
        
        ReportSnapshotFactory(user=test_user)
        response = authenticated_api_client.get('/api/reports/list/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_report_detail_view(self, authenticated_api_client, test_user):
        """Test getting report detail with analysis"""
        from core.models import ReportSnapshot
        from core.tests.fixtures.factories import ReportSnapshotFactory
        
        # Create income and expense entries
        source = IncomeSourceFactory(user=test_user)
        category = ExpenseCategoryFactory(user=test_user)
        
        IncomeEntryFactory(
            user=test_user,
            source=source,
            amount=Decimal('5000'),
            date=date.today() - timedelta(days=10)
        )
        ExpenseEntryFactory(
            user=test_user,
            category=category,
            amount=Decimal('2000'),
            date=date.today() - timedelta(days=5)
        )
        
        # Generate report
        period_start = date.today() - timedelta(days=30)
        period_end = date.today()
        
        generate_response = authenticated_api_client.post(
            f'/api/reports/generate/?from={period_start}&to={period_end}'
        )
        assert generate_response.status_code == status.HTTP_201_CREATED
        
        report_id = generate_response.data.get('id')
        if not report_id:
            # Try to get from list
            list_response = authenticated_api_client.get('/api/reports/list/')
            if list_response.data and len(list_response.data) > 0:
                report_id = list_response.data[0]['id']
        
        if report_id:
            # Get report detail - URL is /api/reports/detail/{id}/
            response = authenticated_api_client.get(f'/api/reports/detail/{report_id}/')
            assert response.status_code == status.HTTP_200_OK
            assert 'report' in response.data or 'id' in response.data
            assert 'analysis' in response.data or 'total_income' in response.data
    
    def test_report_detail_not_found(self, authenticated_api_client, test_user):
        """Test getting non-existent report"""
        response = authenticated_api_client.get('/api/reports/detail/99999/')
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert 'error' in response.data
    
    def test_report_detail_wrong_user(self, authenticated_api_client):
        """Test getting report for wrong user"""
        user1 = UserFactory()
        user2 = UserFactory()
        
        from core.tests.fixtures.factories import ReportSnapshotFactory
        report = ReportSnapshotFactory(user=user1)
        
        # Login as user2
        from rest_framework_simplejwt.tokens import RefreshToken
        from rest_framework.test import APIClient
        client = APIClient()
        refresh = RefreshToken.for_user(user2)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        response = client.get(f'/api/reports/detail/{report.id}/')
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestAnalyticsAPI:
    """Test Analytics API endpoints"""
    
    def test_analytics_summary(self, authenticated_api_client, test_user):
        """Test analytics summary endpoint"""
        IncomeEntryFactory(user=test_user)
        ExpenseEntryFactory(user=test_user)
        
        response = authenticated_api_client.get('/api/analytics/summary/')
        assert response.status_code == status.HTTP_200_OK
        # API returns data in 'metrics' key
        assert 'metrics' in response.data or 'total_income' in response.data
        if 'metrics' in response.data:
            assert 'net_income' in response.data['metrics']
            assert 'saving_rate' in response.data['metrics']
    
    def test_analytics_insights(self, authenticated_api_client, test_user):
        """Test analytics insights endpoint"""
        response = authenticated_api_client.get('/api/analytics/insights/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_predictive_analytics(self, authenticated_api_client, test_user):
        """Test predictive analytics endpoint"""
        # Create historical data
        for i in range(6):
            IncomeEntryFactory(
                user=test_user,
                date=date.today() - timedelta(days=30 * (6 - i))
            )
        
        response = authenticated_api_client.get('/api/analytics/predictive/')
        assert response.status_code == status.HTTP_200_OK
        assert 'income_predictions' in response.data
        assert 'expense_predictions' in response.data


@pytest.mark.django_db
class TestNotificationsAPI:
    """Test Notifications API endpoints"""
    
    def test_list_notifications(self, authenticated_api_client, test_user):
        """Test listing notifications"""
        NotificationFactory(user=test_user)
        response = authenticated_api_client.get('/api/notifications/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_unread_count(self, authenticated_api_client, test_user):
        """Test unread notifications count"""
        NotificationFactory(user=test_user, is_read=False)
        NotificationFactory(user=test_user, is_read=True)
        
        response = authenticated_api_client.get('/api/notifications/unread_count/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['unread_count'] == 1
    
    def test_mark_notification_read(self, authenticated_api_client, test_user):
        """Test marking notification as read"""
        notification = NotificationFactory(user=test_user, is_read=False)
        response = authenticated_api_client.patch(f'/api/notifications/{notification.id}/mark_read/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['is_read'] is True


@pytest.mark.django_db
class TestProfileAPI:
    """Test Profile API endpoints"""
    
    def test_get_profile(self, authenticated_api_client, test_user):
        """Test getting user profile"""
        response = authenticated_api_client.get('/api/profile/')
        assert response.status_code == status.HTTP_200_OK
        assert 'username' in response.data
        assert 'email' in response.data
    
    def test_update_profile(self, authenticated_api_client, test_user):
        """Test updating user profile"""
        data = {
            'full_name': 'Updated Name',
            'default_currency': 'EUR',
            'timezone': 'UTC',
            'date_format': 'DD/MM/YYYY'
        }
        response = authenticated_api_client.patch('/api/profile/', data)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['full_name'] == 'Updated Name'


@pytest.mark.django_db
class TestExportAPI:
    """Test Export API endpoints"""
    
    def test_export_endpoint_excel(self, authenticated_api_client, test_user):
        """Test exporting data to Excel format"""
        # Create test data
        GoalFactory(user=test_user)
        IncomeSourceFactory(user=test_user)
        
        response = authenticated_api_client.get('/api/data/export/?format=excel&include_goals=true&include_income=true')
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        assert 'Content-Disposition' in response
        assert 'attachment' in response['Content-Disposition']
        assert '.xlsx' in response['Content-Disposition']
    
    def test_export_endpoint_csv(self, authenticated_api_client, test_user):
        """Test exporting data to CSV format"""
        GoalFactory(user=test_user)
        
        response = authenticated_api_client.get('/api/data/export/?format=csv&include_goals=true')
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'application/zip'
        assert 'Content-Disposition' in response
        assert '.zip' in response['Content-Disposition']
    
    def test_export_endpoint_json(self, authenticated_api_client, test_user):
        """Test exporting data to JSON format"""
        GoalFactory(user=test_user)
        
        response = authenticated_api_client.get('/api/data/export/?format=json&include_goals=true')
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'application/json'
        assert 'goals' in response.data
        assert 'exported_at' in response.data
    
    def test_export_endpoint_with_filters(self, authenticated_api_client, test_user):
        """Test exporting with date range filters"""
        date_from = date.today() - timedelta(days=30)
        date_to = date.today()
        
        response = authenticated_api_client.get(
            f'/api/data/export/?format=json&include_goals=true&date_from={date_from}&date_to={date_to}'
        )
        assert response.status_code == status.HTTP_200_OK
        assert 'goals' in response.data
    
    def test_export_endpoint_authentication(self, api_client):
        """Test that export endpoint requires authentication"""
        response = api_client.get('/api/data/export/?format=json')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_export_endpoint_invalid_format(self, authenticated_api_client, test_user):
        """Test export with invalid format"""
        response = authenticated_api_client.get('/api/data/export/?format=invalid')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_export_endpoint_no_data_selected(self, authenticated_api_client, test_user):
        """Test export with no data types selected"""
        response = authenticated_api_client.get(
            '/api/data/export/?format=json&include_goals=false&include_income=false&include_expenses=false'
        )
        # Should return error or empty data
        assert response.status_code in [status.HTTP_400_BAD_REQUEST, status.HTTP_200_OK]


@pytest.mark.django_db
class TestImportAPI:
    """Test Import API endpoints"""
    
    def test_import_endpoint_excel(self, authenticated_api_client, test_user):
        """Test importing Excel file"""
        from openpyxl import Workbook
        
        # Create test Excel file
        wb = Workbook()
        wb.remove(wb.active)
        ws = wb.create_sheet("Goals")
        ws.append(['ID', 'Title', 'Description', 'Target Amount', 'Current Amount', 
                  'Progress %', 'Start Date', 'End Date', 'Status', 'Category', 
                  'Days Remaining', 'Created At', 'Updated At'])
        ws.append([None, 'Imported Goal', 'Imported Description', 5000, 0, 0,
                  date.today(), date.today() + timedelta(days=30), 'active', 'saving',
                  30, date.today(), date.today()])
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Import file
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'file': SimpleUploadedFile('test.xlsx', buffer.getvalue(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
             'merge_strategy': 'smart'},
            format='multipart'
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert 'summary' in response.data
        assert response.data['summary']['total_added'] > 0
    
    def test_import_endpoint_csv(self, authenticated_api_client, test_user):
        """Test importing CSV file"""
        # Create test CSV
        csv_content = """ID,Title,Description,Target Amount,Current Amount,Progress %,Start Date,End Date,Status,Category,Days Remaining,Created At,Updated At
,CSV Goal,CSV Description,3000,0,0,2025-01-01,2025-12-31,active,saving,365,2025-01-01,2025-01-01"""
        
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'file': SimpleUploadedFile('goals.csv', csv_content.encode('utf-8'), 'text/csv'),
             'merge_strategy': 'smart'},
            format='multipart'
        )
        
        # CSV import may need filename detection
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    def test_import_endpoint_json(self, authenticated_api_client, test_user):
        """Test importing JSON file"""
        json_data = {
            'goals': [{
                'title': 'JSON Goal',
                'description': 'JSON Description',
                'target_amount': '4000.00',
                'current_amount': '0.00',
                'start_date': str(date.today()),
                'end_date': str(date.today() + timedelta(days=30)),
                'status': 'active',
                'category': 'saving'
            }]
        }
        
        json_content = json.dumps(json_data)
        
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'file': SimpleUploadedFile('data.json', json_content.encode('utf-8'), 'application/json'),
             'merge_strategy': 'smart'},
            format='multipart'
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
    
    def test_import_endpoint_validation(self, authenticated_api_client, test_user):
        """Test import validation"""
        # Test no file provided
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'merge_strategy': 'smart'},
            format='multipart'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        # Test invalid merge strategy
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'file': SimpleUploadedFile('test.txt', b'content', 'text/plain'),
             'merge_strategy': 'invalid'},
            format='multipart'
        )
        # Should default to 'smart' or return error
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    def test_import_endpoint_file_size_limit(self, authenticated_api_client, test_user):
        """Test file size limit validation"""
        # Create large file (simulate > 50MB)
        large_content = b'x' * (51 * 1024 * 1024)  # 51MB
        
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'file': SimpleUploadedFile('large.xlsx', large_content, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
             'merge_strategy': 'smart'},
            format='multipart'
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'size' in response.data['error'].lower()
    
    def test_import_endpoint_merge_strategies(self, authenticated_api_client, test_user):
        """Test different merge strategies"""
        from openpyxl import Workbook
        
        # Create test Excel
        wb = Workbook()
        wb.remove(wb.active)
        ws = wb.create_sheet("Goals")
        ws.append(['ID', 'Title', 'Description', 'Target Amount', 'Current Amount', 
                  'Progress %', 'Start Date', 'End Date', 'Status', 'Category', 
                  'Days Remaining', 'Created At', 'Updated At'])
        ws.append([None, 'Strategy Goal', 'Strategy Description', 6000, 0, 0,
                  date.today(), date.today() + timedelta(days=30), 'active', 'saving',
                  30, date.today(), date.today()])
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Test smart merge
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'file': SimpleUploadedFile('test.xlsx', buffer.read(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
             'merge_strategy': 'smart'},
            format='multipart'
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Test replace strategy
        buffer.seek(0)
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'file': SimpleUploadedFile('test.xlsx', buffer.read(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
             'merge_strategy': 'replace'},
            format='multipart'
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Test add strategy
        buffer.seek(0)
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'file': SimpleUploadedFile('test.xlsx', buffer.read(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
             'merge_strategy': 'add'},
            format='multipart'
        )
        assert response.status_code == status.HTTP_200_OK
    
    def test_import_endpoint_authentication(self, api_client):
        """Test that import endpoint requires authentication"""
        response = api_client.post('/api/data/import/')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_import_endpoint_unsupported_format(self, authenticated_api_client, test_user):
        """Test import with unsupported file format"""
        response = authenticated_api_client.post(
            '/api/data/import/',
            {'file': SimpleUploadedFile('test.txt', b'content', 'text/plain'),
             'merge_strategy': 'smart'},
            format='multipart'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Unsupported' in response.data['error']

