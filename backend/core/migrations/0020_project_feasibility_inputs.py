from django.core.validators import MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0019_expense_subscription_provenance')]
    operations = [
        migrations.AddField(
            model_name='project', name='initial_investment',
            field=models.DecimalField(
                blank=True, decimal_places=2, max_digits=15, null=True, validators=[MinValueValidator(0)],
            ),
        ),
        migrations.AddField(
            model_name='projectexpense', name='cost_behavior',
            field=models.CharField(
                blank=True, choices=[('fixed', 'Fixed'), ('variable', 'Variable')], max_length=10,
            ),
        ),
    ]
