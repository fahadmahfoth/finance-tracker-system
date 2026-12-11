from django.db.models import Sum, Avg, Q
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
from ..models import IncomeEntry, ExpenseEntry, Goal, Debt, RecurringInvoice, Asset
from .currency_exchange import convert_to_base_currency


def calculate_saving_rate(user, period_start, period_end):
    """Calculate saving rate percentage"""
    # Get income entries and convert to base currency
    income_entries = IncomeEntry.objects.filter(
        user=user,
        date__gte=period_start,
        date__lte=period_end
    )
    
    total_income = Decimal('0')
    for entry in income_entries:
        converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
        total_income += converted_amount
    
    # Get expense entries and convert to base currency
    expense_entries = ExpenseEntry.objects.filter(
        user=user,
        date__gte=period_start,
        date__lte=period_end
    )
    
    total_expense = Decimal('0')
    for entry in expense_entries:
        converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
        total_expense += converted_amount
    
    if total_income == 0:
        return 0
    
    net_income = total_income - total_expense
    saving_rate = (net_income / total_income) * 100
    return float(saving_rate)


def calculate_net_income(user, period_start, period_end):
    """Calculate net income"""
    # Get income entries and convert to base currency
    income_entries = IncomeEntry.objects.filter(
        user=user,
        date__gte=period_start,
        date__lte=period_end
    )
    
    total_income = Decimal('0')
    for entry in income_entries:
        converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
        total_income += converted_amount
    
    # Get expense entries and convert to base currency
    expense_entries = ExpenseEntry.objects.filter(
        user=user,
        date__gte=period_start,
        date__lte=period_end
    )
    
    total_expense = Decimal('0')
    for entry in expense_entries:
        converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
        total_expense += converted_amount
    
    return float(total_income - total_expense)


def calculate_average_expense(user, period_start, period_end):
    """Calculate average daily expense"""
    # Get expense entries and convert to base currency
    expense_entries = ExpenseEntry.objects.filter(
        user=user,
        date__gte=period_start,
        date__lte=period_end
    )
    
    total_expense = Decimal('0')
    for entry in expense_entries:
        converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
        total_expense += converted_amount
    
    days = (period_end - period_start).days + 1
    if days <= 0:
        # Guard against an inverted range (end before start).
        return 0

    return float(total_expense / days)


def calculate_cashflow_trend(user, period_start, period_end):
    """Calculate cashflow trend (daily breakdown)"""
    daily_data = []
    current_date = period_start
    
    while current_date <= period_end:
        # Get income entries and convert to base currency
        income_entries = IncomeEntry.objects.filter(
            user=user,
            date=current_date
        )
        daily_income = Decimal('0')
        for entry in income_entries:
            converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
            daily_income += converted_amount
        
        # Get expense entries and convert to base currency
        expense_entries = ExpenseEntry.objects.filter(
            user=user,
            date=current_date
        )
        daily_expense = Decimal('0')
        for entry in expense_entries:
            converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
            daily_expense += converted_amount
        
        daily_data.append({
            'date': current_date.isoformat(),
            'income': float(daily_income),
            'expense': float(daily_expense),
            'net': float(daily_income - daily_expense)
        })
        
        current_date += timedelta(days=1)
    
    return daily_data


def compare_periods(user, current_start, current_end, previous_start, previous_end):
    """Compare two periods"""
    # Current period - convert to base currency
    current_income_entries = IncomeEntry.objects.filter(
        user=user,
        date__gte=current_start,
        date__lte=current_end
    )
    current_income = Decimal('0')
    for entry in current_income_entries:
        converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
        current_income += converted_amount
    
    current_expense_entries = ExpenseEntry.objects.filter(
        user=user,
        date__gte=current_start,
        date__lte=current_end
    )
    current_expense = Decimal('0')
    for entry in current_expense_entries:
        converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
        current_expense += converted_amount
    
    # Previous period - convert to base currency
    previous_income_entries = IncomeEntry.objects.filter(
        user=user,
        date__gte=previous_start,
        date__lte=previous_end
    )
    previous_income = Decimal('0')
    for entry in previous_income_entries:
        converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
        previous_income += converted_amount
    
    previous_expense_entries = ExpenseEntry.objects.filter(
        user=user,
        date__gte=previous_start,
        date__lte=previous_end
    )
    previous_expense = Decimal('0')
    for entry in previous_expense_entries:
        converted_amount = convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
        previous_expense += converted_amount
    
    # Calculate changes
    income_change = None
    expense_change = None
    
    if previous_income > 0:
        income_change = ((current_income - previous_income) / previous_income) * 100
    
    if previous_expense > 0:
        expense_change = ((current_expense - previous_expense) / previous_expense) * 100
    
    return {
        'current': {
            'income': float(current_income),
            'expense': float(current_expense),
            'net': float(current_income - current_expense)
        },
        'previous': {
            'income': float(previous_income),
            'expense': float(previous_expense),
            'net': float(previous_income - previous_expense)
        },
        'changes': {
            'income_percentage': float(income_change) if income_change is not None else None,
            'expense_percentage': float(expense_change) if expense_change is not None else None,
            'net_change': float((current_income - current_expense) - (previous_income - previous_expense))
        }
    }


