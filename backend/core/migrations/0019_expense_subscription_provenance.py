from django.db import migrations, models
import django.db.models.deletion


def link_identifiable_expenses(apps, schema_editor):
    invoice_model = apps.get_model('core', 'Invoice')
    expense_model = apps.get_model('core', 'ExpenseEntry')
    database = schema_editor.connection.alias
    prefix = 'Generated from subscription: '
    for invoice in invoice_model.objects.using(database).filter(subscription__isnull=False).iterator():
        if not invoice.notes.startswith(prefix):
            continue
        matches = list(expense_model.objects.using(database).filter(
            user_id=invoice.user_id, currency=invoice.currency, date=invoice.issue_date, amount=invoice.amount,
            notes='Auto-generated from subscription: ' + invoice.notes[len(prefix):],
            subscription_invoice__isnull=True,
        ).values_list('pk', flat=True)[:2])
        if len(matches) == 1:
            expense_model.objects.using(database).filter(pk=matches[0]).update(subscription_invoice=invoice.pk)


class Migration(migrations.Migration):
    dependencies = [('core', '0018_recurring_invoice_occurrences')]
    operations = [
        migrations.AddField(
            model_name='expenseentry', name='subscription_invoice',
            field=models.OneToOneField(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='generated_expense', to='core.invoice',
            ),
        ),
        migrations.RunPython(link_identifiable_expenses, migrations.RunPython.noop),
    ]
