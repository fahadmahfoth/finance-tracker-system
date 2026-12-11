"""
Asset service for managing assets, depreciation, and related calculations
"""
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from ..models import Asset, AssetType, AssetValueHistory, AssetDepreciation, AssetMaintenance, AssetInsurance
from .currency_exchange import convert_to_base_currency, sum_in_currency, user_currency
from ..utils.dates import add_years, elapsed_years, user_today
import logging

logger = logging.getLogger('core')


def calculate_depreciation(asset, method='straight_line', date=None):
    """
    Calculate depreciation for an asset
    
    Args:
        asset: Asset instance
        method: Depreciation method ('straight_line' or 'declining_balance')
        date: Date to calculate depreciation for (default: today)
    
    Returns:
        Dictionary with depreciation_amount and remaining_value
    """
    date = date or user_today(asset.user)
    if date < asset.purchase_date or (asset.asset_type and asset.asset_type.depreciation_method == 'none'):
        return None

    rate = asset.asset_type.default_depreciation_rate if asset.asset_type else None
    rate = Decimal('0.10') if rate is None else rate / 100
    if not 0 <= rate <= 1:
        raise ValueError('Depreciation rate must be between 0% and 100%')

    years = elapsed_years(asset.purchase_date, date)
    cost = asset.purchase_price
    if method == 'straight_line':
        total = min(cost, cost * rate * years)
    elif method == 'declining_balance':
        total = cost - cost * (Decimal('1') - rate) ** years if years else Decimal('0')
    else:
        return None

    return {
        'depreciation_amount': total - asset.total_depreciation,
        'remaining_value': cost - total,
        'total_depreciation': total,
    }


def update_asset_value(asset, new_value, reason='manual', notes=''):
    """
    Update asset value and create history entry
    
    Args:
        asset: Asset instance
        new_value: New current value
        reason: Reason for change (appreciation, depreciation, market_update, manual)
        notes: Additional notes
    """
    if new_value < 0:
        raise ValueError('القيمة يجب أن تكون أكبر من أو تساوي الصفر')
    
    # Create value history entry
    AssetValueHistory.objects.create(
        asset=asset,
        value_date=timezone.now().date(),
        value=new_value,
        currency=asset.currency,
        change_reason=reason,
        notes=notes
    )
    
    # Update asset
    asset.current_value = new_value
    asset.save(update_fields=['current_value', 'updated_at'])
    
    logger.info(f"Asset value updated: {asset.name} to {new_value} ({reason})")


def get_asset_net_worth(user):
    """
    Calculate total net worth (assets - debts)
    
    Args:
        user: User instance
    
    Returns:
        Dictionary with total_assets, total_debts, net_worth
    """
    from ..models import Debt
    
    today = user_today(user)
    currency = user_currency(user)
    assets = Asset.objects.filter(user=user, status='active')
    debts = Debt.objects.filter(user=user, is_active=True)
    total_assets = sum_in_currency(
        ((amount, code, today) for amount, code in assets.values_list('current_value', 'currency')),
        currency,
    )
    total_debts = sum_in_currency(
        ((amount, code, today) for amount, code in debts.values_list('remaining_amount', 'currency')),
        currency,
    )
    return {
        'total_assets': float(total_assets),
        'total_debts': float(total_debts),
        'net_worth': float(total_assets - total_debts),
        'base_currency': currency,
    }


def get_assets_by_type(user, asset_type):
    """
    Get assets filtered by type
    
    Args:
        user: User instance
        asset_type: AssetType instance or None for all
    
    Returns:
        QuerySet of assets
    """
    if asset_type:
        return Asset.objects.filter(user=user, asset_type=asset_type, status='active')
    return Asset.objects.filter(user=user, status='active')


