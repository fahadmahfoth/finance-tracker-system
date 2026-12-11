from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import (
    Goal, IncomeEntry, ExpenseEntry, Project, ReportSnapshot,
    Budget, Invoice, Notification, UserPreferences
)
import json
from datetime import datetime


class Command(BaseCommand):
    help = 'Backup all user data to JSON file'
    
    def add_arguments(self, parser):
        parser.add_argument('--user', type=str, help='Username to backup')
        parser.add_argument('--output', type=str, default='backup.json', help='Output filename')
    
    def handle(self, *args, **options):
        username = options.get('user')
        output_file = options.get('output')
        
        if username:
            try:
                user = User.objects.get(username=username)
                users = [user]
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'User {username} not found'))
                return
        else:
            users = User.objects.all()
        
        backup_data = []
        
        for user in users:
            user_data = {
                'username': user.username,
                'email': user.email,
                'goals': list(Goal.objects.filter(user=user).values()),
                'income_entries': list(IncomeEntry.objects.filter(user=user).values()),
                'expense_entries': list(ExpenseEntry.objects.filter(user=user).values()),
                'projects': list(Project.objects.filter(user=user).values()),
                'reports': list(ReportSnapshot.objects.filter(user=user).values()),
                'budgets': list(Budget.objects.filter(user=user).values()),
                'invoices': list(Invoice.objects.filter(user=user).values()),
            }
            
            # Convert datetime objects to strings
            user_data = json.loads(json.dumps(user_data, default=str))
            backup_data.append(user_data)
        
        with open(output_file, 'w') as f:
            json.dump(backup_data, f, indent=2)
        
        self.stdout.write(self.style.SUCCESS(f'Backup completed: {output_file}'))

