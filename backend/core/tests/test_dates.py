"""
Unit tests for the safe date-arithmetic helpers.
"""
from datetime import date

from core.utils.dates import add_months, add_years, month_to_date_periods, user_today


class TestAddMonths:
    def test_simple_add(self):
        assert add_months(date(2024, 1, 15), 1) == date(2024, 2, 15)

    def test_clamps_to_shorter_month(self):
        # Jan 31 + 1 month -> Feb (clamped to last day)
        assert add_months(date(2024, 1, 31), 1) == date(2024, 2, 29)  # leap year
        assert add_months(date(2023, 1, 31), 1) == date(2023, 2, 28)  # non-leap

    def test_year_rollover(self):
        assert add_months(date(2024, 12, 15), 1) == date(2025, 1, 15)

    def test_multiple_months(self):
        assert add_months(date(2024, 1, 31), 13) == date(2025, 2, 28)

    def test_negative_months(self):
        assert add_months(date(2024, 3, 31), -1) == date(2024, 2, 29)
        assert add_months(date(2024, 1, 15), -1) == date(2023, 12, 15)

    def test_does_not_raise_on_day_31(self):
        # The whole point: .replace(month=...) would raise here.
        for start_month in (1, 3, 5, 7, 8, 10, 12):
            add_months(date(2023, start_month, 31), 1)


class TestAddYears:
    def test_simple_add(self):
        assert add_years(date(2020, 6, 15), 3) == date(2023, 6, 15)

    def test_leap_day_clamps(self):
        assert add_years(date(2024, 2, 29), 1) == date(2025, 2, 28)

    def test_leap_day_to_leap_year(self):
        assert add_years(date(2024, 2, 29), 4) == date(2028, 2, 29)


def test_short_month_does_not_change_the_recurrence_anchor():
    february = add_months(date(2026, 1, 31), 1)
    assert february == date(2026, 2, 28)
    assert add_months(february, 1, anchor_day=31) == date(2026, 3, 31)


def test_month_to_date_stops_at_the_equivalent_day_or_month_end():
    assert month_to_date_periods(date(2026, 3, 30)) == (
        date(2026, 3, 1), date(2026, 3, 30), date(2026, 2, 1), date(2026, 2, 28),
    )


def test_user_calendar_date_differs_from_utc_at_midnight():
    from types import SimpleNamespace
    from freezegun import freeze_time

    user = SimpleNamespace(preferences=SimpleNamespace(timezone='Asia/Baghdad'))
    with freeze_time('2026-12-10 22:00:00+00:00'):
        assert user_today(user) == date(2026, 12, 11)
