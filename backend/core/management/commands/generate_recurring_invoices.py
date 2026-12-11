"""
Django management command to generate recurring invoices
Should be run daily via cron
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from core.services.recurring_invoice_service import generate_due_invoices, get_due_subscriptions
from core.services.notifications import notify_subscription_due
import logging

logger = logging.getLogger('core')


class Command(BaseCommand):
    help = 'Generate invoices for all due recurring invoices/subscriptions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user',
            type=str,
            default=None,
            help='Username to process (if not provided, processes all users)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Dry run mode - do not actually generate invoices'
        )

    def handle(self, *args, **options):
        username = options.get('user')
        dry_run = options.get('dry_run', False)
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No invoices will be generated'))
        
        if username:
            try:
                user = User.objects.get(username=username)
                users = [user]
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'User "{username}" not found'))
                return
        else:
            users = User.objects.all()
        
        total_invoices = 0
        total_expenses = 0
        
        for user in users:
            self.stdout.write(f'Processing user: {user.username}')
            
            if dry_run:
                # Just show what would be generated
                due_subscriptions = get_due_subscriptions(user)
                self.stdout.write(f'  Would generate {due_subscriptions.count()} invoices')
                for sub in due_subscriptions:
                    self.stdout.write(f'    - {sub.name} (due: {sub.next_due_date})')
            else:
                # Actually generate invoices
                result = generate_due_invoices(user=user)
                invoices_generated = result['invoices_generated']
                expenses_created = result['expenses_created']
                
                total_invoices += invoices_generated
                total_expenses += expenses_created
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'  Generated {invoices_generated} invoices and {expenses_created} expenses'
                    )
                )
                
                # Send notifications for due subscriptions
                due_subscriptions = get_due_subscriptions(user)
                for subscription in due_subscriptions:
                    if subscription.next_due_date == timezone.now().date():
                        notify_subscription_due(user, subscription)
        
        if not dry_run:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nTotal: {total_invoices} invoices generated, {total_expenses} expenses created'
                )
            )
        else:
            self.stdout.write(self.style.WARNING('\nDry run completed - no changes made'))

