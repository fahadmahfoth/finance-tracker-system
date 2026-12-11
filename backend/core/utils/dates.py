"""
Safe date arithmetic helpers.

Python's ``date.replace(month=...)`` / ``replace(year=...)`` raise ``ValueError``
when the target month has fewer days than the source day (e.g. Jan 31 -> Feb),
and are easy to misuse for month/year rollover. These helpers add months/years
while clamping the day to the last valid day of the target month.
"""
import calendar
from decimal import Decimal
from datetime import date, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone


def add_months(source_date, months, *, anchor_day=None):
    """Return ``source_date`` shifted by ``months`` (may be negative).

    The day is clamped to the last valid day of the resulting month, so
    ``add_months(date(2024, 1, 31), 1) == date(2024, 2, 29)``.
    """
    month_index = source_date.month - 1 + months
    year = source_date.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(anchor_day or source_date.day, last_day)
    return date(year, month, day)


def add_years(source_date, years):
    """Return ``source_date`` shifted by ``years``.

    Feb 29 in a leap year clamps to Feb 28 in a non-leap target year.
    """
    return add_months(source_date, years * 12)


def user_today(user=None):
    """Calendar date in the user's preferred timezone."""
    preferences = getattr(user, 'preferences', None)
    zone = getattr(preferences, 'timezone', None)
    try:
        tz = ZoneInfo(zone) if zone else timezone.get_default_timezone()
    except ZoneInfoNotFoundError:
        tz = timezone.get_default_timezone()
    return timezone.localdate(timezone=tz)


def month_bounds(day):
    first = day.replace(day=1)
    return first, add_months(first, 1) - timedelta(days=1)


def month_to_date_periods(day):
    current_start, _ = month_bounds(day)
    previous_start, _ = month_bounds(add_months(day, -1))
    return current_start, day, previous_start, add_months(day, -1)


def advance_occurrence(day, schedule, *, anchor_day=None, custom_days=None):
    if schedule in {'weekly', 'biweekly'}:
        return day + timedelta(days=7 if schedule == 'weekly' else 14)
    if schedule in {'monthly', 'quarterly', 'yearly'}:
        months = {'monthly': 1, 'quarterly': 3, 'yearly': 12}[schedule]
        return add_months(day, months, anchor_day=anchor_day)
    if schedule == 'custom' and custom_days and custom_days > 0:
        return day + timedelta(days=custom_days)
    return None


def next_occurrence(anchor, schedule, on_or_after):
    if anchor >= on_or_after:
        return anchor
    if schedule in {'weekly', 'biweekly'}:
        interval = 7 if schedule == 'weekly' else 14
        periods = ((on_or_after - anchor).days + interval - 1) // interval
        return anchor + timedelta(days=interval * periods)
    interval = {'monthly': 1, 'quarterly': 3, 'yearly': 12}.get(schedule)
    if interval is None:
        return None
    months = (on_or_after.year - anchor.year) * 12 + on_or_after.month - anchor.month
    offset = months // interval * interval
    due = add_months(anchor, offset)
    return due if due >= on_or_after else add_months(anchor, offset + interval)


def elapsed_years(start, end):
    if end < start:
        return Decimal('0')
    years = end.year - start.year
    if add_years(start, years) > end:
        years -= 1
    anniversary = add_years(start, years)
    span = (add_years(start, years + 1) - anniversary).days
    return Decimal(years) + Decimal((end - anniversary).days) / span


def occurrence_count(anchor, schedule, final_date):
    if final_date < anchor:
        return 0
    if schedule in {'weekly', 'biweekly'}:
        interval = 7 if schedule == 'weekly' else 14
        return (final_date - anchor).days // interval + 1
    interval = {'monthly': 1, 'quarterly': 3, 'yearly': 12}.get(schedule)
    if interval is None:
        return 1
    months = (final_date.year - anchor.year) * 12 + final_date.month - anchor.month
    periods = months // interval
    return periods + int(add_months(anchor, periods * interval) <= final_date)
