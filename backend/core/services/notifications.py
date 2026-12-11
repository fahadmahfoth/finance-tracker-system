from ..models import Notification, Debt, RecurringInvoice, AssetInsurance, AssetMaintenance
from django.utils import timezone
from datetime import timedelta


def create_notification(user, type, title, message, related_model='', related_id=None):
    """Create a notification for a user"""
    notification = Notification.objects.create(
        user=user,
        type=type,
        title=title,
        message=message,
        related_model=related_model,
        related_id=related_id
    )
    return notification


def notify_goal_proximity(user, goal):
    """Notify when goal is close to achievement"""
    if goal.progress_percentage >= 90:
        create_notification(
            user=user,
            type='success',
            title='Goal Almost Achieved!',
            message=f'You are {goal.progress_percentage:.1f}% complete with "{goal.title}". Keep going!',
            related_model='Goal',
            related_id=goal.id
        )


def notify_budget_exceeded(user, budget):
    """Notify when budget is exceeded"""
    if budget.remaining_amount < 0:
        create_notification(
            user=user,
            type='danger',
            title='Budget Exceeded!',
            message=f'Your budget "{budget.name}" has been exceeded by {-budget.remaining_amount:.2f} {budget.currency}',
            related_model='Budget',
            related_id=budget.id
        )
    elif budget.progress_percentage > 80:
        create_notification(
            user=user,
            type='warning',
            title='Budget Warning',
            message=f'Your budget "{budget.name}" is {budget.progress_percentage:.1f}% utilized',
            related_model='Budget',
            related_id=budget.id
        )


def notify_budgets_for_entry(entry):
    from django.db.models import Q
    from ..models import Budget
    from .currency_exchange import ExchangeRateUnavailable

    budgets = Budget.objects.filter(
        Q(category_id=entry.category_id) | Q(category__isnull=True),
        user=entry.user, is_active=True, start_date__lte=entry.date, end_date__gte=entry.date,
    )
    for budget in budgets:
        try:
            progress = budget.progress_percentage
            kind = 'danger' if budget.remaining_amount < 0 else 'warning'
            if (kind == 'danger' or progress > 80) and not Notification.objects.filter(
                user=entry.user, related_model='Budget', related_id=budget.pk, type=kind, is_read=False,
            ).exists():
                notify_budget_exceeded(entry.user, budget)
        except ExchangeRateUnavailable:
            continue


def notify_report_generated(user, report):
    """Notify when report is generated"""
    create_notification(
        user=user,
        type='info',
        title='Report Generated',
        message=f'Your report "{report.title}" has been generated successfully',
        related_model='ReportSnapshot',
        related_id=report.id
    )


def get_unread_notifications(user):
    """Get unread notifications for a user"""
    return Notification.objects.filter(user=user, is_read=False)


def mark_notification_read(notification_id, user):
    """Mark notification as read"""
    try:
        notification = Notification.objects.get(id=notification_id, user=user)
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save()
        return True
    except Notification.DoesNotExist:
        return False


def notify_upcoming_debt_payment(user, debt):
    """Notify about upcoming debt payment"""
    if not debt.due_date or not debt.is_active:
        return
    
    today = timezone.now().date()
    days_until_due = (debt.due_date - today).days
    
    if 0 <= days_until_due <= 3:
        severity = 'danger' if days_until_due == 0 else 'warning'
        message = f'دفعة الدين "{debt.name}" مستحقة '
        if days_until_due == 0:
            message += 'اليوم'
        elif days_until_due == 1:
            message += 'غداً'
        else:
            message += f'خلال {days_until_due} أيام'
        
        if debt.monthly_payment:
            message += f' - المبلغ: {debt.monthly_payment} {debt.currency}'
        
        create_notification(
            user=user,
            type=severity,
            title='دفعة دين قادمة',
            message=message,
            related_model='Debt',
            related_id=debt.id
        )


def notify_overdue_debt(user, debt):
    """Notify about overdue debt"""
    if debt.is_overdue:
        message = f'الدين "{debt.name}" متأخر'
        if debt.due_date:
            days_overdue = (timezone.now().date() - debt.due_date).days
            message += f' ({days_overdue} يوم)'
        
        if debt.monthly_payment:
            message += f' - المبلغ المستحق: {debt.monthly_payment} {debt.currency}'
        
        create_notification(
            user=user,
            type='danger',
            title='دين متأخر',
            message=message,
            related_model='Debt',
            related_id=debt.id
        )


def notify_debt_payoff_milestone(user, debt):
    """Notify when debt reaches payoff milestones"""
    completion = debt.completion_percentage
    
    if completion >= 100:
        create_notification(
            user=user,
            type='success',
            title='تم سداد الدين!',
            message=f'تهانينا! تم سداد الدين "{debt.name}" بالكامل',
            related_model='Debt',
            related_id=debt.id
        )
    elif completion >= 75 and completion < 100:
        create_notification(
            user=user,
            type='success',
            title='قريب من السداد',
            message=f'أنت على بعد {100 - completion:.1f}% من سداد الدين "{debt.name}"',
            related_model='Debt',
            related_id=debt.id
        )
    elif completion >= 50 and completion < 75:
        create_notification(
            user=user,
            type='info',
            title='معلم مهم',
            message=f'لقد سددت {completion:.1f}% من الدين "{debt.name}". استمر في التقدم!',
            related_model='Debt',
            related_id=debt.id
        )


