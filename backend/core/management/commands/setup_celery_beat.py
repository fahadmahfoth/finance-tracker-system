"""
Management command to setup Celery Beat periodic tasks
"""
from django.core.management.base import BaseCommand
from django_celery_beat.models import PeriodicTask, IntervalSchedule, CrontabSchedule
from django.utils import timezone


class Command(BaseCommand):
    help = 'Setup Celery Beat periodic tasks for AI learning system'

    def handle(self, *args, **options):
        self.stdout.write('Setting up Celery Beat periodic tasks...')
        
        # Create interval schedules
        daily, _ = IntervalSchedule.objects.get_or_create(
            every=1,
            period=IntervalSchedule.DAYS,
        )
        
        # For weekly, use 7 days
        weekly, _ = IntervalSchedule.objects.get_or_create(
            every=7,
            period=IntervalSchedule.DAYS,
        )
        
        # For monthly, use 30 days
        monthly, _ = IntervalSchedule.objects.get_or_create(
            every=30,
            period=IntervalSchedule.DAYS,
        )
        
        # Task 1: Update user behavior profiles (Daily)
        task1, created = PeriodicTask.objects.get_or_create(
            name='Update User Behavior Profiles',
            defaults={
                'task': 'core.tasks.update_user_behavior_profiles',
                'interval': daily,
                'enabled': True,
                'description': 'Update behavior profiles for all users daily',
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('✓ Created: Update User Behavior Profiles (Daily)'))
        else:
            self.stdout.write('  Already exists: Update User Behavior Profiles')
        
        # Task 2: Generate recommendations (Weekly)
        task2, created = PeriodicTask.objects.get_or_create(
            name='Generate AI Recommendations',
            defaults={
                'task': 'core.tasks.generate_recommendations',
                'interval': weekly,
                'enabled': True,
                'description': 'Generate AI recommendations for all users weekly',
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('✓ Created: Generate AI Recommendations (Weekly)'))
        else:
            self.stdout.write('  Already exists: Generate AI Recommendations')
        
        # Task 3: Train ML models (Monthly)
        task3, created = PeriodicTask.objects.get_or_create(
            name='Train ML Models',
            defaults={
                'task': 'core.tasks.train_ml_models',
                'interval': monthly,
                'enabled': True,
                'description': 'Train ML models for users with sufficient data monthly',
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('✓ Created: Train ML Models (Monthly)'))
        else:
            self.stdout.write('  Already exists: Train ML Models')
        
        # Task 4: Generate admin reports (Weekly)
        task4, created = PeriodicTask.objects.get_or_create(
            name='Generate Admin Reports',
            defaults={
                'task': 'core.tasks.generate_admin_reports',
                'interval': weekly,
                'enabled': True,
                'description': 'Generate admin reports for project owners weekly',
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('✓ Created: Generate Admin Reports (Weekly)'))
        else:
            self.stdout.write('  Already exists: Generate Admin Reports')
        
        # Task 5: Cleanup expired recommendations (Daily)
        task5, created = PeriodicTask.objects.get_or_create(
            name='Cleanup Expired Recommendations',
            defaults={
                'task': 'core.tasks.cleanup_expired_recommendations',
                'interval': daily,
                'enabled': True,
                'description': 'Mark expired recommendations as read daily',
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('✓ Created: Cleanup Expired Recommendations (Daily)'))
        else:
            self.stdout.write('  Already exists: Cleanup Expired Recommendations')
        
        self.stdout.write(self.style.SUCCESS('\n✓ All Celery Beat tasks have been set up!'))
        self.stdout.write('\nTo start Celery Beat scheduler, run:')
        self.stdout.write('  celery -A config beat -l info')
        self.stdout.write('\nTo start Celery worker, run:')
        self.stdout.write('  celery -A config worker -l info')

