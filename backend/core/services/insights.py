from django.db.models import Sum
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
from ..utils.dates import month_to_date_periods, user_today
from ..models import IncomeEntry, ExpenseEntry, Goal, ReportSnapshot, Debt, RecurringInvoice, Asset, AssetInsurance
from .debt_analysis import calculate_debt_to_income_ratio
from .currency_exchange import convert_to_base_currency


def _sum_entries_in_base_currency(entries, user):
    """Sum a queryset of money entries, converting each to the user's base
    currency first (raw Sum('amount') would mix currencies)."""
    total = Decimal('0')
    for entry in entries:
        total += convert_to_base_currency(entry.amount, entry.currency, user, entry.date)
    return total


def check_expense_increase(user, threshold=10):
    """Check if expenses increased more than threshold percentage"""
    current_month_start, current_month_end, previous_month_start, previous_month_end = (
        month_to_date_periods(user_today(user))
    )

    # Current month expenses (converted to base currency)
    current_expenses = _sum_entries_in_base_currency(
        ExpenseEntry.objects.filter(
            user=user,
            date__gte=current_month_start,
            date__lte=current_month_end
        ),
        user,
    )

    # Previous month expenses (converted to base currency)
    previous_expenses = _sum_entries_in_base_currency(
        ExpenseEntry.objects.filter(
            user=user,
            date__gte=previous_month_start,
            date__lte=previous_month_end
        ),
        user,
    )
    
    if previous_expenses == 0:
        return None
    
    increase_percentage = ((current_expenses - previous_expenses) / previous_expenses) * 100
    
    if increase_percentage > threshold:
        return {
            'type': 'expense_increase',
            'message': f'مصاريفك زادت بنسبة {increase_percentage:.1f}% عن الشهر السابق',
            'severity': 'warning',
            'current': float(current_expenses),
            'previous': float(previous_expenses),
            'increase': float(increase_percentage)
        }
    
    return None


def check_goal_proximity(user, threshold=90):
    """Check if any goal is close to achievement"""
    goals = Goal.objects.filter(user=user, status='active')
    insights = []
    
    for goal in goals:
        # Convert progress_percentage to float safely
        progress_pct = goal.progress_percentage
        if progress_pct is None:
            progress_pct = 0.0
        else:
            progress_pct = float(progress_pct)
        
        if progress_pct >= threshold:
            insights.append({
                'type': 'goal_proximity',
                'message': f'أنت قريب من تحقيق هدف "{goal.title}" بنسبة {progress_pct:.1f}%',
                'severity': 'success',
                'goal_id': goal.id,
                'goal_title': goal.title,
                'progress': progress_pct
            })
    
    return insights if insights else None


