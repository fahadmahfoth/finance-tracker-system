from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('core', '0020_project_feasibility_inputs')]
    operations = [
        migrations.RenameIndex(
            model_name='assettype',
            old_name='core_assetty_user_id_2a3b4c_idx',
            new_name='core_assett_user_id_b3eaa0_idx',
        ),
    ]
