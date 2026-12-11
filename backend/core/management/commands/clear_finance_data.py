from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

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
)

MODELS_TO_CLEAR = [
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
    AutoReportSettings,
]


class Command(BaseCommand):
    help = 'Clear all finance-related data for a user while preserving the account.'

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True, help='Username to wipe finance data for')

    def handle(self, *args, **options):
        username = options['username']

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User {username} does not exist.'))
            return

        for model in MODELS_TO_CLEAR:
            deleted_count, _ = model.objects.filter(user=user).delete()
            self.stdout.write(f'{model.__name__}: deleted {deleted_count}')

        self.stdout.write(self.style.SUCCESS(f'تم حذف جميع البيانات المالية للمستخدم {username} مع الإبقاء على الحساب.'))