def notify_upcoming_subscription(user, subscription):
    """Notify about upcoming subscription (before due date)"""
    if not subscription.is_active or subscription.status != 'active':
        return
    
    if not subscription.next_due_date:
        return
    
    today = timezone.now().date()
    days_until_due = (subscription.next_due_date - today).days
    
    # Check if notification should be sent based on notify_days_before
    if subscription.notify_days_before and isinstance(subscription.notify_days_before, list):
        if days_until_due not in subscription.notify_days_before:
            return
    else:
        # Default: notify 3 days before
        if days_until_due != 3:
            return
    
    if days_until_due > 0:
        severity = 'warning' if days_until_due <= 3 else 'info'
        message = f'الاشتراك "{subscription.name}" مستحق '
        if days_until_due == 1:
            message += 'غداً'
        else:
            message += f'خلال {days_until_due} أيام'
        
        if subscription.amount:
            message += f' - المبلغ: {subscription.amount} {subscription.currency}'
        
        create_notification(
            user=user,
            type=severity,
            title='اشتراك قادم',
            message=message,
            related_model='RecurringInvoice',
            related_id=subscription.id
        )


def notify_subscription_due(user, subscription):
    """Notify when subscription is due today"""
    if not subscription.is_active or subscription.status != 'active':
        return
    
    if not subscription.next_due_date:
        return
    
    today = timezone.now().date()
    
    if subscription.next_due_date == today:
        message = f'الاشتراك "{subscription.name}" مستحق اليوم'
        
        if subscription.amount:
            message += f' - المبلغ: {subscription.amount} {subscription.currency}'
        
        create_notification(
            user=user,
            type='danger',
            title='اشتراك مستحق',
            message=message,
            related_model='RecurringInvoice',
            related_id=subscription.id
        )


def notify_insurance_expiring_soon(user, insurance, days_before=30):
    """Notify about insurance expiring soon"""
    if not insurance.is_active:
        return
    
    today = timezone.now().date()
    days_until_expiry = (insurance.expiry_date - today).days
    
    if 0 <= days_until_expiry <= days_before:
        message = f'تأمين "{insurance.asset.name}" سينتهي خلال {days_until_expiry} أيام'
        if days_until_expiry == 0:
            message = f'تأمين "{insurance.asset.name}" ينتهي اليوم!'
        
        create_notification(
            user=user,
            type='warning' if days_until_expiry > 7 else 'danger',
            title='تأمين قريب من الانتهاء' if days_until_expiry > 0 else 'تأمين منتهي',
            message=message,
            related_model='AssetInsurance',
            related_id=insurance.id
        )


def notify_insurance_expired(user, insurance):
    """Notify when insurance has expired"""
    if not insurance.is_active:
        return
    
    today = timezone.now().date()
    
    if insurance.expiry_date < today:
        message = f'تأمين "{insurance.asset.name}" منتهي منذ {(today - insurance.expiry_date).days} أيام'
        
        create_notification(
            user=user,
            type='danger',
            title='تأمين منتهي',
            message=message,
            related_model='AssetInsurance',
            related_id=insurance.id
        )


def notify_maintenance_due(user, maintenance):
    """Notify about upcoming maintenance"""
    if not maintenance.next_maintenance_date:
        return
    
    today = timezone.now().date()
    days_until_maintenance = (maintenance.next_maintenance_date - today).days
    
    if 0 <= days_until_maintenance <= 7:
        message = f'صيانة "{maintenance.asset.name}" مستحقة خلال {days_until_maintenance} أيام'
        if days_until_maintenance == 0:
            message = f'صيانة "{maintenance.asset.name}" مستحقة اليوم!'
        
        create_notification(
            user=user,
            type='info' if days_until_maintenance > 3 else 'warning',
            title='صيانة قادمة',
            message=message,
            related_model='AssetMaintenance',
            related_id=maintenance.id
        )


def notify_warranty_expiring(user, asset):
    """Notify about warranty expiring soon"""
    if not asset.warranty_expiry:
        return
    
    today = timezone.now().date()
    days_until_expiry = (asset.warranty_expiry - today).days
    
    if 0 <= days_until_expiry <= 30:
        message = f'ضمان "{asset.name}" سينتهي خلال {days_until_expiry} أيام'
        if days_until_expiry == 0:
            message = f'ضمان "{asset.name}" ينتهي اليوم!'
        
        create_notification(
            user=user,
            type='warning' if days_until_expiry > 7 else 'danger',
            title='ضمان قريب من الانتهاء' if days_until_expiry > 0 else 'ضمان منتهي',
            message=message,
            related_model='Asset',
            related_id=asset.id
        )

