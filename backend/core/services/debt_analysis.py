"""
Debt analysis service - Islamic system (no interest)
"""
from django.db.models import Sum, Q
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from ..models import Debt, DebtPayment, IncomeEntry
from .currency_exchange import convert_to_base_currency, sum_in_currency, user_currency
from ..utils.dates import advance_occurrence, user_today


def _monthly_installment(debt):
    multipliers = {
        'weekly': Decimal(52) / 12, 'biweekly': Decimal(26) / 12,
        'quarterly': Decimal(1) / 3, 'yearly': Decimal(1) / 12,
    }
    installment = min(debt.monthly_payment or Decimal(0), debt.remaining_amount)
    return installment * multipliers.get(debt.payment_schedule, Decimal(1))


def calculate_debt_to_income_ratio(user):
    """
    Calculate debt-to-income ratio (Islamic system - no interest)
    Returns monthly debt payments / monthly income
    """
    # Get all active debts
    active_debts = Debt.objects.filter(user=user, is_active=True)
    
    # Calculate total monthly debt payments
    total_monthly_payments = Decimal('0')
    for debt in active_debts:
        if debt.monthly_payment:
            converted = convert_to_base_currency(
                _monthly_installment(debt),
                debt.currency,
                user,
                user_today(user)
            )
            total_monthly_payments += converted
    
    # Calculate monthly income (last 3 months average)
    today = user_today(user)
    three_months_ago = today - timedelta(days=90)
    
    income_entries = IncomeEntry.objects.filter(
        user=user,
        date__gte=three_months_ago,
        date__lte=today
    )
    
    total_income = Decimal('0')
    for entry in income_entries:
        converted = convert_to_base_currency(
            entry.amount,
            entry.currency,
            user,
            entry.date
        )
        total_income += converted
    
    # Calculate average monthly income
    monthly_income = total_income / Decimal('3') if total_income > 0 else Decimal('0')
    
    # Calculate ratio
    if monthly_income > 0:
        ratio = (total_monthly_payments / monthly_income) * 100
        return {
            'ratio': float(ratio),
            'status': 'healthy' if ratio < 36 else 'warning' if ratio < 43 else 'critical',
            'total_monthly_debt_payments': float(total_monthly_payments),
            'monthly_income': float(monthly_income),
            'recommendation': _get_debt_ratio_recommendation(ratio)
        }
    
    return {
        'ratio': 0,
        'status': 'no_income',
        'total_monthly_debt_payments': float(total_monthly_payments),
        'monthly_income': 0,
        'recommendation': 'لا يوجد دخل مسجل'
    }


def _get_debt_ratio_recommendation(ratio):
    """Get recommendation based on debt-to-income ratio"""
    if ratio < 36:
        return 'نسبة الدين إلى الدخل جيدة. يمكنك التفكير في سداد ديون إضافية.'
    elif ratio < 43:
        return 'نسبة الدين إلى الدخل مقبولة، لكن يُنصح بعدم أخذ ديون جديدة.'
    else:
        return 'نسبة الدين إلى الدخل عالية. يُنصح بتقليل الديون أو زيادة الدخل.'


def calculate_total_monthly_debt_payments(user):
    """Calculate total monthly debt payments for user"""
    active_debts = Debt.objects.filter(user=user, is_active=True)
    
    total = Decimal('0')
    for debt in active_debts:
        if debt.monthly_payment:
            converted = convert_to_base_currency(
                _monthly_installment(debt),
                debt.currency,
                user,
                user_today(user)
            )
            total += converted
    
    return float(total)


