from datetime import timedelta
from decimal import Decimal

from ..models import ExpenseEntry, IncomeEntry, RecurringInvoice
from ..utils.dates import add_months, user_today
from .currency_exchange import convert_amount, sum_in_currency, user_currency
from .recurring_invoice_service import occurrences_between


def _forecast(user, model, field, periods, subscriptions=()):
    """Use a flat, trailing 90-day rate and add known dates of recurring bills."""
    today = user_today(user)
    currency = user_currency(user)
    start = today - timedelta(days=179)
    queryset = model.objects.filter(user=user, date__range=(start, today))
    if model is ExpenseEntry:
        queryset = queryset.filter(subscription_invoice__isnull=True)
    rows = list(queryset.order_by('date').values_list('amount', 'currency', 'date'))
    covered = (today - rows[0][2]).days + 1 if rows else 0
    recent = [row for row in rows if row[2] > today - timedelta(days=90)]
    recent_days = min(90, covered)
    available = covered >= 60
    daily_average = sum_in_currency(recent, currency) / recent_days if available else None
    historical = sum_in_currency(rows, currency) * 30 / covered if available else None

    forecasts = []
    for period in range(1, periods + 1):
        first = add_months(today, period - 1) + timedelta(days=1)
        last = add_months(today, period)
        base = max(Decimal('0'), daily_average) * ((last - first).days + 1) if available else None
        recurring = Decimal('0')
        for subscription in subscriptions:
            count = sum(1 for _ in occurrences_between(subscription, first, last))
            if count:
                recurring += count * convert_amount(subscription.amount, subscription.currency, currency, today)
        forecasts.append({
            'month': period, 'from': first.isoformat(), 'to': last.isoformat(),
            field: float(base + recurring) if base is not None else None,
            'scheduled_expenses': float(recurring),
            'confidence': 'low' if available else 'insufficient_data',
        })
    return {
        'currency': currency,
        'status': 'estimated' if available else 'insufficient_data',
        'historical_average': float(historical) if historical is not None else None,
        'recent_average': float(daily_average * 30) if daily_average is not None else None,
        'growth_rate': None,
        'predictions': forecasts,
    }


def predict_future_income(user, months_ahead=3):
    return _forecast(user, IncomeEntry, 'predicted_income', months_ahead)


def predict_future_expenses(user, months_ahead=3):
    subscriptions = list(RecurringInvoice.objects.filter(user=user, is_active=True, status='active'))
    return _forecast(user, ExpenseEntry, 'predicted_expense', months_ahead, subscriptions)


def predict_goal_achievement(user, goal):
    from .analytics import goal_measurement

    days_remaining = goal.days_remaining
    remaining = max(Decimal('0'), goal.target_amount - goal.current_amount)
    if remaining == 0 or days_remaining <= 0:
        return {
            'achievable': remaining == 0, 'required_daily': 0.0,
            'message': 'Goal reached' if remaining == 0 else 'Goal period has ended',
            'confidence': 'high',
        }
    end = user_today(user)
    start = end - timedelta(days=29)
    required = remaining / days_remaining
    measured = goal_measurement(user, goal, start, end)
    if measured is None:
        return {
            'achievable': None, 'required_daily': float(required),
            'historical_daily': None, 'confidence': 'low', 'message': 'Insufficient baseline data',
        }
    average = measured / 30
    return {
        'achievable': average >= required,
        'required_daily': float(required), 'historical_daily': float(average),
        'confidence': 'low', 'message': 'Estimate based on the last 30 days',
    }
