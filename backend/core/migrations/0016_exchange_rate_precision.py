from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0015_project_enhancements')]

    operations = [
        migrations.AlterField(
            model_name='currencyexchangerate',
            name='rate',
            field=models.DecimalField(
                decimal_places=12,
                max_digits=24,
                validators=[MinValueValidator(Decimal('0.000000000001'))],
            ),
        ),
        migrations.AddField(
            model_name='currencyexchangerate',
            name='source',
            field=models.CharField(default='legacy', max_length=32),
        ),
    ]
