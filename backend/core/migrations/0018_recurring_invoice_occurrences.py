import re

from django.db import migrations, models
import django.db.models.deletion


def link_previous_invoices(apps, schema_editor):
    invoice_model = apps.get_model('core', 'Invoice')
    subscription_model = apps.get_model('core', 'RecurringInvoice')
    database = schema_editor.connection.alias
    goal_model = apps.get_model('core', 'Goal')
    preferences = dict(apps.get_model('core', 'UserPreferences').objects.using(database).values_list(
        'user_id', 'default_currency',
    ))
    for currency in {'USD', *preferences.values()}:
        if currency != 'USD':
            users = [user_id for user_id, code in preferences.items() if code == currency]
            goal_model.objects.using(database).filter(user_id__in=users).update(currency=currency)
    goal_model.objects.using(database).filter(currency='').update(currency='USD')

    for invoice in invoice_model.objects.using(database).filter(invoice_number__startswith='SUB-').iterator():
        match = re.fullmatch(r'SUB-(\d+)-\d+', invoice.invoice_number)
        if not match or not invoice.notes.startswith('Generated from subscription: '):
            continue
        subscription = subscription_model.objects.using(database).filter(
            pk=int(match[1]), user_id=invoice.user_id,
        ).first()
        if subscription:
            invoice_model.objects.using(database).filter(pk=invoice.pk).update(subscription_id=subscription.pk)
    for subscription in subscription_model.objects.using(database).only('next_due_date').iterator():
        subscription_model.objects.using(database).filter(pk=subscription.pk).update(
            anchor_day=subscription.next_due_date.day,
        )


class Migration(migrations.Migration):
    dependencies = [('core', '0017_financial_snapshot_baselines')]
    operations = [
        migrations.AddField(
            model_name='goal',
            name='currency',
            field=models.CharField(blank=True, max_length=3),
        ),
        migrations.AddField(
            model_name='recurringinvoice',
            name='anchor_day',
            field=models.PositiveSmallIntegerField(editable=False, null=True),
        ),
        migrations.AddField(
            model_name='invoice',
            name='subscription',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='invoices', to='core.recurringinvoice',
            ),
        ),
        migrations.AddField(
            model_name='invoice', name='subscription_due_date',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddConstraint(
            model_name='invoice',
            constraint=models.UniqueConstraint(
                fields=('subscription', 'subscription_due_date'), name='unique_subscription_due_invoice',
            ),
        ),
        migrations.RunPython(link_previous_invoices, migrations.RunPython.noop),
    ]
