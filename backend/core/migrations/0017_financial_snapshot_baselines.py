from decimal import Decimal

from django.db import migrations, models
from django.db.models import Sum


def preserve_opening_balances(apps, schema_editor):
    debt_model = apps.get_model('core', 'Debt')
    payment_model = apps.get_model('core', 'DebtPayment')
    database = schema_editor.connection.alias
    for debt in debt_model.objects.using(database).only('remaining_amount').iterator():
        paid = payment_model.objects.using(database).filter(debt_id=debt.pk).aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0')
        debt_model.objects.using(database).filter(pk=debt.pk).update(
            opening_balance=debt.remaining_amount + paid
        )


class Migration(migrations.Migration):
    dependencies = [('core', '0016_exchange_rate_precision')]
    operations = [
        migrations.AddField(
            model_name='debt',
            name='opening_balance',
            field=models.DecimalField(decimal_places=2, editable=False, max_digits=19, null=True),
        ),
        migrations.AddField(
            model_name='reportsnapshot',
            name='snapshot_details',
            field=models.JSONField(default=dict),
        ),
        migrations.RunPython(preserve_opening_balances, migrations.RunPython.noop),
    ]
