from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal


def validate_positive_amount(value):
    """Validate that amount is positive"""
    if value < 0:
        raise ValidationError('Amount must be positive')


def validate_date_range(start_date, end_date):
    """Validate that start_date is before end_date"""
    if start_date and end_date and start_date > end_date:
        raise ValidationError('Start date must be before end date')


def validate_future_date(value):
    """Validate that date is not in the future"""
    if value > timezone.now().date():
        raise ValidationError('Date cannot be in the future')


def validate_currency(value):
    """Validate that currency is supported"""
    supported_currencies = ['USD', 'EUR', 'SAR', 'AED', 'EGP', 'IQD']
    if value not in supported_currencies:
        raise ValidationError(f'Currency {value} is not supported')


def validate_goal_dates(start_date, end_date):
    """Validate goal dates"""
    if start_date > end_date:
        raise ValidationError('Goal start date must be before end date')
    
    if end_date < timezone.now().date():
        raise ValidationError('Goal end date cannot be in the past')


def validate_target_amount(value):
    """Validate that target amount is greater than zero"""
    if value <= 0:
        raise ValidationError('Target amount must be greater than zero')

