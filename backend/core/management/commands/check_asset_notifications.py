"""
Django management command to check asset-related notifications
Should be run daily via cron to check:
- Insurance expiry
- Maintenance due dates
- Warranty expiry
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from core.models import Asset, AssetInsurance, AssetMaintenance
from core.services.notifications import (
    notify_insurance_expiring_soon,
    notify_insurance_expired,
    notify_maintenance_due,
    notify_warranty_expiring
)
import logging

logger = logging.getLogger('core')


class Command(BaseCommand):
    help = 'Check and send notifications for asset-related events (insurance expiry, maintenance, warranty)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user',
            type=str,
            default=None,
            help='Username to process (if not provided, processes all users)'
        )
        parser.add_argument(
            '--days-ahead',
            type=int,
            default=30,
            help='Number of days ahead to check for expiring items (default: 30)'
        )

    def handle(self, *args, **options):
        username = options.get('user')
        days_ahead = options.get('days_ahead', 30)
        
        if username:
            try:
                user = User.objects.get(username=username)
                users = [user]
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'User "{username}" not found'))
                return
        else:
            users = User.objects.all()
        
        total_notifications = 0
        
        for user in users:
            self.stdout.write(f'Processing user: {user.username}')
            user_notifications = 0
            
            # Check insurance expiry
            today = timezone.now().date()
            expiry_date = today + timedelta(days=days_ahead)
            
            insurances = AssetInsurance.objects.filter(
                asset__user=user,
                is_active=True
            ).select_related('asset')
            
            for insurance in insurances:
                # Check if expiring soon
                if today <= insurance.expiry_date <= expiry_date:
                    notify_insurance_expiring_soon(user, insurance, days_ahead)
                    user_notifications += 1
                    self.stdout.write(
                        f'  Insurance expiring: {insurance.asset.name} - {insurance.insurance_provider} '
                        f'(expires: {insurance.expiry_date})'
                    )
                
                # Check if expired
                if insurance.expiry_date < today:
                    notify_insurance_expired(user, insurance)
                    user_notifications += 1
                    self.stdout.write(
                        f'  Insurance expired: {insurance.asset.name} - {insurance.insurance_provider} '
                        f'(expired: {insurance.expiry_date})'
                    )
            
            # Check maintenance due dates
            maintenances = AssetMaintenance.objects.filter(
                asset__user=user,
                next_maintenance_date__isnull=False
            ).select_related('asset')
            
            for maintenance in maintenances:
                if maintenance.next_maintenance_date:
                    days_until = (maintenance.next_maintenance_date - today).days
                    if 0 <= days_until <= 7:
                        notify_maintenance_due(user, maintenance)
                        user_notifications += 1
                        self.stdout.write(
                            f'  Maintenance due: {maintenance.asset.name} '
                            f'(due: {maintenance.next_maintenance_date})'
                        )
            
            # Check warranty expiry
            assets = Asset.objects.filter(
                user=user,
                status='active',
                warranty_expiry__isnull=False
            )
            
            for asset in assets:
                if asset.warranty_expiry:
                    days_until = (asset.warranty_expiry - today).days
                    if 0 <= days_until <= 30:
                        notify_warranty_expiring(user, asset)
                        user_notifications += 1
                        self.stdout.write(
                            f'  Warranty expiring: {asset.name} '
                            f'(expires: {asset.warranty_expiry})'
                        )
            
            total_notifications += user_notifications
            if user_notifications > 0:
                self.stdout.write(
                    self.style.SUCCESS(f'  Sent {user_notifications} notifications')
                )
            else:
                self.stdout.write('  No notifications needed')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nTotal: {total_notifications} notifications sent'
            )
        )

