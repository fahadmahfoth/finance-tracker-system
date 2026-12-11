from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import UserPreferences, UserProfile


class Command(BaseCommand):
    help = 'Create a local owner account with an interactively chosen password.'

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True)
        parser.add_argument('--email', required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        username, email = options['username'], options['email']
        User = get_user_model()
        if User.objects.filter(username=username).exists():
            raise CommandError(f'User "{username}" already exists.')

        password = getpass('Password: ')
        if password != getpass('Password (again): '):
            raise CommandError('Passwords do not match.')
        try:
            validate_password(password, user=User(username=username, email=email))
        except ValidationError as error:
            raise CommandError(' '.join(error.messages)) from error

        user = User.objects.create_superuser(username=username, email=email, password=password)
        UserProfile.objects.create(user=user, full_name=username, role='owner')
        UserPreferences.objects.create(user=user, default_currency='USD')
        self.stdout.write(self.style.SUCCESS(f'Owner "{username}" created.'))
