# Generated migration for Asset models

from django.conf import settings
from django.db import migrations, models
import django.core.validators
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('core', '0013_recurringinvoice'),
    ]

    operations = [
        migrations.CreateModel(
            name='AssetType',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=255)),
                ('description', models.TextField(blank=True)),
                ('depreciation_method', models.CharField(choices=[('straight_line', 'Straight Line'), ('declining_balance', 'Declining Balance'), ('none', 'None')], default='straight_line', max_length=20)),
                ('default_depreciation_rate', models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True, validators=[django.core.validators.MinValueValidator(0)])),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='asset_types', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Asset',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=255)),
                ('description', models.TextField(blank=True)),
                ('purchase_date', models.DateField()),
                ('purchase_price', models.DecimalField(decimal_places=2, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('currency', models.CharField(choices=[('USD', 'USD'), ('EUR', 'EUR'), ('SAR', 'SAR'), ('AED', 'AED'), ('EGP', 'EGP'), ('IQD', 'IQD')], default='USD', max_length=3)),
                ('purchase_source', models.CharField(blank=True, max_length=255)),
                ('current_value', models.DecimalField(decimal_places=2, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('location', models.CharField(blank=True, max_length=255)),
                ('serial_number', models.CharField(blank=True, max_length=255)),
                ('status', models.CharField(choices=[('active', 'Active'), ('sold', 'Sold'), ('disposed', 'Disposed'), ('lost', 'Lost')], default='active', max_length=20)),
                ('warranty_expiry', models.DateField(blank=True, null=True)),
                ('notes', models.TextField(blank=True)),
                ('total_maintenance_cost', models.DecimalField(decimal_places=2, default=0, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('total_depreciation', models.DecimalField(decimal_places=2, default=0, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('asset_type', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='assets', to='core.assettype')),
                ('linked_debt', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='linked_assets', to='core.debt')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='assets', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-purchase_date', 'name'],
            },
        ),
        migrations.CreateModel(
            name='AssetValueHistory',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('value_date', models.DateField()),
                ('value', models.DecimalField(decimal_places=2, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('currency', models.CharField(choices=[('USD', 'USD'), ('EUR', 'EUR'), ('SAR', 'SAR'), ('AED', 'AED'), ('EGP', 'EGP'), ('IQD', 'IQD')], default='USD', max_length=3)),
                ('change_reason', models.CharField(choices=[('appreciation', 'Appreciation'), ('depreciation', 'Depreciation'), ('market_update', 'Market Update'), ('manual', 'Manual Update')], default='manual', max_length=20)),
                ('notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('asset', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='value_history', to='core.asset')),
            ],
            options={
                'ordering': ['-value_date', '-created_at'],
            },
        ),
        migrations.CreateModel(
            name='AssetDepreciation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('depreciation_date', models.DateField()),
                ('depreciation_amount', models.DecimalField(decimal_places=2, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('remaining_value', models.DecimalField(decimal_places=2, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('method', models.CharField(choices=[('straight_line', 'Straight Line'), ('declining_balance', 'Declining Balance')], default='straight_line', max_length=20)),
                ('notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('asset', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='depreciations', to='core.asset')),
            ],
            options={
                'ordering': ['-depreciation_date', '-created_at'],
            },
        ),
        migrations.CreateModel(
            name='AssetMaintenance',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('maintenance_date', models.DateField()),
                ('maintenance_type', models.CharField(choices=[('routine', 'Routine'), ('repair', 'Repair'), ('upgrade', 'Upgrade')], default='routine', max_length=20)),
                ('cost', models.DecimalField(decimal_places=2, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('currency', models.CharField(choices=[('USD', 'USD'), ('EUR', 'EUR'), ('SAR', 'SAR'), ('AED', 'AED'), ('EGP', 'EGP'), ('IQD', 'IQD')], default='USD', max_length=3)),
                ('description', models.TextField(blank=True)),
                ('service_provider', models.CharField(blank=True, max_length=255)),
                ('warranty_covered', models.BooleanField(default=False)),
                ('next_maintenance_date', models.DateField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('asset', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='maintenances', to='core.asset')),
            ],
            options={
                'ordering': ['-maintenance_date', '-created_at'],
            },
        ),
        migrations.CreateModel(
            name='AssetInsurance',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('insurance_provider', models.CharField(max_length=255)),
                ('policy_number', models.CharField(blank=True, max_length=255)),
                ('coverage_amount', models.DecimalField(decimal_places=2, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('premium_amount', models.DecimalField(decimal_places=2, max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ('premium_frequency', models.CharField(choices=[('monthly', 'Monthly'), ('quarterly', 'Quarterly'), ('yearly', 'Yearly')], default='yearly', max_length=20)),
                ('start_date', models.DateField()),
                ('expiry_date', models.DateField()),
                ('is_active', models.BooleanField(default=True)),
                ('notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('asset', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='insurances', to='core.asset')),
            ],
            options={
                'ordering': ['-expiry_date', '-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='assettype',
            index=models.Index(fields=['user', 'is_active'], name='core_assetty_user_id_2a3b4c_idx'),
        ),
        migrations.AddIndex(
            model_name='asset',
            index=models.Index(fields=['user', 'status'], name='core_asset_user_id_5d6e7f_idx'),
        ),
        migrations.AddIndex(
            model_name='asset',
            index=models.Index(fields=['user', 'asset_type'], name='core_asset_user_id_8a9b0c_idx'),
        ),
        migrations.AddIndex(
            model_name='asset',
            index=models.Index(fields=['user', '-purchase_date'], name='core_asset_user_id_1d2e3f_idx'),
        ),
        migrations.AddIndex(
            model_name='asset',
            index=models.Index(fields=['status'], name='core_asset_status_4a5b6c_idx'),
        ),
        migrations.AddIndex(
            model_name='assetvaluehistory',
            index=models.Index(fields=['asset', '-value_date'], name='core_assetv_asset_i_7d8e9f_idx'),
        ),
        migrations.AddIndex(
            model_name='assetvaluehistory',
            index=models.Index(fields=['value_date'], name='core_assetv_value_d_0a1b2c_idx'),
        ),
        migrations.AddIndex(
            model_name='assetdepreciation',
            index=models.Index(fields=['asset', '-depreciation_date'], name='core_assetd_asset_i_3c4d5e_idx'),
        ),
        migrations.AddIndex(
            model_name='assetdepreciation',
            index=models.Index(fields=['depreciation_date'], name='core_assetd_depreci_6f7g8h_idx'),
        ),
        migrations.AddIndex(
            model_name='assetmaintenance',
            index=models.Index(fields=['asset', '-maintenance_date'], name='core_assetm_asset_i_9i0j1k_idx'),
        ),
        migrations.AddIndex(
            model_name='assetmaintenance',
            index=models.Index(fields=['maintenance_date'], name='core_assetm_mainten_2l3m4n_idx'),
        ),
        migrations.AddIndex(
            model_name='assetmaintenance',
            index=models.Index(fields=['next_maintenance_date'], name='core_assetm_next_ma_5o6p7q_idx'),
        ),
        migrations.AddIndex(
            model_name='assetinsurance',
            index=models.Index(fields=['asset', 'is_active'], name='core_asseti_asset_i_8r9s0t_idx'),
        ),
        migrations.AddIndex(
            model_name='assetinsurance',
            index=models.Index(fields=['expiry_date'], name='core_asseti_expiry__1u2v3w_idx'),
        ),
        migrations.AddIndex(
            model_name='assetinsurance',
            index=models.Index(fields=['is_active', 'expiry_date'], name='core_asseti_is_acti_4x5y6z_idx'),
        ),
        migrations.AlterUniqueTogether(
            name='assettype',
            unique_together={('user', 'name')},
        ),
    ]

