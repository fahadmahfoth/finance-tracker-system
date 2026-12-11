"""
Django management command to create a demo user with comprehensive financial data
from January 1, 2025 to today
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta, date
from decimal import Decimal
import random

from core.models import (
    UserProfile, UserPreferences, IncomeSource, IncomeEntry,
    ExpenseCategory, ExpenseEntry, Goal, Budget, Project, Invoice,
    ReportSnapshot, AutoReportSettings, Notification, ActivityLog,
    UserBehaviorProfile, UserRecommendation, AdminReport
)
from core.services.reporting import create_report_snapshot


class Command(BaseCommand):
    help = 'Create a demo user with comprehensive financial data from Jan 1, 2025 to today'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            default='demo_user',
            help='Username for the demo user'
        )
        parser.add_argument(
            '--email',
            type=str,
            default='demo@example.com',
            help='Email for the demo user'
        )
        parser.add_argument(
            '--password',
            type=str,
            default='demo123456',
            help='Password for the demo user'
        )

    def handle(self, *args, **options):
        username = options['username']
        email = options['email']
        password = options['password']

        # Delete existing user if exists
        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.WARNING(f'User {username} already exists. Deleting...'))
            User.objects.filter(username=username).delete()

        # Create user
        self.stdout.write(self.style.SUCCESS(f'Creating user: {username}'))
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name='Demo',
            last_name='User'
        )

        # Create UserProfile
        UserProfile.objects.create(
            user=user,
            full_name='Demo User',
            role='owner'
        )

        # Create UserPreferences
        UserPreferences.objects.create(
            user=user,
            default_currency='IQD',
            timezone='UTC',
            date_format='YYYY-MM-DD',
            number_format='en-US'
        )
        
        # Conversion rate: 1 USD = 1300 IQD (approximate)
        USD_TO_IQD = Decimal('1300.00')

        # Create Income Sources
        self.stdout.write('Creating income sources...')
        income_sources = []
        sources_data = [
            {'name': 'Full-time Job', 'type': 'salary', 'currency': 'IQD'},
            {'name': 'Freelance Projects', 'type': 'freelance', 'currency': 'IQD'},
            {'name': 'Stock Investments', 'type': 'investment', 'currency': 'IQD'},
            {'name': 'Side Business', 'type': 'business', 'currency': 'IQD'},
        ]
        for source_data in sources_data:
            source = IncomeSource.objects.create(
                user=user,
                **source_data
            )
            income_sources.append(source)

        # Create Expense Categories
        self.stdout.write('Creating expense categories...')
        expense_categories = []
        categories_data = [
            {'name': 'Housing', 'type': 'fixed', 'monthly_limit': Decimal('1950000.00')},  # 1500 * 1300
            {'name': 'Food & Groceries', 'type': 'variable', 'monthly_limit': Decimal('780000.00')},  # 600 * 1300
            {'name': 'Transportation', 'type': 'variable', 'monthly_limit': Decimal('390000.00')},  # 300 * 1300
            {'name': 'Utilities', 'type': 'fixed', 'monthly_limit': Decimal('260000.00')},  # 200 * 1300
            {'name': 'Entertainment', 'type': 'variable', 'monthly_limit': Decimal('520000.00')},  # 400 * 1300
            {'name': 'Healthcare', 'type': 'variable', 'monthly_limit': Decimal('325000.00')},  # 250 * 1300
            {'name': 'Shopping', 'type': 'variable', 'monthly_limit': Decimal('650000.00')},  # 500 * 1300
            {'name': 'Education', 'type': 'variable', 'monthly_limit': Decimal('390000.00')},  # 300 * 1300
        ]
        for cat_data in categories_data:
            category = ExpenseCategory.objects.create(
                user=user,
                **cat_data
            )
            expense_categories.append(category)

        # Create Projects
        self.stdout.write('Creating projects...')
        projects = []
        projects_data = [
            {
                'client_name': 'Tech Corp',
                'title': 'Website Development',
                'budget': Decimal('19500000.00'),  # 15000 * 1300
                'cost_estimate': Decimal('15600000.00'),  # 12000 * 1300
                'status': 'active',
                'start_date': date(2025, 1, 15),
                'end_date': date(2025, 6, 30),
            },
            {
                'client_name': 'StartupXYZ',
                'title': 'Mobile App Design',
                'budget': Decimal('10400000.00'),  # 8000 * 1300
                'cost_estimate': Decimal('9750000.00'),  # 7500 * 1300
                'status': 'completed',
                'start_date': date(2025, 2, 1),
                'end_date': date(2025, 4, 30),
            },
            {
                'client_name': 'Local Business',
                'title': 'Branding Package',
                'budget': Decimal('6500000.00'),  # 5000 * 1300
                'cost_estimate': Decimal('5850000.00'),  # 4500 * 1300
                'status': 'planning',
                'start_date': date(2025, 6, 1),
                'end_date': date(2025, 8, 31),
            },
        ]
        for proj_data in projects_data:
            project = Project.objects.create(
                user=user,
                **proj_data
            )
            projects.append(project)

        # Calculate date range: Jan 1, 2025 to today
        start_date = date(2025, 1, 1)
        today = timezone.now().date()
        current_date = start_date

        # Create Income Entries (monthly from Jan 2025 to today)
        self.stdout.write('Creating income entries...')
        income_amounts = {
            'Full-time Job': Decimal('6500000.00'),  # 5000 * 1300
            'Freelance Projects': Decimal('1950000.00'),  # 1500 * 1300
            'Stock Investments': Decimal('1040000.00'),  # 800 * 1300
            'Side Business': Decimal('1560000.00'),  # 1200 * 1300
        }

        while current_date <= today:
            # Create income entries for each source (monthly)
            for source in income_sources:
                base_amount = income_amounts.get(source.name, Decimal('1300000.00'))  # 1000 * 1300
                # Add some variation (in IQD)
                variation = Decimal(str(random.uniform(-260000, 260000)))  # -200 to 200 USD * 1300
                amount = base_amount + variation
                
                IncomeEntry.objects.create(
                    user=user,
                    source=source,
                    amount=max(Decimal('130000.00'), amount),  # 100 * 1300
                    date=current_date,
                    currency=source.currency,
                    project=random.choice(projects) if source.type == 'freelance' and projects else None,
                    notes=f'Monthly income for {current_date.strftime("%B %Y")}'
                )
            
            # Move to next month
            if current_date.month == 12:
                current_date = date(current_date.year + 1, 1, 1)
            else:
                current_date = date(current_date.year, current_date.month + 1, 1)

        # Create Expense Entries (multiple per month from Jan 2025 to today)
        self.stdout.write('Creating expense entries...')
        current_date = start_date
        
        while current_date <= today:
            # Create 15-25 expense entries per month
            num_expenses = random.randint(15, 25)
            
            for _ in range(num_expenses):
                category = random.choice(expense_categories)
                # Get base amount from monthly limit
                base_amount = category.monthly_limit / Decimal('10')  # Average per entry
                variation = Decimal(str(random.uniform(-65000, 65000)))  # -50 to 50 USD * 1300
                amount = base_amount + variation
                amount = max(Decimal('13000.00'), amount)  # 10 * 1300
                
                # Random day in the month
                try:
                    expense_date = date(
                        current_date.year,
                        current_date.month,
                        random.randint(1, 28)  # Use 28 to avoid month-end issues
                    )
                except ValueError:
                    expense_date = current_date
                
                ExpenseEntry.objects.create(
                    user=user,
                    category=category,
                    amount=amount,
                    date=expense_date,
                    currency='IQD',
                    notes=f'Expense on {expense_date.strftime("%B %d, %Y")}'
                )
            
            # Move to next month
            if current_date.month == 12:
                current_date = date(current_date.year + 1, 1, 1)
            else:
                current_date = date(current_date.year, current_date.month + 1, 1)

        # Create Goals
        self.stdout.write('Creating goals...')
        goals_data = [
            {
                'title': 'Emergency Fund',
                'description': 'Build emergency fund of 13,000,000 IQD',
                'target_amount': Decimal('13000000.00'),  # 10000 * 1300
                'current_amount': Decimal('8450000.00'),  # 6500 * 1300
                'start_date': date(2025, 1, 1),
                'end_date': date(2025, 12, 31),
                'status': 'active',
                'category': 'saving',
            },
            {
                'title': 'Vacation Fund',
                'description': 'Save for summer vacation',
                'target_amount': Decimal('6500000.00'),  # 5000 * 1300
                'current_amount': Decimal('4160000.00'),  # 3200 * 1300
                'start_date': date(2025, 2, 1),
                'end_date': date(2025, 7, 31),
                'status': 'active',
                'category': 'saving',
            },
            {
                'title': 'Increase Monthly Income',
                'description': 'Reach 13,000,000 IQD monthly income',
                'target_amount': Decimal('13000000.00'),  # 10000 * 1300
                'current_amount': Decimal('11050000.00'),  # 8500 * 1300
                'start_date': date(2025, 1, 1),
                'end_date': date(2025, 12, 31),
                'status': 'active',
                'category': 'income',
            },
            {
                'title': 'Reduce Food Expenses',
                'description': 'Reduce monthly food expenses by 20%',
                'target_amount': Decimal('624000.00'),  # 480 * 1300
                'current_amount': Decimal('676000.00'),  # 520 * 1300
                'start_date': date(2025, 3, 1),
                'end_date': date(2025, 12, 31),
                'status': 'active',
                'category': 'expense_reduction',
            },
        ]
        for goal_data in goals_data:
            Goal.objects.create(
                user=user,
                **goal_data
            )

        # Create Budgets
        self.stdout.write('Creating budgets...')
        # Monthly budgets for current year
        for month in range(1, min(13, today.month + 1)):
            budget_date = date(today.year, month, 1)
            if budget_date > today:
                break
            
            # Overall monthly budget
            Budget.objects.create(
                user=user,
                category=None,
                name=f'Monthly Budget - {budget_date.strftime("%B %Y")}',
                amount=Decimal('5200000.00'),  # 4000 * 1300
                currency='IQD',
                period='monthly',
                start_date=budget_date,
                end_date=date(budget_date.year, budget_date.month, 28),
                is_active=(month == today.month)
            )
            
            # Category-specific budgets
            for category in expense_categories[:4]:  # First 4 categories
                Budget.objects.create(
                    user=user,
                    category=category,
                    name=f'{category.name} Budget - {budget_date.strftime("%B %Y")}',
                    amount=category.monthly_limit,
                    currency='IQD',
                    period='monthly',
                    start_date=budget_date,
                    end_date=date(budget_date.year, budget_date.month, 28),
                    is_active=(month == today.month)
                )

        # Create Invoices
        self.stdout.write('Creating invoices...')
        invoice_counter = 1
        for project in projects:
            if project.status in ['active', 'completed']:
                for i in range(2, 4):  # 2-3 invoices per project
                    invoice_date = project.start_date + timedelta(days=i*30)
                    if invoice_date > today:
                        continue
                    
                    Invoice.objects.create(
                        user=user,
                        project=project,
                        invoice_number=f'INV-2025-{invoice_counter:04d}',
                        client_name=project.client_name,
                        client_email=f'client{invoice_counter}@example.com',
                        client_address='123 Business St, City, Country',
                        amount=project.budget / Decimal('3'),
                        currency='IQD',
                        tax_percentage=Decimal('10.00'),
                        discount_percentage=Decimal('0.00'),
                        status='paid' if invoice_date < today - timedelta(days=30) else 'sent',
                        issue_date=invoice_date,
                        due_date=invoice_date + timedelta(days=30),
                        paid_date=invoice_date + timedelta(days=15) if invoice_date < today - timedelta(days=30) else None,
                        notes=f'Invoice for {project.title}',
                        items=[
                            {'description': 'Development Services', 'quantity': 1, 'price': float(project.budget / Decimal('3'))}
                        ]
                    )
                    invoice_counter += 1

        # Create Report Snapshots (quarterly)
        self.stdout.write('Creating report snapshots...')
        quarters = [
            (date(2025, 1, 1), date(2025, 3, 31)),
            (date(2025, 4, 1), date(2025, 6, 30)),
            (date(2025, 7, 1), date(2025, 9, 30)),
            (date(2025, 10, 1), date(2025, 12, 31)),
        ]
        for quarter, (q_start, q_end) in enumerate(quarters, start=1):
            if q_start > today:
                break
            create_report_snapshot(
                user=user,
                start=q_start,
                end=min(q_end, today),
                title=f'Q{quarter} {q_start.year} Financial Report',
            )

        # Create AutoReportSettings
        AutoReportSettings.objects.create(
            user=user,
            enabled=True
        )

        # Create Notifications
        self.stdout.write('Creating notifications...')
        notifications_data = [
            {
                'type': 'success',
                'title': 'Goal Progress Update',
                'message': 'You have reached 65% of your Emergency Fund goal!',
                'is_read': False,
            },
            {
                'type': 'warning',
                'title': 'Budget Alert',
                'message': 'You have exceeded 80% of your Food & Groceries budget for this month.',
                'is_read': False,
            },
            {
                'type': 'info',
                'title': 'New Recommendation Available',
                'message': 'Check out your personalized financial recommendations in the AI section.',
                'is_read': True,
            },
            {
                'type': 'success',
                'title': 'Invoice Paid',
                'message': 'Invoice INV-2025-0001 has been marked as paid.',
                'is_read': False,
            },
        ]
        for notif_data in notifications_data:
            Notification.objects.create(
                user=user,
                **notif_data
            )

        # Create Activity Logs
        self.stdout.write('Creating activity logs...')
        activities = [
            ('create', 'IncomeEntry', 'Created new income entry'),
            ('create', 'ExpenseEntry', 'Created new expense entry'),
            ('create', 'Goal', 'Created new financial goal'),
            ('update', 'Budget', 'Updated monthly budget'),
            ('create', 'Invoice', 'Created new invoice'),
            ('login', 'User', 'User logged in'),
        ]
        for i in range(50):  # 50 activity logs
            action, model, desc = random.choice(activities)
            log_date = start_date + timedelta(days=random.randint(0, (today - start_date).days))
            ActivityLog.objects.create(
                user=user,
                action=action,
                model_name=model,
                object_id=random.randint(1, 100),
                description=desc,
                created_at=timezone.make_aware(datetime.combine(log_date, datetime.min.time()))
            )

        # Create User Recommendations
        self.stdout.write('Creating AI recommendations...')
        recommendations_data = [
            {
                'title': 'Optimize Your Food Budget',
                'message': 'Your food expenses have been consistently high. Consider meal planning to reduce costs by 15-20%.',
                'recommendation_type': 'budget',
                'priority': 'high',
                'confidence_score': Decimal('0.85'),
                'suggested_actions': [
                    {'action': 'Create weekly meal plan', 'impact': 'high'},
                    {'action': 'Buy groceries in bulk', 'impact': 'medium'},
                ],
                'is_read': False,
            },
            {
                'title': 'Increase Emergency Fund Contributions',
                'message': 'You are making good progress on your emergency fund. Consider increasing monthly contributions to reach your goal faster.',
                'recommendation_type': 'saving',
                'priority': 'medium',
                'confidence_score': Decimal('0.75'),
                'suggested_actions': [
                    {'action': 'Increase monthly savings by 260,000 IQD', 'impact': 'high'},
                ],
                'is_read': False,
            },
            {
                'title': 'Diversify Income Sources',
                'message': 'Your freelance income is growing. Consider expanding to additional clients or passive income streams.',
                'recommendation_type': 'goal',
                'priority': 'low',
                'confidence_score': Decimal('0.70'),
                'suggested_actions': [
                    {'action': 'Explore passive income opportunities', 'impact': 'medium'},
                ],
                'is_read': True,
            },
        ]
        for rec_data in recommendations_data:
            UserRecommendation.objects.create(
                user=user,
                expires_at=timezone.now() + timedelta(days=30),
                **rec_data
            )

        # Create Admin Report
        self.stdout.write('Creating admin report...')
        AdminReport.objects.create(
            report_type='user_behavior',
            title='User Behavior Analysis - Q1 2025',
            summary='Comprehensive analysis of user financial behavior patterns and trends.',
            key_metrics={
                'total_users': 150,
                'active_users': 120,
                'avg_monthly_income': 11050000,  # 8500 * 1300
                'avg_monthly_expense': 8060000,  # 6200 * 1300
            },
            insights=[
                'Users are saving an average of 27% of their income',
                'Most common expense category is Food & Groceries',
                'Goal completion rate is 68%',
            ],
            recommendations=[
                'Focus on budget optimization features',
                'Enhance goal tracking capabilities',
            ],
            charts_data={
                'income_distribution': {'salary': 60, 'freelance': 25, 'investment': 10, 'business': 5},
                'expense_categories': {'housing': 35, 'food': 25, 'transportation': 15, 'other': 25},
            },
            period_start=date(2025, 1, 1),
            period_end=date(2025, 3, 31),
        )

        self.stdout.write(self.style.SUCCESS(
            f'\n✅ Successfully created demo user "{username}" with comprehensive data!\n'
            f'   Username: {username}\n'
            f'   Password: {password}\n'
            f'   Email: {email}\n'
            f'   Data period: {start_date} to {today}\n'
            f'\n   Created:\n'
            f'   - {IncomeSource.objects.filter(user=user).count()} Income Sources\n'
            f'   - {IncomeEntry.objects.filter(user=user).count()} Income Entries\n'
            f'   - {ExpenseCategory.objects.filter(user=user).count()} Expense Categories\n'
            f'   - {ExpenseEntry.objects.filter(user=user).count()} Expense Entries\n'
            f'   - {Goal.objects.filter(user=user).count()} Goals\n'
            f'   - {Budget.objects.filter(user=user).count()} Budgets\n'
            f'   - {Project.objects.filter(user=user).count()} Projects\n'
            f'   - {Invoice.objects.filter(user=user).count()} Invoices\n'
            f'   - {ReportSnapshot.objects.filter(user=user).count()} Reports\n'
            f'   - {Notification.objects.filter(user=user).count()} Notifications\n'
            f'   - {UserRecommendation.objects.filter(user=user).count()} AI Recommendations\n'
        ))

