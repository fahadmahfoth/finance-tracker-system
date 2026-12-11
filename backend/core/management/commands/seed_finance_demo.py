from datetime import date, datetime, timedelta
import calendar
import random
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from core.models import (
    ActivityLog,
    AutoReportSettings,
    Budget,
    ExpenseCategory,
    ExpenseEntry,
    Goal,
    IncomeEntry,
    IncomeSource,
    Invoice,
    Notification,
    Project,
    ReportSnapshot,
    UserPreferences,
    UserProfile,
)


def month_start_for(offset_months: int) -> date:
    today = timezone.now().date()
    base_year = today.year
    base_month = today.month
    total_months = (base_year * 12 + base_month - 1) - offset_months
    year = total_months // 12
    month = total_months % 12 + 1
    return date(year, month, 1)


def month_end_for(month_start: date) -> date:
    last_day = calendar.monthrange(month_start.year, month_start.month)[1]
    return date(month_start.year, month_start.month, last_day)


class Command(BaseCommand):
    help = 'Seed two years of diversified IQD demo data for a demo account.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='finance_demo', help='Username to seed data for')
        parser.add_argument('--password', default='ChangeMe123!', help='Password to set if the user is created')

    @transaction.atomic
    def handle(self, *args, **options):
        random.seed(42)
        username = options['username']
        password = options['password']

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': f'{username}@example.com',
                'first_name': 'Demo',
                'last_name': 'User',
            },
        )
        if created:
            user.set_password(password)
            user.save()

        profile, _ = UserProfile.objects.get_or_create(
            user=user,
            defaults={'full_name': 'Demo User', 'role': 'owner'},
        )
        profile.full_name = 'Demo User'
        profile.role = 'owner'
        profile.save()

        preferences, _ = UserPreferences.objects.get_or_create(
            user=user,
            defaults={
                'default_currency': 'IQD',
                'timezone': 'Asia/Baghdad',
                'date_format': 'DD/MM/YYYY',
                'number_format': 'ar-IQ',
            },
        )
        preferences.default_currency = 'IQD'
        preferences.timezone = 'Asia/Baghdad'
        preferences.date_format = 'DD/MM/YYYY'
        preferences.number_format = 'ar-IQ'
        preferences.save()

        AutoReportSettings.objects.update_or_create(
            user=user,
            defaults={'enabled': True},
        )

        # Clear existing finance data for a clean slate
        models_to_clear = [
            ActivityLog,
            ReportSnapshot,
            Invoice,
            Budget,
            ExpenseEntry,
            ExpenseCategory,
            IncomeEntry,
            IncomeSource,
            Project,
            Goal,
            Notification,
        ]
        for model in models_to_clear:
            model.objects.filter(user=user).delete()

        # Income sources
        income_sources_specs = [
            ('الراتب الأساسي', 'salary'),
            ('أعمال حرة', 'freelance'),
            ('استثمار دوري', 'investment'),
        ]
        income_sources = []
        for name, kind in income_sources_specs:
            source = IncomeSource.objects.create(
                user=user,
                name=name,
                type=kind,
                currency='IQD',
            )
            income_sources.append(source)

        # Expense categories
        expense_categories_specs = [
            ('الإيجار', 'fixed'),
            ('المرافق والخدمات', 'fixed'),
            ('المستلزمات المكتبية', 'variable'),
            ('المواصلات', 'variable'),
            ('التسويق', 'variable'),
            ('الترفيه والضيافة', 'variable'),
        ]
        expense_categories = []
        for name, cat_type in expense_categories_specs:
            category = ExpenseCategory.objects.create(
                user=user,
                name=name,
                type=cat_type,
                monthly_limit=Decimal('2500000') if cat_type == 'variable' else Decimal('4000000'),
            )
            expense_categories.append(category)

        # Projects
        projects_data = [
            ('مشروع تطوير تطبيق', 'شركة رائد التقنية', Decimal('35000000'), Decimal('22000000')),
            ('استشارة مالية متقدمة', 'مصرف الرافدين', Decimal('18000000'), Decimal('9500000')),
        ]
        projects = []
        for idx, (title, client, budget_amount, cost_estimate) in enumerate(projects_data, start=1):
            project = Project.objects.create(
                user=user,
                client_name=client,
                title=title,
                budget=budget_amount,
                cost_estimate=cost_estimate,
                status='active' if idx == 1 else 'completed',
                start_date=month_start_for(24 - idx * 5),
                end_date=month_end_for(month_start_for(max(0, 24 - idx * 5 - 2))),
            )
            projects.append(project)

        # Goals
        goals_data = [
            {
                'title': 'صندوق الطوارئ',
                'description': 'تكوين احتياطي نقدي يغطي ستة أشهر من المصاريف',
                'target': Decimal('250000000'),
                'current': Decimal('210000000'),
                'status': 'active',
                'category': 'saving',
            },
            {
                'title': 'توسعة المكتب',
                'description': 'تجهيز مساحة إضافية لفريق التسويق',
                'target': Decimal('150000000'),
                'current': Decimal('150000000'),
                'status': 'achieved',
                'category': 'expense_reduction',
            },
        ]
        base_goal_start = month_start_for(23)
        for idx, data in enumerate(goals_data):
            Goal.objects.create(
                user=user,
                title=data['title'],
                description=data['description'],
                target_amount=data['target'],
                current_amount=data['current'],
                start_date=base_goal_start,
                end_date=month_end_for(month_start_for(11 - idx * 6)),
                status=data['status'],
                category=data['category'],
            )

        # Create monthly data for last 24 months
        for offset in range(23, -1, -1):
            month_start = month_start_for(offset)
            month_end = month_end_for(month_start)

            # Income entries
            for source in income_sources:
                base_amount = {
                    'salary': Decimal('3500000'),
                    'freelance': Decimal('1200000'),
                    'investment': Decimal('900000'),
                }[source.type]
                variance = Decimal(random.randint(-200000, 250000))
                amount = base_amount + variance
                IncomeEntry.objects.create(
                    user=user,
                    source=source,
                    amount=amount,
                    currency='IQD',
                    date=month_start + timedelta(days=random.randint(0, 4)),
                    notes=f'تحويل {source.name} لشهر {month_start.strftime("%B %Y")}',
                )

            # Expense entries
            for category in expense_categories:
                entries_count = 2 if category.type == 'fixed' else 4
                for _ in range(entries_count):
                    base_amount = Decimal('2000000') if category.type == 'fixed' else Decimal('750000')
                    variance = Decimal(random.randint(-250000, 250000))
                    amount = max(Decimal('50000'), base_amount + variance)
                    ExpenseEntry.objects.create(
                        user=user,
                        category=category,
                        amount=amount,
                        currency='IQD',
                        date=month_start + timedelta(days=random.randint(5, 25)),
                        notes=f'{category.name} لشهر {month_start.strftime("%m-%Y")}',
                    )

            # Budgets per category
            for category in expense_categories:
                Budget.objects.create(
                    user=user,
                    category=category,
                    name=f'ميزانية {category.name} {month_start.strftime("%m-%Y")}',
                    amount=Decimal('4500000') if category.type == 'fixed' else Decimal('3000000'),
                    currency='IQD',
                    period='monthly',
                    start_date=month_start,
                    end_date=month_end,
                    is_active=offset < 1,
                )

            # Quarterly invoices and report snapshots
            if month_start.month in {1, 4, 7, 10}:
                invoice_number = f'INV-{month_start.year}{month_start.month:02d}-{random.randint(100, 999)}'
                invoice_amount = Decimal(random.randint(8000000, 15000000))
                status = random.choice(['paid', 'sent', 'paid', 'paid'])
                paid_date = month_start + timedelta(days=20) if status == 'paid' else None
                Invoice.objects.create(
                    user=user,
                    project=random.choice(projects),
                    invoice_number=invoice_number,
                    client_name=random.choice(['شركة آرام', 'مصنع الرافد', 'مؤسسة النجف']),
                    client_email='client@example.com',
                    client_address='بغداد - العراق',
                    amount=invoice_amount,
                    currency='IQD',
                    tax_percentage=Decimal('5'),
                    discount_percentage=Decimal('2'),
                    status=status,
                    issue_date=month_start + timedelta(days=3),
                    due_date=month_start + timedelta(days=30),
                    paid_date=paid_date,
                    notes='فاتورة مجدولة مرتبطة بخدمات استشارية.',
                    items=[
                        {'description': 'خدمات استشارية', 'quantity': 1, 'unit_price': str(invoice_amount)},
                        {'description': 'دعم فني', 'quantity': 1, 'unit_price': '450000'}
                    ],
                )

            if month_start.month in {3, 6, 9, 12}:
                income_agg = IncomeEntry.objects.filter(
                    user=user,
                    date__gte=month_start,
                    date__lte=month_end,
                ).aggregate(total=Sum('amount'))
                expense_agg = ExpenseEntry.objects.filter(
                    user=user,
                    date__gte=month_start,
                    date__lte=month_end,
                ).aggregate(total=Sum('amount'))
                total_income = income_agg['total'] or Decimal('0')
                total_expense = expense_agg['total'] or Decimal('0')

                ReportSnapshot.objects.create(
                    user=user,
                    title=f'تقرير مالي ربع سنوي {month_start.strftime("%Y-%m")}',
                    period_start=month_start,
                    period_end=month_end,
                    total_income=total_income,
                    total_expense=total_expense,
                    net_balance=total_income - total_expense,
                    base_currency='IQD',
                    goal_progress={g.title: float(g.progress_percentage) for g in Goal.objects.filter(user=user)},
                )

        # Notifications
        notification_messages = [
            ('success', 'تم الوصول إلى 80٪ من هدف صندوق الطوارئ', 'goal', None),
            ('warning', 'إنفاق التسويق تجاوز الحد الشهري المقترح', 'budget', None),
            ('info', 'تم إصدار تقرير الربع الأخير وبات متاحاً للمراجعة', 'report', None),
        ]
        for notif_type, title, related_model, related_id in notification_messages:
            Notification.objects.create(
                user=user,
                type=notif_type,
                title=title,
                message='تم إنشاء هذا الإشعار ضمن بيانات العرض التجريبية.',
                related_model=related_model,
                related_id=related_id,
                is_read=False,
            )

        ActivityLog.objects.create(
            user=user,
            action='import',
            model_name='DemoData',
            description='تم استيراد بيانات العرض لمدة عامين.',
            ip_address='127.0.0.1',
            user_agent='seed-script',
        )

        self.stdout.write(self.style.SUCCESS(f'تم إنشاء بيانات مالية تجريبية لمدة عامين بالعملة العراقية للمستخدم {username}.'))
