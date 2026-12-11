from collections import defaultdict
from decimal import Decimal

from django.db.models import Q

from ..models import ExpenseEntry, Goal, IncomeEntry, ReportSnapshot
from .currency_exchange import convert_amount, sum_in_currency, user_currency


def report_values(user, start, end):
    currency = user_currency(user)
    totals = []
    details = {'version': 1}
    for model, relation, key in (
        (IncomeEntry, 'source', 'top_income_source'),
        (ExpenseEntry, 'category', 'top_expense_category'),
    ):
        rows = model.objects.filter(user=user, date__range=(start, end)).values_list(
            'amount', 'currency', 'date', f'{relation}__name',
        )
        rates = {}
        groups = defaultdict(Decimal)
        for amount, code, on, name in rows:
            quote_key = (code, on)
            if quote_key not in rates:
                rates[quote_key] = convert_amount(Decimal('1'), code, currency, on)
            groups[name] += amount * rates[quote_key]
        totals.append(sum(groups.values(), Decimal('0')).quantize(Decimal('0.01')))
        top = max(groups, key=groups.get) if groups else None
        details[key] = {'name': top, 'total': str(groups[top].quantize(Decimal('0.01')))} if top else None

    goals = Goal.objects.filter(user=user, status='active')
    income, expense = totals
    return {
        'base_currency': currency, 'total_income': income, 'total_expense': expense,
        'net_balance': income - expense,
        'goal_progress': {
            goal.pk: {
                'title': goal.title, 'current': str(goal.current_amount),
                'target': str(goal.target_amount), 'progress': float(goal.progress_percentage),
            }
            for goal in goals
        },
        'snapshot_details': details,
    }


def create_report_snapshot(user, start, end, title):
    return ReportSnapshot.objects.create(
        user=user, title=title, period_start=start, period_end=end, **report_values(user, start, end),
    )


def totals_for_report_periods(user, reports):
    currency = user_currency(user)
    ranges = Q(pk__in=[])
    for start, end in reports.values_list('period_start', 'period_end').distinct():
        ranges |= Q(date__range=(start, end))
    income, expense = (
        sum_in_currency(
            model.objects.filter(ranges, user=user).values_list('amount', 'currency', 'date'),
            currency,
        ).quantize(Decimal('0.01'))
        for model in (IncomeEntry, ExpenseEntry)
    )
    return {
        'base_currency': currency,
        'total_income': str(income),
        'total_expense': str(expense),
        'net_balance': str(income - expense),
    }
