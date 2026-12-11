"""
Shared helpers for the analytics audit tests (not collected by pytest because the
file name does not start with ``test_``).

All helpers create *explicit* rows (no fuzzy factory values) so that every
expected number in the tests can be computed by hand.
"""
from datetime import date, timedelta
from decimal import Decimal

from core.models import CurrencyExchangeRate
from core.tests.fixtures.factories import (
    ExpenseCategoryFactory,
    ExpenseEntryFactory,
    IncomeEntryFactory,
    IncomeSourceFactory,
)

# Fixed, easy-to-multiply rates (all quoted *to USD*, the base currency of the
# ``test_user`` fixture).
RATES_TO_USD = {
    'EUR': Decimal('1.10'),
    'SAR': Decimal('0.25'),
    'IQD': Decimal('0.001'),
    'AED': Decimal('0.27'),
    'EGP': Decimal('0.02'),
}


def seed_rates(rates=None, on=None):
    """Add quotes throughout the financial periods used by synthetic fixtures."""
    from django.utils import timezone

    today = timezone.now().date()
    dates = [on] if on else [today + timedelta(days=offset) for offset in range(-210, 44, 14)]
    for rate_date in dates:
        for cur, rate in (rates or RATES_TO_USD).items():
            CurrencyExchangeRate.objects.update_or_create(
                from_currency=cur, to_currency='USD', date=rate_date, defaults={'rate': rate},
            )


def make_source(user, name='Salary'):
    return IncomeSourceFactory(user=user, name=name, type='salary', currency='USD')


def make_category(user, name='Food'):
    return ExpenseCategoryFactory(user=user, name=name, type='variable')


def add_income(user, amount, on, currency='USD', source=None):
    source = source or make_source(user)
    return IncomeEntryFactory(
        user=user, source=source, amount=Decimal(str(amount)), date=on,
        currency=currency, notes='',
    )


def add_expense(user, amount, on, currency='USD', category=None):
    category = category or make_category(user)
    return ExpenseEntryFactory(
        user=user, category=category, amount=Decimal(str(amount)), date=on,
        currency=currency, notes='',
    )