def calculate_debt_payoff_timeline(user, debt):
    """
    Calculate timeline for paying off a debt
    Returns schedule of payments until debt is fully paid
    """
    if not debt.monthly_payment or debt.monthly_payment == 0:
        return None
    
    remaining = debt.remaining_amount
    today = user_today(user)
    payment_date = debt.next_payment_date
    if payment_date is None and debt.payment_schedule != 'custom':
        payment_date = today
    anchor_day = (debt.due_date or today).day
    timeline = []
    while remaining > 0 and len(timeline) < 1200:
        amount = min(debt.monthly_payment, remaining)
        remaining -= amount
        timeline.append({
            'month': len(timeline) + 1,
            'payment_date': payment_date.isoformat() if payment_date else None,
            'payment_amount': float(amount),
            'remaining_after': float(remaining),
        })
        if payment_date and remaining > 0:
            payment_date = advance_occurrence(payment_date, debt.payment_schedule, anchor_day=anchor_day)

    return {
        'debt_id': debt.id,
        'debt_name': debt.name,
        'payment_schedule': debt.payment_schedule,
        'total_months': len(timeline),
        'installments_shown': len(timeline),
        'remaining_after_schedule': str(remaining),
        'is_truncated': remaining > 0,
        'total_payments': float(debt.remaining_amount - remaining),
        'timeline': timeline,
    }


def identify_high_priority_debts(user):
    """
    Identify debts that should be paid off first
    In Islamic system, prioritize by:
    1. Overdue debts
    2. Debts with highest monthly payment
    3. Debts closest to completion
    """
    debts = Debt.objects.filter(user=user, is_active=True)
    
    today = user_today(user)
    prioritized = []
    for debt in debts:
        priority_score = 0

        # Overdue debts get highest priority
        if debt.is_overdue:
            priority_score += 1000

        # Higher monthly payment = higher priority (compare in base currency so
        # debts in different currencies are ranked on the same scale)
        if debt.monthly_payment:
            monthly_in_base = convert_to_base_currency(
                debt.monthly_payment, debt.currency, user, today
            )
            priority_score += float(monthly_in_base) * 10
        
        # Closer to completion = higher priority (to finish them off)
        completion = debt.completion_percentage
        priority_score += float(completion) * 5
        
        prioritized.append({
            'debt': debt,
            'priority_score': priority_score
        })
    
    # Sort by priority score (descending)
    prioritized.sort(key=lambda x: (x['debt'].is_overdue, x['priority_score']), reverse=True)
    
    return [item['debt'] for item in prioritized]


def suggest_debt_payoff_strategy(user):
    """
    Suggest debt payoff strategy
    In Islamic system, suggest:
    1. Pay off overdue debts first
    2. Pay minimum on all debts
    3. Use extra money to pay off smallest debts first (snowball method)
    """
    debts = Debt.objects.filter(user=user, is_active=True)
    
    if not debts.exists():
        return {
            'strategy': 'no_debts',
            'message': 'لا توجد ديون نشطة',
            'steps': []
        }
    
    today = user_today(user)
    overdue_debts = [debt for debt in debts if debt.is_overdue]
    active_debts = [debt for debt in debts if not debt.is_overdue]

    def _remaining_in_base(debt):
        return convert_to_base_currency(
            debt.remaining_amount, debt.currency, user, today
        )

    steps = []

    # Step 1: Pay overdue debts
    if overdue_debts:
        steps.append({
            'step': 1,
            'priority': 'high',
            'action': 'سداد الديون المتأخرة أولاً',
            'debts': [{'id': d.id, 'name': d.name, 'remaining': float(d.remaining_amount), 'currency': d.currency} for d in overdue_debts]
        })

    # Step 2: Pay minimum on all debts (summed in base currency)
    total_minimum = float(sum(
        convert_to_base_currency(d.monthly_payment or Decimal('0'), d.currency, user, today)
        for d in debts
    ))
    if total_minimum > 0:
        steps.append({
            'step': 2,
            'priority': 'medium',
            'action': f'دفع الحد الأدنى على جميع الديون ({total_minimum:.2f})',
            'total_minimum': total_minimum
        })

    # Step 3: Snowball method - pay off smallest debts first (ranked in base currency)
    sorted_by_remaining = sorted(active_debts, key=_remaining_in_base)
    if sorted_by_remaining:
        steps.append({
            'step': 3,
            'priority': 'low',
            'action': 'استخدام أي أموال إضافية لسداد أصغر دين أولاً (طريقة كرة الثلج)',
            'recommended_order': [
                {'id': d.id, 'name': d.name, 'remaining': float(d.remaining_amount)}
                for d in sorted_by_remaining[:3]  # Top 3 smallest
            ]
        })
    
    return {
        'strategy': 'snowball',
        'message': 'استراتيجية سداد الديون المقترحة',
        'steps': steps,
        'total_active_debts': debts.count(),
        'total_remaining': float(sum(
            convert_to_base_currency(d.remaining_amount, d.currency, user, today)
            for d in debts
        ))
    }


