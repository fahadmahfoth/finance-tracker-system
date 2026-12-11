"""Investment metrics derived from one dated project cash-flow series."""

from collections import defaultdict
from decimal import Decimal

from django.core.exceptions import ValidationError

from ..utils.dates import add_months, user_today
from .currency_exchange import convert_amount


ZERO = Decimal('0')
ONE = Decimal('1')


def _cash_flow_rows(project):
    if not project.start_date or not project.end_date:
        raise ValidationError('Project start and end dates are required.')
    start, end = project.start_date, project.end_date
    months = (end.year - start.year) * 12 + end.month - start.month + 1
    if not 1 <= months <= 600 or start > end:
        raise ValidationError('Project dates must span at most 600 months.')
    today = user_today(project.user)
    buckets = [defaultdict(Decimal) for _ in range(months)]
    initial_cost = ZERO
    for related_name in ('revenues', 'expenses'):
        for entry in getattr(project, related_name).all():
            if not start <= entry.date <= end:
                continue
            amount = convert_amount(entry.amount, entry.currency, project.currency, min(entry.date, today))
            if related_name == 'expenses' and entry.category == 'capital' and entry.date == start and not entry.is_recurring:
                initial_cost += amount
                continue
            interval = {'monthly': 1, 'quarterly': 3, 'yearly': 12}.get(entry.frequency) if entry.is_recurring else None
            period = 0
            while True:
                on = add_months(entry.date, period * interval) if interval else entry.date
                if on > end:
                    break
                if period:
                    amount = convert_amount(entry.amount, entry.currency, project.currency, min(on, today))
                index = (on.year - start.year) * 12 + on.month - start.month
                bucket = buckets[index]
                key = 'revenue' if related_name == 'revenues' else 'expense'
                bucket[key] += amount
                if key == 'expense' and amount:
                    bucket[entry.cost_behavior or 'unclassified'] += amount
                if not interval:
                    break
                period += 1

    explicit = project.initial_investment
    if initial_cost and explicit is not None and explicit != initial_cost:
        raise ValidationError('Opening capital entries must match the explicit initial investment.')
    return explicit if explicit is not None else initial_cost, buckets


def project_cash_flow(project):
    investment, buckets = _cash_flow_rows(project)
    return [-investment, *(bucket['revenue'] - bucket['expense'] for bucket in buckets)]


def _npv(flows, period_rate):
    return sum((flow / (ONE + period_rate) ** index for index, flow in enumerate(flows)), ZERO)


def _period_irr(flows):
    signs = [flow > 0 for flow in flows if flow]
    if sum(left != right for left, right in zip(signs, signs[1:])) != 1 or flows[0] >= ZERO:
        return None
    low, high = Decimal('-0.9999'), ONE
    if _npv(flows, low) < ZERO:
        return None
    while _npv(flows, high) > ZERO and high < 1000000:
        high *= 2
    if _npv(flows, high) > ZERO:
        return None
    for _ in range(96):
        mid = (low + high) / 2
        if _npv(flows, mid) > ZERO:
            low = mid
        else:
            high = mid
        if high - low < Decimal('0.000000000001'):
            break
    return (low + high) / 2


def _payback(investment, flows):
    if investment <= 0:
        return None
    remaining = investment
    for month, flow in enumerate(flows, start=1):
        if flow >= remaining:
            return (Decimal(month - 1) + remaining / flow).quantize(Decimal('0.01'))
        remaining -= flow
    return None


def analyze_project_feasibility(project, discount_rate=None):
    initial, rows = _cash_flow_rows(project)
    flows = [-initial, *(row['revenue'] - row['expense'] for row in rows)]
    annual_rate = (project.discount_rate if discount_rate is None else Decimal(str(discount_rate))) / 100
    if annual_rate <= -1:
        raise ValidationError('Annual discount rate must be greater than -100%.')
    period_rate = (ONE + annual_rate) ** (ONE / 12) - ONE
    net_present_value = _npv(flows, period_rate)
    period_irr = _period_irr(flows)
    total_revenue = sum((row['revenue'] for row in rows), ZERO)
    operating_cost = sum((row['expense'] for row in rows), ZERO)
    profit = total_revenue - operating_cost - initial
    fixed = sum((row['fixed'] for row in rows), ZERO)
    variable = sum((row['variable'] for row in rows), ZERO)
    unclassified = sum((row['unclassified'] for row in rows), ZERO)
    margin = ONE - variable / total_revenue if total_revenue > 0 else None
    break_even = fixed / margin if margin is not None and margin > 0 and not unclassified else None
    return {
        'npv': net_present_value,
        'irr': period_irr * 100 if period_irr is not None else None,
        'annual_irr': ((ONE + period_irr) ** 12 - ONE) * 100 if period_irr is not None else None,
        'payback_period': _payback(initial, flows[1:]),
        'roi': profit / initial * 100 if initial > 0 else None,
        'profitability_index': (net_present_value + initial) / initial if initial > 0 else None,
        'break_even_point': break_even,
        'total_revenue': total_revenue,
        'total_expense': operating_cost + initial,
        'net_profit': profit,
        'initial_investment': initial,
        'cash_flows': flows,
        'currency': project.currency,
        'discount_rate_annual': annual_rate * 100,
        'period': 'monthly',
    }


def calculate_npv(project, discount_rate=None):
    return analyze_project_feasibility(project, discount_rate)['npv']


def calculate_irr(project):
    return analyze_project_feasibility(project)['irr']


def calculate_payback_period(project):
    return analyze_project_feasibility(project)['payback_period']


def calculate_roi(project):
    return analyze_project_feasibility(project)['roi']


def calculate_profitability_index(project, discount_rate=None):
    return analyze_project_feasibility(project, discount_rate)['profitability_index']


def calculate_break_even(project):
    return analyze_project_feasibility(project)['break_even_point']


def generate_financial_metrics(project):
    return analyze_project_feasibility(project)
