"""Calendar scheduling and generation for subscription invoices."""

from datetime import timedelta
from decimal import Decimal

from django.db import transaction

from ..models import ExpenseCategory, ExpenseEntry, Invoice, RecurringInvoice
from ..utils.dates import advance_occurrence, user_today


def _advance_one_period(day, subscription):
    return advance_occurrence(
        day, subscription.recurrence_type,
        anchor_day=subscription.anchor_day or subscription.next_due_date.day,
        custom_days=subscription.custom_days,
    )


def occurrences_between(subscription, start, end):
    current = subscription.next_due_date
    final = min(end, subscription.end_date) if subscription.end_date else end
    while current and current <= final:
        if current >= start:
            yield current
        current = _advance_one_period(current, subscription)


def calculate_next_due_date(subscription):
    if not subscription.is_active or subscription.status != 'active':
        return None
    today = user_today(subscription.user)
    current = subscription.next_due_date
    while current and current <= today:
        current = _advance_one_period(current, subscription)
    return current


def monthly_equivalent(amount, subscription):
    multipliers = {
        'weekly': Decimal('4.33'), 'biweekly': Decimal('2.17'), 'monthly': Decimal('1'),
        'quarterly': Decimal('1') / 3, 'yearly': Decimal('1') / 12,
    }
    if subscription.recurrence_type == 'custom' and subscription.custom_days:
        return amount * 30 / subscription.custom_days
    return amount * multipliers.get(subscription.recurrence_type, Decimal('1'))


@transaction.atomic
def generate_invoice_for_subscription(subscription):
    subscription = RecurringInvoice.objects.select_for_update().get(pk=subscription.pk)
    if not subscription.is_active or subscription.status != 'active':
        return None

    today = user_today(subscription.user)
    due = subscription.next_due_date
    if subscription.end_date and due > subscription.end_date:
        subscription.is_active = False
        subscription.status = 'completed'
        subscription.save(update_fields=['is_active', 'status'])
        return None
    if due > today:
        return None
    following = _advance_one_period(due, subscription)
    if not following:
        return None

    invoice, created = Invoice.objects.get_or_create(
        subscription=subscription, subscription_due_date=due,
        defaults={
            'user': subscription.user,
            'invoice_number': f'SUB-{subscription.pk}-{due:%Y%m%d}',
            'client_name': subscription.provider_name or subscription.name,
            'client_email': subscription.provider_contact if '@' in subscription.provider_contact else '',
            'amount': subscription.amount,
            'currency': subscription.currency,
            'status': 'sent',
            'issue_date': due,
            'due_date': due,
            'notes': f'Generated from subscription: {subscription.name}',
            'items': [{'description': subscription.description or subscription.name, 'quantity': 1,
                       'price': str(subscription.amount)}],
        },
    )
    subscription.next_due_date = following
    subscription.total_generated += int(created)
    subscription.last_generated_date = today
    if subscription.end_date and following > subscription.end_date:
        subscription.is_active = False
        subscription.status = 'completed'
    subscription.save()
    return invoice if created else None


def create_expense_from_subscription(subscription, invoice):
    if not subscription.auto_create_expense:
        return None
    category = subscription.expense_category or subscription.category
    if category is None:
        category, _ = ExpenseCategory.objects.get_or_create(
            user=subscription.user, name='Subscriptions', defaults={'type': 'fixed'},
        )
    expense, _ = ExpenseEntry.objects.get_or_create(
        subscription_invoice=invoice,
        defaults={
            'user': subscription.user, 'category': category, 'amount': invoice.total_amount,
            'currency': invoice.currency, 'date': invoice.issue_date,
            'notes': f'Auto-generated from subscription: {subscription.name}',
        },
    )
    return expense


@transaction.atomic
def generate_subscription_occurrence(subscription):
    subscription = RecurringInvoice.objects.select_for_update().get(pk=subscription.pk)
    invoice = generate_invoice_for_subscription(subscription)
    expense = create_expense_from_subscription(subscription, invoice) if invoice else None
    return invoice, expense


def generate_due_invoices(user=None):
    subscriptions = RecurringInvoice.objects.filter(is_active=True, status='active').select_related('user')
    if user is not None:
        subscriptions = subscriptions.filter(user=user)
    generated = 0
    expenses = 0
    for subscription in subscriptions:
        if subscription.next_due_date > user_today(subscription.user):
            continue
        # Bound each job run and retain a resumable next due date for long backlogs.
        for _ in range(120):
            invoice, expense = generate_subscription_occurrence(subscription)
            if invoice is None:
                break
            generated += 1
            expenses += int(expense is not None)
    return {'invoices_generated': generated, 'expenses_created': expenses}


def get_upcoming_subscriptions(user, days=7):
    today = user_today(user)
    return RecurringInvoice.objects.filter(
        user=user, is_active=True, status='active',
        next_due_date__range=(today, today + timedelta(days=days)),
    ).order_by('next_due_date')


def get_due_subscriptions(user):
    from django.db.models import F

    return RecurringInvoice.objects.filter(
        user=user, is_active=True, status='active', next_due_date__lte=user_today(user),
    ).exclude(end_date__lt=F('next_due_date')).order_by('next_due_date')
