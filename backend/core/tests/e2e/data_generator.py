"""
Data generator for 5-year journey simulation
"""
import random
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone

from core.models import (
    User, UserProfile, UserPreferences, Goal, IncomeSource, IncomeEntry,
    ExpenseCategory, ExpenseEntry, Budget, Invoice, Project, ReportSnapshot,
    Notification, AutoReportSettings
)
from core.tests.fixtures.factories import (
    UserFactory, UserProfileFactory, UserPreferencesFactory
)


class FiveYearDataGenerator:
    """Generate realistic financial data over 5 years"""
    
    def __init__(self, user, start_date=None):
        self.user = user
        self.start_date = start_date or (date.today() - timedelta(days=365 * 5))
        self.end_date = date.today()
        random.seed(42)  # For reproducible results
    
    def generate_year_1_struggles(self):
        """Year 1: البداية والصعوبات - Low income, high expenses"""
        year_start = self.start_date
        year_end = year_start + timedelta(days=365)
        
        # Create income sources
        salary_source = IncomeSource.objects.create(
            user=self.user,
            name='Entry Level Salary',
            type='salary',
            currency=self.user.preferences.default_currency
        )
        
        # Create expense categories
        rent_category = ExpenseCategory.objects.create(
            user=self.user,
            name='Rent',
            type='fixed',
            monthly_limit=Decimal('800')
        )
        food_category = ExpenseCategory.objects.create(
            user=self.user,
            name='Food',
            type='variable',
            monthly_limit=Decimal('400')
        )
        transport_category = ExpenseCategory.objects.create(
            user=self.user,
            name='Transport',
            type='variable',
            monthly_limit=Decimal('200')
        )
        
        # Monthly data for year 1
        current_date = year_start
        while current_date < year_end:
            month_end = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            if month_end > year_end:
                month_end = year_end
            
            # Low income (struggling)
            monthly_income = Decimal(str(random.randint(2000, 2500)))
            IncomeEntry.objects.create(
                user=self.user,
                source=salary_source,
                amount=monthly_income,
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=1),
                notes=f'Monthly salary - {current_date.strftime("%B %Y")}'
            )
            
            # High expenses (struggling)
            ExpenseEntry.objects.create(
                user=self.user,
                category=rent_category,
                amount=Decimal('800'),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=5),
                notes='Monthly rent'
            )
            ExpenseEntry.objects.create(
                user=self.user,
                category=food_category,
                amount=Decimal(str(random.randint(450, 550))),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=10),
                notes='Food expenses'
            )
            ExpenseEntry.objects.create(
                user=self.user,
                category=transport_category,
                amount=Decimal(str(random.randint(250, 300))),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=15),
                notes='Transport costs'
            )
            
            # Create budget (often exceeded)
            Budget.objects.create(
                user=self.user,
                category=food_category,
                name=f'Food Budget {current_date.strftime("%B %Y")}',
                amount=Decimal('400'),
                currency=self.user.preferences.default_currency,
                period='monthly',
                start_date=current_date,
                end_date=month_end,
                is_active=True
            )
            
            # Goals (mostly failed in year 1)
            if current_date.month == 1:  # Create goals at start of year
                Goal.objects.create(
                    user=self.user,
                    title='Emergency Fund',
                    description='Build emergency fund',
                    target_amount=Decimal('5000'),
                    current_amount=Decimal('0'),
                    start_date=current_date,
                    end_date=current_date + timedelta(days=365),
                    status='active',
                    category='saving'
                )
            
            # Move to next month
            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1, day=1)
    
    def generate_year_2_improvement(self):
        """Year 2: التحسن التدريجي - Gradual improvement"""
        year_start = self.start_date + timedelta(days=365)
        year_end = year_start + timedelta(days=365)
        
        # Add freelance income source
        freelance_source = IncomeSource.objects.create(
            user=self.user,
            name='Freelance Projects',
            type='freelance',
            currency=self.user.preferences.default_currency
        )
        
        # Get existing sources and categories
        salary_source = IncomeSource.objects.filter(user=self.user, type='salary').first()
        categories = ExpenseCategory.objects.filter(user=self.user)
        rent_category = categories.filter(name='Rent').first()
        food_category = categories.filter(name='Food').first()
        
        current_date = year_start
        while current_date < year_end:
            month_end = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            if month_end > year_end:
                month_end = year_end
            
            # Improved income
            monthly_salary = Decimal(str(random.randint(2800, 3200)))
            IncomeEntry.objects.create(
                user=self.user,
                source=salary_source,
                amount=monthly_salary,
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=1),
                notes=f'Salary - {current_date.strftime("%B %Y")}'
            )
            
            # Occasional freelance income
            if random.random() > 0.5:
                IncomeEntry.objects.create(
                    user=self.user,
                    source=freelance_source,
                    amount=Decimal(str(random.randint(300, 800))),
                    currency=self.user.preferences.default_currency,
                    date=current_date + timedelta(days=random.randint(10, 20)),
                    notes='Freelance project'
                )
            
            # Better controlled expenses
            ExpenseEntry.objects.create(
                user=self.user,
                category=rent_category,
                amount=Decimal('800'),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=5),
                notes='Monthly rent'
            )
            ExpenseEntry.objects.create(
                user=self.user,
                category=food_category,
                amount=Decimal(str(random.randint(350, 420))),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=10),
                notes='Food expenses'
            )
            
            # Some goals achieved, some failed
            if current_date.month == 1:
                # Update previous goal
                old_goal = Goal.objects.filter(user=self.user, title='Emergency Fund').first()
                if old_goal:
                    old_goal.current_amount = Decimal('2500')
                    old_goal.status = 'active'
                    old_goal.save()
                
                # New goal
                Goal.objects.create(
                    user=self.user,
                    title='Vacation Fund',
                    description='Save for vacation',
                    target_amount=Decimal('3000'),
                    current_amount=Decimal('500'),
                    start_date=current_date,
                    end_date=current_date + timedelta(days=365),
                    status='active',
                    category='saving'
                )
            
            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1, day=1)
    
    def generate_year_3_stability(self):
        """Year 3: الاستقرار - Stability"""
        year_start = self.start_date + timedelta(days=365 * 2)
        year_end = year_start + timedelta(days=365)
        
        salary_source = IncomeSource.objects.filter(user=self.user, type='salary').first()
        freelance_source = IncomeSource.objects.filter(user=self.user, type='freelance').first()
        categories = ExpenseCategory.objects.filter(user=self.user)
        rent_category = categories.filter(name='Rent').first()
        food_category = categories.filter(name='Food').first()
        
        current_date = year_start
        while current_date < year_end:
            month_end = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            if month_end > year_end:
                month_end = year_end
            
            # Stable income
            monthly_salary = Decimal(str(random.randint(3200, 3500)))
            IncomeEntry.objects.create(
                user=self.user,
                source=salary_source,
                amount=monthly_salary,
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=1),
                notes=f'Salary - {current_date.strftime("%B %Y")}'
            )
            
            # Regular freelance
            if random.random() > 0.3:
                IncomeEntry.objects.create(
                    user=self.user,
                    source=freelance_source,
                    amount=Decimal(str(random.randint(500, 1000))),
                    currency=self.user.preferences.default_currency,
                    date=current_date + timedelta(days=random.randint(10, 20)),
                    notes='Freelance project'
                )
            
            # Controlled expenses
            ExpenseEntry.objects.create(
                user=self.user,
                category=rent_category,
                amount=Decimal('800'),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=5),
                notes='Monthly rent'
            )
            ExpenseEntry.objects.create(
                user=self.user,
                category=food_category,
                amount=Decimal(str(random.randint(320, 380))),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=10),
                notes='Food expenses'
            )
            
            # Most budgets respected
            Budget.objects.create(
                user=self.user,
                category=food_category,
                name=f'Food Budget {current_date.strftime("%B %Y")}',
                amount=Decimal('400'),
                currency=self.user.preferences.default_currency,
                period='monthly',
                start_date=current_date,
                end_date=month_end,
                is_active=True
            )
            
            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1, day=1)
    
    def generate_year_4_growth(self):
        """Year 4: النمو - Growth and expansion"""
        year_start = self.start_date + timedelta(days=365 * 3)
        year_end = year_start + timedelta(days=365)
        
        # Add investment income
        investment_source = IncomeSource.objects.create(
            user=self.user,
            name='Investment Returns',
            type='investment',
            currency=self.user.preferences.default_currency
        )
        
        salary_source = IncomeSource.objects.filter(user=self.user, type='salary').first()
        freelance_source = IncomeSource.objects.filter(user=self.user, type='freelance').first()
        categories = ExpenseCategory.objects.filter(user=self.user)
        rent_category = categories.filter(name='Rent').first()
        food_category = categories.filter(name='Food').first()
        
        # Create projects
        project1 = Project.objects.create(
            user=self.user,
            client_name='Big Client Inc',
            title='Major Development Project',
            budget=Decimal('50000'),
            cost_estimate=Decimal('35000'),
            status='active',
            start_date=year_start,
            end_date=year_start + timedelta(days=180)
        )
        
        current_date = year_start
        while current_date < year_end:
            month_end = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            if month_end > year_end:
                month_end = year_end
            
            # Higher income (promotion/raise)
            monthly_salary = Decimal(str(random.randint(4500, 5000)))
            IncomeEntry.objects.create(
                user=self.user,
                source=salary_source,
                amount=monthly_salary,
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=1),
                notes=f'Salary - {current_date.strftime("%B %Y")}'
            )
            
            # More freelance
            IncomeEntry.objects.create(
                user=self.user,
                source=freelance_source,
                amount=Decimal(str(random.randint(1000, 2000))),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=random.randint(10, 20)),
                notes='Freelance project'
            )
            
            # Investment income (quarterly)
            if current_date.month in [3, 6, 9, 12]:
                IncomeEntry.objects.create(
                    user=self.user,
                    source=investment_source,
                    amount=Decimal(str(random.randint(500, 1500))),
                    currency=self.user.preferences.default_currency,
                    date=current_date + timedelta(days=15),
                    notes='Investment returns'
                )
            
            # Project income
            if current_date.month in [6, 7, 8]:
                IncomeEntry.objects.create(
                    user=self.user,
                    source=freelance_source,
                    amount=Decimal('10000'),
                    currency=self.user.preferences.default_currency,
                    date=current_date + timedelta(days=20),
                    project=project1,
                    notes='Project milestone payment'
                )
            
            # Controlled expenses
            ExpenseEntry.objects.create(
                user=self.user,
                category=rent_category,
                amount=Decimal('800'),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=5),
                notes='Monthly rent'
            )
            ExpenseEntry.objects.create(
                user=self.user,
                category=food_category,
                amount=Decimal(str(random.randint(300, 360))),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=10),
                notes='Food expenses'
            )
            
            # Create invoices for projects
            if current_date.month in [6, 7, 8]:
                Invoice.objects.create(
                    user=self.user,
                    project=project1,
                    invoice_number=f'INV-{current_date.year}{current_date.month:02d}-{random.randint(100, 999)}',
                    client_name='Big Client Inc',
                    amount=Decimal('10000'),
                    currency=self.user.preferences.default_currency,
                    tax_percentage=Decimal('10'),
                    status='paid' if random.random() > 0.3 else 'sent',
                    issue_date=current_date + timedelta(days=1),
                    due_date=current_date + timedelta(days=30),
                    paid_date=current_date + timedelta(days=15) if random.random() > 0.3 else None
                )
            
            # Ambitious goals (mostly achieved)
            if current_date.month == 1:
                Goal.objects.create(
                    user=self.user,
                    title='Buy Property',
                    description='Down payment for property',
                    target_amount=Decimal('50000'),
                    current_amount=Decimal('10000'),
                    start_date=current_date,
                    end_date=current_date + timedelta(days=365),
                    status='active',
                    category='saving'
                )
            
            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1, day=1)
    
    def generate_year_5_success(self):
        """Year 5: الإنجازات - Major achievements"""
        year_start = self.start_date + timedelta(days=365 * 4)
        year_end = self.end_date
        
        salary_source = IncomeSource.objects.filter(user=self.user, type='salary').first()
        freelance_source = IncomeSource.objects.filter(user=self.user, type='freelance').first()
        investment_source = IncomeSource.objects.filter(user=self.user, type='investment').first()
        categories = ExpenseCategory.objects.filter(user=self.user)
        rent_category = categories.filter(name='Rent').first()
        food_category = categories.filter(name='Food').first()
        
        # Create successful project
        project2 = Project.objects.create(
            user=self.user,
            client_name='Enterprise Corp',
            title='Enterprise Solution',
            budget=Decimal('100000'),
            cost_estimate=Decimal('60000'),
            status='completed',
            start_date=year_start,
            end_date=year_start + timedelta(days=120)
        )
        
        current_date = year_start
        while current_date < year_end:
            month_end = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            if month_end > year_end:
                month_end = year_end
            
            # High income (senior position)
            monthly_salary = Decimal(str(random.randint(6000, 7000)))
            IncomeEntry.objects.create(
                user=self.user,
                source=salary_source,
                amount=monthly_salary,
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=1),
                notes=f'Salary - {current_date.strftime("%B %Y")}'
            )
            
            # Regular freelance
            IncomeEntry.objects.create(
                user=self.user,
                source=freelance_source,
                amount=Decimal(str(random.randint(2000, 3000))),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=random.randint(10, 20)),
                notes='Freelance project'
            )
            
            # Investment income
            if current_date.month in [3, 6, 9, 12]:
                IncomeEntry.objects.create(
                    user=self.user,
                    source=investment_source,
                    amount=Decimal(str(random.randint(2000, 4000))),
                    currency=self.user.preferences.default_currency,
                    date=current_date + timedelta(days=15),
                    notes='Investment returns'
                )
            
            # Project payments
            if current_date.month in [1, 2, 3, 4]:
                IncomeEntry.objects.create(
                    user=self.user,
                    source=freelance_source,
                    amount=Decimal('15000'),
                    currency=self.user.preferences.default_currency,
                    date=current_date + timedelta(days=20),
                    project=project2,
                    notes='Project milestone payment'
                )
            
            # Well-managed expenses
            ExpenseEntry.objects.create(
                user=self.user,
                category=rent_category,
                amount=Decimal('800'),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=5),
                notes='Monthly rent'
            )
            ExpenseEntry.objects.create(
                user=self.user,
                category=food_category,
                amount=Decimal(str(random.randint(280, 340))),
                currency=self.user.preferences.default_currency,
                date=current_date + timedelta(days=10),
                notes='Food expenses'
            )
            
            # Create invoices
            if current_date.month in [1, 2, 3, 4]:
                Invoice.objects.create(
                    user=self.user,
                    project=project2,
                    invoice_number=f'INV-{current_date.year}{current_date.month:02d}-{random.randint(100, 999)}',
                    client_name='Enterprise Corp',
                    amount=Decimal('15000'),
                    currency=self.user.preferences.default_currency,
                    tax_percentage=Decimal('10'),
                    status='paid',
                    issue_date=current_date + timedelta(days=1),
                    due_date=current_date + timedelta(days=30),
                    paid_date=current_date + timedelta(days=10)
                )
            
            # Major goals achieved
            if current_date.month == 1:
                # Update property goal
                property_goal = Goal.objects.filter(user=self.user, title='Buy Property').first()
                if property_goal:
                    property_goal.current_amount = Decimal('50000')
                    property_goal.status = 'achieved'
                    property_goal.save()
                
                # New ambitious goal
                Goal.objects.create(
                    user=self.user,
                    title='Early Retirement Fund',
                    description='Build retirement fund',
                    target_amount=Decimal('200000'),
                    current_amount=Decimal('50000'),
                    start_date=current_date,
                    end_date=current_date + timedelta(days=365),
                    status='active',
                    category='saving'
                )
            
            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1, day=1)
    
    def generate_all_years(self):
        """Generate data for all 5 years"""
        self.generate_year_1_struggles()
        self.generate_year_2_improvement()
        self.generate_year_3_stability()
        self.generate_year_4_growth()
        self.generate_year_5_success()
        
        # Generate quarterly reports
        self.generate_reports()
        
        # Generate notifications
        self.generate_notifications()
    
    def generate_reports(self):
        """Generate quarterly reports"""
        current_date = self.start_date
        while current_date < self.end_date:
            # Quarterly reports
            if current_date.month in [3, 6, 9, 12]:
                quarter_end = current_date.replace(day=28) + timedelta(days=4)
                quarter_end = quarter_end.replace(day=1) - timedelta(days=1)
                if quarter_end > self.end_date:
                    quarter_end = self.end_date
                
                quarter_start = current_date.replace(day=1)
                
                # Calculate totals
                from django.db.models import Sum
                total_income = IncomeEntry.objects.filter(
                    user=self.user,
                    date__gte=quarter_start,
                    date__lte=quarter_end
                ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
                
                total_expense = ExpenseEntry.objects.filter(
                    user=self.user,
                    date__gte=quarter_start,
                    date__lte=quarter_end
                ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
                
                ReportSnapshot.objects.create(
                    user=self.user,
                    title=f'Quarterly Report {quarter_start.strftime("%Y-Q%q")}',
                    period_start=quarter_start,
                    period_end=quarter_end,
                    total_income=total_income,
                    total_expense=total_expense,
                    net_balance=total_income - total_expense,
                    base_currency=self.user.preferences.default_currency,
                    goal_progress={}
                )
            
            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1, day=1)
    
    def generate_notifications(self):
        """Generate realistic notifications"""
        # Budget exceeded notifications
        budgets = Budget.objects.filter(user=self.user)
        for budget in budgets[:5]:  # First 5 budgets
            if budget.progress_percentage > 100:
                Notification.objects.create(
                    user=self.user,
                    type='danger',
                    title='Budget Exceeded',
                    message=f'Budget "{budget.name}" has been exceeded',
                    related_model='Budget',
                    related_id=budget.id,
                    is_read=False
                )
        
        # Goal proximity notifications
        goals = Goal.objects.filter(user=self.user, status='active')
        for goal in goals:
            if goal.progress_percentage >= 90:
                Notification.objects.create(
                    user=self.user,
                    type='success',
                    title='Goal Almost Achieved',
                    message=f'Goal "{goal.title}" is {goal.progress_percentage:.1f}% complete',
                    related_model='Goal',
                    related_id=goal.id,
                    is_read=False
                )
        
        # Report generated notifications
        reports = ReportSnapshot.objects.filter(user=self.user)[:3]
        for report in reports:
            Notification.objects.create(
                user=self.user,
                type='info',
                title='Report Generated',
                message=f'Report "{report.title}" has been generated',
                related_model='ReportSnapshot',
                related_id=report.id,
                is_read=False
            )