def check_negative_net_income(user):
    """Check if net income is negative for consecutive periods"""
    today = user_today(user)
    
    # Current month
    current_month_start = today.replace(day=1)
    current_month_end = current_month_start.replace(month=current_month_start.month + 1) - timedelta(days=1) if current_month_start.month < 12 else current_month_start.replace(year=current_month_start.year + 1, month=1, day=1) - timedelta(days=1)
    
    # Previous month
    if current_month_start.month == 1:
        previous_month_start = current_month_start.replace(year=current_month_start.year - 1, month=12)
    else:
        previous_month_start = current_month_start.replace(month=current_month_start.month - 1)
    
    if previous_month_start.month == 12:
        previous_month_end = previous_month_start.replace(year=previous_month_start.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        next_month = previous_month_start.replace(month=previous_month_start.month + 1)
        previous_month_end = next_month - timedelta(days=1)
    
    # Calculate net income for both periods (converted to base currency)
    current_income = _sum_entries_in_base_currency(
        IncomeEntry.objects.filter(
            user=user, date__gte=current_month_start, date__lte=current_month_end
        ),
        user,
    )
    current_expense = _sum_entries_in_base_currency(
        ExpenseEntry.objects.filter(
            user=user, date__gte=current_month_start, date__lte=current_month_end
        ),
        user,
    )
    previous_income = _sum_entries_in_base_currency(
        IncomeEntry.objects.filter(
            user=user, date__gte=previous_month_start, date__lte=previous_month_end
        ),
        user,
    )
    previous_expense = _sum_entries_in_base_currency(
        ExpenseEntry.objects.filter(
            user=user, date__gte=previous_month_start, date__lte=previous_month_end
        ),
        user,
    )
    
    current_net = current_income - current_expense
    previous_net = previous_income - previous_expense
    
    if current_net < 0 and previous_net < 0:
        return {
            'type': 'negative_net_income',
            'message': 'تنبيه: صافي دخلك سلبي لفترتين متتاليتين. قد تواجه مشاكل في السيولة',
            'severity': 'danger',
            'current_net': float(current_net),
            'previous_net': float(previous_net)
        }
    
    return None


def generate_insights(user):
    """Generate all insights for a user"""
    insights = []
    
    # Check expense increase
    expense_insight = check_expense_increase(user)
    if expense_insight:
        insights.append(expense_insight)
    
    # Check goal proximity
    goal_insights = check_goal_proximity(user)
    if goal_insights:
        insights.extend(goal_insights)
    
    # Check negative net income
    net_income_insight = check_negative_net_income(user)
    if net_income_insight:
        insights.append(net_income_insight)
    
    # Check high debt-to-income ratio
    debt_ratio_insight = check_high_debt_to_income_ratio(user)
    if debt_ratio_insight:
        insights.append(debt_ratio_insight)
    
    # Check upcoming debt payments
    upcoming_payments_insight = check_upcoming_debt_payments(user)
    if upcoming_payments_insight:
        insights.append(upcoming_payments_insight)
    
    # Check overdue debts
    overdue_insight = check_overdue_debts(user)
    if overdue_insight:
        insights.append(overdue_insight)
    
    # Check upcoming subscriptions
    upcoming_subscriptions_insight = check_upcoming_subscriptions(user)
    if upcoming_subscriptions_insight:
        insights.append(upcoming_subscriptions_insight)
    
    # Check high subscription spending
    high_subscription_insight = check_high_subscription_spending(user)
    if high_subscription_insight:
        insights.append(high_subscription_insight)
    
    # Check insurance expiring soon
    insurance_insight = check_insurance_expiring_soon(user)
    if insurance_insight:
        insights.append(insurance_insight)
    
    # Check high asset maintenance cost
    maintenance_insight = check_high_asset_maintenance_cost(user)
    if maintenance_insight:
        insights.append(maintenance_insight)
    
    # Check asset depreciation
    depreciation_insight = check_asset_depreciation(user)
    if depreciation_insight:
        insights.append(depreciation_insight)
    
    return insights


def check_high_debt_to_income_ratio(user, warning_threshold=36, critical_threshold=43):
    """Check if debt-to-income ratio is high"""
    ratio_data = calculate_debt_to_income_ratio(user)
    
    if ratio_data['status'] == 'no_income':
        return None
    
    ratio = ratio_data['ratio']
    
    if ratio >= critical_threshold:
        return {
            'type': 'high_debt_ratio',
            'message': f'نسبة الدين إلى الدخل عالية جداً ({ratio:.1f}%). يُنصح بتقليل الديون أو زيادة الدخل',
            'severity': 'danger',
            'ratio': ratio,
            'status': 'critical',
            'monthly_debt_payments': ratio_data['total_monthly_debt_payments'],
            'monthly_income': ratio_data['monthly_income']
        }
    elif ratio >= warning_threshold:
        return {
            'type': 'high_debt_ratio',
            'message': f'نسبة الدين إلى الدخل مرتفعة ({ratio:.1f}%). يُنصح بعدم أخذ ديون جديدة',
            'severity': 'warning',
            'ratio': ratio,
            'status': 'warning',
            'monthly_debt_payments': ratio_data['total_monthly_debt_payments'],
            'monthly_income': ratio_data['monthly_income']
        }
    
    return None


def check_upcoming_debt_payments(user, days_ahead=7):
    """Check for upcoming debt payments in the next few days"""
    from datetime import timedelta
    today = user_today(user)
    future_date = today + timedelta(days=days_ahead)
    
    upcoming_debts = Debt.objects.filter(
        user=user,
        is_active=True,
        due_date__gte=today,
        due_date__lte=future_date
    ).order_by('due_date')
    
    if upcoming_debts.exists():
        debts_list = []
        total_amount = Decimal('0')
        
        for debt in upcoming_debts:
            if debt.monthly_payment:
                debts_list.append({
                    'id': debt.id,
                    'name': debt.name,
                    'due_date': debt.due_date.isoformat(),
                    'amount': float(debt.monthly_payment),
                    'currency': debt.currency,
                })
                total_amount += convert_to_base_currency(
                    debt.monthly_payment, debt.currency, user, today
                )
        
        if debts_list:
            return {
                'type': 'upcoming_debt_payments',
                'message': f'لديك {len(debts_list)} دفعة دين قادمة خلال {days_ahead} أيام',
                'severity': 'info',
                'debts': debts_list,
                'total_amount': float(total_amount),
                'days_ahead': days_ahead
            }
    
    return None


def check_overdue_debts(user):
    """Check for overdue debts"""
    today = user_today(user)
    overdue_debts = Debt.objects.filter(user=user, is_active=True)
    overdue_list = [debt for debt in overdue_debts if debt.is_overdue]

    if overdue_list:
        debts_info = []
        total_overdue = Decimal('0')

        for debt in overdue_list:
            debts_info.append({
                'id': debt.id, 'name': debt.name,
                'due_date': debt.due_date.isoformat() if debt.due_date else None,
                'remaining': float(debt.remaining_amount), 'currency': debt.currency,
            })
            amount = min(debt.monthly_payment or debt.remaining_amount, debt.remaining_amount)
            total_overdue += convert_to_base_currency(amount, debt.currency, user, today)

        if debts_info:
            return {
                'type': 'overdue_debts',
                'message': f'لديك {len(debts_info)} دين متأخر. يُنصح بالسداد فوراً',
                'severity': 'danger',
                'debts': debts_info,
                'total_overdue': float(total_overdue),
                'count': len(debts_info)
            }
    
    return None


def check_upcoming_subscriptions(user, days_ahead=7):
    """Check for upcoming subscriptions in the next few days"""
    from .recurring_invoice_service import get_upcoming_subscriptions
    from .currency_exchange import convert_to_base_currency
    
    today = user_today(user)
    upcoming = get_upcoming_subscriptions(user, days=days_ahead)
    
    if upcoming.exists():
        subscriptions_info = []
        total_amount = Decimal('0')
        
        for sub in upcoming:
            converted = convert_to_base_currency(
                sub.amount,
                sub.currency,
                user,
                today
            )
            total_amount += converted
            
            days_until = (sub.next_due_date - today).days if sub.next_due_date else 0
            subscriptions_info.append({
                'id': sub.id,
                'name': sub.name,
                'amount': float(sub.amount),
                'currency': sub.currency,
                'due_date': sub.next_due_date.isoformat() if sub.next_due_date else None,
                'days_until': days_until
            })
        
        if len(subscriptions_info) > 0:
            return {
                'type': 'upcoming_subscriptions',
                'message': f'لديك {len(subscriptions_info)} اشتراك مستحق خلال {days_ahead} أيام القادمة',
                'severity': 'warning',
                'subscriptions': subscriptions_info,
                'total_amount': float(total_amount),
                'count': len(subscriptions_info)
            }
    
    return None


def check_high_subscription_spending(user, threshold_percentage=30):
    """Check if subscription spending is high relative to income"""
    from .analytics import calculate_total_monthly_subscriptions
    from datetime import date
    
    today = user_today(user)
    current_month_start = today.replace(day=1)
    
    # Calculate current month end
    if current_month_start.month == 12:
        current_month_end = current_month_start.replace(year=current_month_start.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        current_month_end = current_month_start.replace(month=current_month_start.month + 1) - timedelta(days=1)
    
    monthly_subscriptions = calculate_total_monthly_subscriptions(user)
    monthly_income = _sum_entries_in_base_currency(
        IncomeEntry.objects.filter(user=user, date__range=(current_month_start, today)), user,
    )
    
    if monthly_income <= 0:
        return None
    
    subscription_percentage = (Decimal(str(monthly_subscriptions)) / monthly_income) * 100
    
    if subscription_percentage >= threshold_percentage:
        return {
            'type': 'high_subscription_spending',
            'message': f'إنفاقك على الاشتراكات يمثل {subscription_percentage:.1f}% من دخلك الشهري. يُنصح بمراجعة الاشتراكات غير الضرورية',
            'severity': 'warning',
            'percentage': float(subscription_percentage),
            'monthly_subscriptions': monthly_subscriptions,
            'monthly_income': float(monthly_income)
        }
    
    return None


def check_insurance_expiring_soon(user, days_ahead=30):
    """Check for insurance policies expiring soon"""
    today = user_today(user)
    expiry_date = today + timedelta(days=days_ahead)
    
    expiring_insurances = AssetInsurance.objects.filter(
        asset__user=user,
        is_active=True,
        expiry_date__gte=today,
        expiry_date__lte=expiry_date
    ).select_related('asset')
    
    if expiring_insurances.exists():
        insurance_details = []
        for ins in expiring_insurances:
            days_until_expiry = (ins.expiry_date - today).days
            insurance_details.append({
                'asset_name': ins.asset.name,
                'insurance_provider': ins.insurance_provider,
                'expiry_date': ins.expiry_date.isoformat(),
                'days_until_expiry': days_until_expiry
            })
        
        return {
            'type': 'insurance_expiring_soon',
            'message': f'لديك {expiring_insurances.count()} بوليصة تأمين ستنتهي خلال {days_ahead} أيام. يُنصح بتجديدها.',
            'severity': 'warning',
            'count': expiring_insurances.count(),
            'insurances': insurance_details
        }
    
    return None


def check_high_asset_maintenance_cost(user, threshold_percentage=20):
    """
    Check if total asset maintenance cost is high compared to asset values
    """
    from .currency_exchange import convert_to_base_currency
    
    today = user_today(user)
    assets = Asset.objects.filter(user=user, status='active')
    
    total_value = Decimal('0')
    total_maintenance = Decimal('0')
    
    for asset in assets:
        converted_value = convert_to_base_currency(
            asset.current_value,
            asset.currency,
            user,
            today
        )
        converted_maintenance = convert_to_base_currency(
            asset.total_maintenance_cost,
            asset.currency,
            user,
            today
        )
        total_value += converted_value
        total_maintenance += converted_maintenance
    
    if total_value == 0:
        return None
    
    maintenance_percentage = (total_maintenance / total_value) * 100
    
    if maintenance_percentage >= threshold_percentage:
        return {
            'type': 'high_asset_maintenance_cost',
            'message': f'تكاليف صيانة أصولك تمثل {maintenance_percentage:.1f}% من قيمة الأصول. قد ترغب في مراجعة تكاليف الصيانة.',
            'severity': 'info',
            'maintenance_percentage': float(maintenance_percentage),
            'total_value': float(total_value),
            'total_maintenance': float(total_maintenance)
        }
    
    return None


def check_asset_depreciation(user):
    """
    Check for assets with significant depreciation
    """
    from .currency_exchange import convert_to_base_currency
    
    today = user_today(user)
    assets = Asset.objects.filter(user=user, status='active')
    
    depreciated_assets = []
    
    for asset in assets:
        if asset.current_value < asset.purchase_price:
            depreciation_amount = asset.purchase_price - asset.current_value
            depreciation_percentage = (depreciation_amount / asset.purchase_price) * 100
            
            if depreciation_percentage >= 20:  # 20% or more depreciation
                converted_depreciation = convert_to_base_currency(
                    depreciation_amount,
                    asset.currency,
                    user,
                    today
                )
                depreciated_assets.append({
                    'asset_name': asset.name,
                    'purchase_price': float(convert_to_base_currency(asset.purchase_price, asset.currency, user, today)),
                    'current_value': float(convert_to_base_currency(asset.current_value, asset.currency, user, today)),
                    'depreciation_amount': float(converted_depreciation),
                    'depreciation_percentage': float(depreciation_percentage)
                })
    
    if depreciated_assets:
        return {
            'type': 'asset_depreciation',
            'message': f'لديك {len(depreciated_assets)} أصل/أصول تعرضت لإهلاك كبير (أكثر من 20%).',
            'severity': 'info',
            'count': len(depreciated_assets),
            'assets': depreciated_assets
        }
    
    return None

