"""
Test utilities and helpers
"""
from datetime import date, timedelta
from decimal import Decimal
import random


def random_date_in_range(start_date: date, end_date: date) -> date:
    """Generate a random date within the given range"""
    days_between = (end_date - start_date).days
    random_days = random.randint(0, days_between)
    return start_date + timedelta(days=random_days)


def random_decimal(min_value: Decimal, max_value: Decimal, decimal_places: int = 2) -> Decimal:
    """Generate a random Decimal within the given range"""
    delta = max_value - min_value
    random_value = min_value + Decimal(str(random.random())) * delta
    return round(random_value, decimal_places)


def month_start(year: int, month: int) -> date:
    """Get the first day of a month"""
    return date(year, month, 1)


def month_end(year: int, month: int) -> date:
    """Get the last day of a month"""
    if month == 12:
        return date(year, month, 31)
    next_month = month_start(year, month + 1)
    return next_month - timedelta(days=1)


def get_months_in_range(start_date: date, end_date: date):
    """Get all months between start_date and end_date"""
    months = []
    current = start_date.replace(day=1)
    while current <= end_date:
        months.append(month_end(current.year, current.month))
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)
    return months

