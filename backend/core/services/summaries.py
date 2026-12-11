from decimal import Decimal
from collections import defaultdict

from django.db.models import Q

from ..models import ExpenseEntry
from ..utils.dates import month_bounds, user_today
from .currency_exchange import convert_amount, sum_in_currency, user_currency


def ledger_summary(entries, user):
    currency = user_currency(user)
    today = user_today(user)
    month_start = month_bounds(today)[0]
    rows = list(entries.values_list('amount', 'currency', 'date'))
    total = sum_in_currency((row for row in rows if row[2] <= today), currency)
    month = sum_in_currency((row for row in rows if month_start <= row[2] <= today), currency)
    return {
        'currency': currency, 'count': len(rows),
        'total': str(total.quantize(Decimal('0.01'))),
        'month_to_date': str(month.quantize(Decimal('0.01'))),
    }


def budget_summary(budgets, user):
    currency = user_currency(user)
    today = user_today(user)
    active = list(budgets.filter(is_active=True, start_date__lte=today, end_date__gte=today))
    grouped = []
    for period in sorted({budget.period for budget in active}):
        budgets_for_period = [budget for budget in active if budget.period == period]
        unique_expenses = Q(pk__in=[])
        for budget in budgets_for_period:
            scope = Q(date__range=(budget.start_date, min(today, budget.end_date)))
            if budget.category_id:
                scope &= Q(category_id=budget.category_id)
            unique_expenses |= scope
        expenses = ExpenseEntry.objects.filter(unique_expenses, user=user)
        amount = sum_in_currency(((b.amount, b.currency, today) for b in budgets_for_period), currency)
        spent = sum_in_currency(expenses.values_list('amount', 'currency', 'date'), currency)
        grouped.append({
            'period': period, 'count': len(budgets_for_period),
            'allocated': str(amount.quantize(Decimal('0.01'))),
            'spent': str(spent.quantize(Decimal('0.01'))),
            'remaining': str((amount - spent).quantize(Decimal('0.01'))),
        })
    return {'currency': currency, 'periods': grouped}


def invoice_summary(invoices, user):
    currency = user_currency(user)
    today = user_today(user)
    totals = defaultdict(Decimal)
    statuses = {}
    clients = {}
    for invoice in invoices:
        status = 'overdue' if invoice.is_overdue else invoice.status
        if status in {'draft', 'cancelled'}:
            continue
        rate_date = (invoice.paid_date or invoice.issue_date) if status == 'paid' else today
        amount = convert_amount(invoice.total_amount, invoice.currency, currency, rate_date)
        totals['total'] += amount
        totals['paid' if status == 'paid' else 'outstanding'] += amount
        group = statuses.setdefault(status, {'count': 0, 'total': Decimal('0')})
        group['count'] += 1
        group['total'] += amount
        client = clients.setdefault(invoice.client_name, {'count': 0, 'total': Decimal('0')})
        client['count'] += 1
        client['total'] += amount

    return {
        'currency': currency,
        **{key: str(totals[key].quantize(Decimal('0.01'))) for key in ('total', 'paid', 'outstanding')},
        'statuses': {
            key: {'count': row['count'], 'total': str(row['total'].quantize(Decimal('0.01')))}
            for key, row in statuses.items()
        },
        'clients': [
            {'name': key, 'count': row['count'], 'total': str(row['total'].quantize(Decimal('0.01')))}
            for key, row in sorted(clients.items(), key=lambda item: item[1]['total'], reverse=True)[:5]
        ],
    }