def goal_measurement(user, goal, start, end):
    """Measure income, cash surplus, or savings against a comparable spending baseline."""
    from .currency_exchange import sum_in_currency, user_currency

    currency = goal.currency or user_currency(user)
    income = IncomeEntry.objects.filter(user=user, date__range=(start, end))
    expenses = ExpenseEntry.objects.filter(user=user, date__range=(start, end))
    if goal.category == 'income':
        return sum_in_currency(income.values_list('amount', 'currency', 'date'), currency)
    total_expense = sum_in_currency(expenses.values_list('amount', 'currency', 'date'), currency)
    if goal.category == 'saving':
        return sum_in_currency(income.values_list('amount', 'currency', 'date'), currency) - total_expense

    interval = (end - start).days + 1
    previous_end = start - timedelta(days=1)
    previous = ExpenseEntry.objects.filter(user=user, date__range=(start - timedelta(days=interval), previous_end))
    if not previous.exists():
        return None
    baseline = sum_in_currency(previous.values_list('amount', 'currency', 'date'), currency)
    return baseline - total_expense


def analyze_goal_compliance(user, period_start, period_end):
    from ..utils.dates import user_today

    today = user_today(user)
    compliance = []
    for goal in Goal.objects.filter(user=user, status='active'):
        start = max(period_start, goal.start_date)
        end = min(period_end, goal.end_date, today)
        measured = goal_measurement(user, goal, start, end) if end >= start else None
        target = goal.target_amount
        elapsed = max(0, (end - goal.start_date).days + 1)
        duration = max(1, (goal.end_date - goal.start_date).days + 1)
        expected = Decimal(elapsed) / duration * 100
        actual = measured / target * 100 if measured is not None and target > 0 else None
        compliance.append({
            'goal_id': goal.pk, 'title': goal.title, 'category': goal.category,
            'current_progress': float(actual) if actual is not None else None,
            'expected_progress': float(expected),
            'compliance': actual >= expected if actual is not None else None,
        })
    return compliance


def calculate_net_worth_with_debts(user):
    """
    Calculate net worth including debts
    In Islamic system, net worth = assets - debts (no interest)
    Uses current assets (stock) minus remaining debts (stock) at a point in time,
    NOT (income - expenses) - debts which mixes flow and stock.
    """
    from .asset_service import get_asset_net_worth
    from ..utils.dates import user_today

    result = get_asset_net_worth(user)
    return {
        **result,
        'total_debt': result['total_debts'],
        'period': f'as of {user_today(user)}',
        'method': 'assets_minus_debts',
    }


def calculate_net_income_with_debts(user, period_start, period_end):
    """
    Calculate net income after debt payments
    In Islamic system: net income = (income - expenses) - debt_payments
    """
    # Calculate regular net income
    net_income = calculate_net_income(user, period_start, period_end)
    
    from ..models import DebtPayment
    from .currency_exchange import sum_in_currency, user_currency

    debt_payments = sum_in_currency(
        DebtPayment.objects.filter(
            debt__user=user, payment_date__range=(period_start, period_end),
        ).values_list('amount', 'debt__currency', 'payment_date'),
        user_currency(user),
    )

    # Net income after debt payments
    net_after_debts = Decimal(str(net_income)) - debt_payments
    
    return {
        'net_income': float(net_income),
        'debt_payments': float(debt_payments),
        'net_after_debts': float(net_after_debts),
        'debt_payments_percentage': float((debt_payments / Decimal(str(net_income)) * 100)) if net_income > 0 else 0
    }


def calculate_total_monthly_subscriptions(user):
    """Calculate total monthly subscription cost"""
    from .recurring_invoice_service import monthly_equivalent
    from ..utils.dates import user_today

    today = user_today(user)
    active = RecurringInvoice.objects.filter(user=user, is_active=True, status='active').exclude(end_date__lt=today)
    return float(sum(
        monthly_equivalent(convert_to_base_currency(sub.amount, sub.currency, user, today), sub)
        for sub in active
    ))


def predict_future_expenses_from_subscriptions(user, months_ahead=3):
    """Estimate future recurring payments, grouped by actual calendar month."""
    from .recurring_invoice_service import occurrences_between
    from ..utils.dates import add_months, month_bounds, user_today

    today = user_today(user)
    active = list(RecurringInvoice.objects.filter(user=user, is_active=True, status='active'))
    base_amounts = {}
    predictions = []
    for offset in range(months_ahead):
        start, end = month_bounds(add_months(today.replace(day=1), offset))
        total = Decimal('0')
        for sub in active:
            count = sum(1 for _ in occurrences_between(sub, max(start, today), end))
            if count:
                if sub.pk not in base_amounts:
                    base_amounts[sub.pk] = convert_to_base_currency(sub.amount, sub.currency, user, today)
                total += count * base_amounts[sub.pk]
        predictions.append({'month': start.strftime('%Y-%m'), 'predicted_amount': float(total)})
    return predictions


def calculate_total_assets_value(user):
    """
    Calculate total value of all active assets
    Returns total in base currency
    """
    today = timezone.now().date()
    assets = Asset.objects.filter(user=user, status='active')
    
    total_value = Decimal('0')
    for asset in assets:
        converted = convert_to_base_currency(
            asset.current_value,
            asset.currency,
            user,
            today
        )
        total_value += converted
    
    try:
        base_currency = user.preferences.default_currency
    except:
        base_currency = 'USD'
    
    return {
        'total_value': float(total_value),
        'base_currency': base_currency,
        'asset_count': assets.count()
    }


def calculate_net_worth(user):
    """Calculate current gross assets less outstanding debt."""
    from .asset_service import get_asset_net_worth

    return get_asset_net_worth(user)
