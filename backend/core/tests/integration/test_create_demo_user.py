from datetime import date
from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command
from django.db.models import Sum
from freezegun import freeze_time

from core.models import ExpenseEntry, IncomeEntry, ReportSnapshot


@pytest.mark.django_db
@freeze_time('2025-11-22 12:00:00')
def test_demo_reports_match_ledger_for_each_quarter():
    username = 'quarterly-report-test'
    call_command('create_demo_user', username=username, stdout=StringIO())

    reports = list(ReportSnapshot.objects.filter(user__username=username).order_by('period_start'))
    assert [(report.period_start, report.period_end) for report in reports] == [
        (date(2025, 1, 1), date(2025, 3, 31)),
        (date(2025, 4, 1), date(2025, 6, 30)),
        (date(2025, 7, 1), date(2025, 9, 30)),
        (date(2025, 10, 1), date(2025, 11, 22)),
    ]

    for quarter, report in enumerate(reports, start=1):
        assert report.title == f'Q{quarter} 2025 Financial Report'
        assert report.base_currency == 'IQD'
        totals = []
        for model in (IncomeEntry, ExpenseEntry):
            entries = model.objects.filter(
                user=report.user, date__range=(report.period_start, report.period_end),
            )
            assert set(entries.values_list('currency', flat=True).distinct()) == {'IQD'}
            total = entries.aggregate(total=Sum('amount'))['total']
            totals.append(total.quantize(Decimal('0.01')))

        income, expense = totals
        assert report.total_income == income
        assert report.total_expense == expense
        assert report.net_balance == income - expense