def calculate_total_appreciation(user, period_days=365):
    """
    Calculate total appreciation over a period
    
    Args:
        user: User instance
        period_days: Number of days to look back
    
    Returns:
        Dictionary with appreciation data
    """
    today = timezone.now().date()
    start_date = today - timedelta(days=period_days)
    
    assets = Asset.objects.filter(
        user=user,
        status='active',
        purchase_date__lte=today
    )
    
    total_appreciation = Decimal('0')
    assets_data = []
    
    for asset in assets:
        # Get value at start of period
        start_value_entry = AssetValueHistory.objects.filter(
            asset=asset,
            value_date__lte=start_date
        ).order_by('-value_date').first()
        
        start_value = start_value_entry.value if start_value_entry else asset.purchase_price
        current_value = asset.current_value
        
        appreciation = current_value - start_value
        
        # Convert to base currency
        converted_appreciation = convert_to_base_currency(
            appreciation,
            asset.currency,
            user,
            today
        )
        
        total_appreciation += converted_appreciation
        
        assets_data.append({
            'asset_id': asset.id,
            'asset_name': asset.name,
            'appreciation': float(converted_appreciation),
            'appreciation_rate': float((appreciation / start_value * 100)) if start_value > 0 else 0
        })
    
    try:
        base_currency = user.preferences.default_currency
    except:
        base_currency = 'USD'
    
    return {
        'total_appreciation': float(total_appreciation),
        'period_days': period_days,
        'assets': assets_data,
        'base_currency': base_currency
    }


def get_depreciation_schedule(asset, years=5):
    """
    Get depreciation schedule for an asset
    
    Args:
        asset: Asset instance
        years: Number of years to project
    
    Returns:
        List of depreciation entries
    """
    schedule = []
    method = 'straight_line'
    
    if asset.asset_type:
        method = asset.asset_type.depreciation_method
    
    if method == 'none':
        return schedule
    
    previous = asset.purchase_price
    for year in range(1, years + 1):
        year_end = add_years(asset.purchase_date, year)
        result = calculate_depreciation(asset, method, year_end)
        if result:
            remaining = result['remaining_value']
            schedule.append({
                'year': year,
                'date': year_end.isoformat(),
                'depreciation_amount': float(previous - remaining),
                'remaining_value': float(remaining),
            })
            previous = remaining
    return schedule


def sync_asset_costs(asset, *, maintenance=True, depreciation=True):
    """Persist the selected balances in the asset's currency."""
    fields = []
    if maintenance:
        cost = sum_in_currency(
            asset.maintenances.values_list('cost', 'currency', 'maintenance_date'),
            asset.currency,
        )
        asset.total_maintenance_cost = cost.quantize(Decimal('0.01'))
        fields.append('total_maintenance_cost')
    if depreciation:
        asset.total_depreciation = asset.depreciations.aggregate(
            total=Sum('depreciation_amount'),
        )['total'] or Decimal('0')
        fields.append('total_depreciation')
    asset.save(update_fields=fields)


def get_maintenance_schedule(asset):
    """
    Get maintenance schedule for an asset
    
    Args:
        asset: Asset instance
    
    Returns:
        Dictionary with past and upcoming maintenance
    """
    today = timezone.now().date()
    
    past_maintenance = AssetMaintenance.objects.filter(
        asset=asset,
        maintenance_date__lt=today
    ).order_by('-maintenance_date')
    
    upcoming_maintenance = AssetMaintenance.objects.filter(
        asset=asset,
        next_maintenance_date__gte=today
    ).order_by('next_maintenance_date')
    
    return {
        'past': [
            {
                'id': m.id,
                'date': m.maintenance_date.isoformat(),
                'type': m.maintenance_type,
                'cost': float(m.cost),
                'currency': m.currency,
                'description': m.description
            }
            for m in past_maintenance
        ],
        'upcoming': [
            {
                'id': m.id,
                'date': m.next_maintenance_date.isoformat() if m.next_maintenance_date else None,
                'type': m.maintenance_type,
                'last_maintenance': m.maintenance_date.isoformat(),
                'description': m.description
            }
            for m in upcoming_maintenance if m.next_maintenance_date
        ]
    }


def check_insurance_expiry(user, days=30):
    """
    Check for insurance policies expiring soon
    
    Args:
        user: User instance
        days: Number of days to look ahead
    
    Returns:
        List of expiring insurances
    """
    today = timezone.now().date()
    expiry_date = today + timedelta(days=days)
    
    expiring = AssetInsurance.objects.filter(
        asset__user=user,
        is_active=True,
        expiry_date__gte=today,
        expiry_date__lte=expiry_date
    ).select_related('asset')
    
    return [
        {
            'id': ins.id,
            'asset_id': ins.asset.id,
            'asset_name': ins.asset.name,
            'insurance_provider': ins.insurance_provider,
            'expiry_date': ins.expiry_date.isoformat(),
            'days_until_expiry': (ins.expiry_date - today).days,
            'coverage_amount': float(ins.coverage_amount)
        }
        for ins in expiring
    ]

