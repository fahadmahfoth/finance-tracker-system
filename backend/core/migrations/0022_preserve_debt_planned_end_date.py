from django.db import migrations, models


def retain_planned_dates(apps, schema_editor):
    debt_model = apps.get_model('core', 'Debt')
    debt_model.objects.using(schema_editor.connection.alias).filter(
        is_active=True, end_date__isnull=False,
    ).update(planned_end_date=models.F('end_date'))


class Migration(migrations.Migration):
    dependencies = [('core', '0021_shorten_asset_type_index_name')]
    operations = [
        migrations.AddField(
            model_name='debt', name='planned_end_date',
            field=models.DateField(editable=False, null=True),
        ),
        migrations.RunPython(retain_planned_dates, migrations.RunPython.noop),
    ]