def calculate_savings_from_early_payoff(debt, extra_payment):
    """
    Calculate savings from making extra payments
    In Islamic system (no interest), early repayment saves TIME only, not money.
    The total amount paid equals the remaining balance regardless of speed.
    """
    if extra_payment < 0:
        raise ValueError('Extra payment cannot be negative.')
    if not debt.monthly_payment:
        return None

    # Calculate normal payoff timeline
    normal_months = int((debt.remaining_amount / debt.monthly_payment))
    if debt.remaining_amount % debt.monthly_payment > 0:
        normal_months += 1
    
    # Calculate accelerated payoff timeline
    accelerated_payment = debt.monthly_payment + extra_payment
    accelerated_months = int((debt.remaining_amount / accelerated_payment))
    if debt.remaining_amount % accelerated_payment > 0:
        accelerated_months += 1
    
    months_saved = normal_months - accelerated_months
    
    last_payment = debt.remaining_amount - max(0, (accelerated_months - 1)) * accelerated_payment
    total_extra = max(0, accelerated_months - 1) * extra_payment + max(Decimal(0), last_payment - debt.monthly_payment)

    return {
        'normal_months': normal_months,
        'accelerated_months': accelerated_months,
        'months_saved': max(0, months_saved),
        'extra_payment_per_month': float(extra_payment),
        'total_extra_paid': float(total_extra),
        'money_saved': Decimal('0'),
        'message': f'سوف توفر {max(0, months_saved)} شهراً من السداد (المبلغ الإجمالي لا يتغير في النظام بدون فائدة)'
    }


def get_debt_summary(user):
    """Get comprehensive debt summary"""
    debts = Debt.objects.filter(user=user)
    active_debts = debts.filter(is_active=True)
    
    # Calculate totals
    total_debt = Decimal('0')
    total_remaining = Decimal('0')
    total_paid = Decimal('0')
    total_monthly_payments = Decimal('0')
    
    today = user_today(user)
    for debt in active_debts:
        # Value total and remaining at the SAME exchange date so that
        # total_paid = total - remaining isn't distorted by rate movement.
        converted_total = convert_to_base_currency(
            debt.total_amount,
            debt.currency,
            user,
            today
        )
        converted_remaining = convert_to_base_currency(
            debt.remaining_amount,
            debt.currency,
            user,
            today
        )
        total_debt += converted_total
        total_remaining += converted_remaining
        total_paid += (converted_total - converted_remaining)
        
        if debt.monthly_payment:
            converted_payment = convert_to_base_currency(
                _monthly_installment(debt),
                debt.currency,
                user,
                user_today(user)
            )
            total_monthly_payments += converted_payment
    
    # Get base currency
    try:
        base_currency = user.preferences.default_currency
    except:
        base_currency = 'USD'
    
    # Calculate debt-to-income ratio
    debt_ratio = calculate_debt_to_income_ratio(user)
    
    return {
        'total_debt': float(total_debt),
        'total_remaining': float(total_remaining),
        'total_paid': float(total_paid),
        'total_monthly_payments': float(total_monthly_payments),
        'active_debts_count': active_debts.count(),
        'completed_debts_count': debts.filter(is_active=False).count(),
        'overdue_count': len([d for d in active_debts if d.is_overdue]),
        'base_currency': base_currency,
        'debt_to_income_ratio': debt_ratio,
        'completion_percentage': float((total_paid / total_debt * 100)) if total_debt > 0 else 0
    }

