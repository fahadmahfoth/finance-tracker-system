from decimal import Decimal


def financial_health(income, expenses, *, goal_completion=0, budget_adherence=0):
    """Apply the same documented factors to each financial period."""
    income, expenses = Decimal(str(income)), Decimal(str(expenses))
    if income <= 0:
        return {'score': None, 'risk': None, 'components': None}
    ratio = expenses / income
    saving_rate = (1 - ratio) * 100
    components = {
        'base': 50,
        'expense_ratio': 20 if ratio < Decimal('0.7') else 10 if ratio < Decimal('0.9') else -float(min(Decimal(35), (ratio - 1) * 100)) if ratio > 1 else 0,
        'savings': 15 if saving_rate >= 20 else 10 if saving_rate >= 10 else float(max(Decimal(-25), saving_rate * Decimal('1.5'))) if saving_rate < 0 else 0,
        'goals': float(goal_completion) * 0.20,
        'budget': float(budget_adherence) * 0.10,
    }
    score = int(max(0, min(100, sum(components.values()))))
    return {'score': score, 'risk': 'low' if score >= 75 else 'medium' if score >= 50 else 'high',
            'components': components}
