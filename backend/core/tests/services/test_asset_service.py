"""
Tests for asset_service depreciation.
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta

from core.services.asset_service import calculate_depreciation, get_depreciation_schedule
from core.tests.fixtures.factories import AssetFactory, AssetTypeFactory


@pytest.mark.django_db
class TestDdecliningBalance:
    def test_declining_balance_uses_purchase_price_and_compounds(self, test_user):
        """remaining = purchase_price * (1 - rate) ** years, uncapped in time."""
        atype = AssetTypeFactory(
            user=test_user, depreciation_method='declining_balance',
            default_depreciation_rate=Decimal('10'),  # 10%/yr
        )
        purchase = date.today() - timedelta(days=int(365.25 * 2))  # ~2 years
        asset = AssetFactory(
            user=test_user, asset_type=atype,
            purchase_price=Decimal('10000'), current_value=Decimal('10000'),
            purchase_date=purchase,
        )

        result = calculate_depreciation(asset, method='declining_balance')
        # 10000 * 0.9^2 = 8100
        assert result['remaining_value'] == pytest.approx(Decimal('8100'), abs=Decimal('5'))
        # Total depreciation ~ 1900 (not frozen at year-1's 1000)
        assert result['total_depreciation'] == pytest.approx(Decimal('1900'), abs=Decimal('5'))

    def test_declining_balance_not_frozen_after_year_one(self, test_user):
        """Year 3 must depreciate more than year 1 (old code capped at 1 year)."""
        atype = AssetTypeFactory(
            user=test_user, depreciation_method='declining_balance',
            default_depreciation_rate=Decimal('20'),
        )
        asset1 = AssetFactory(
            user=test_user, asset_type=atype,
            purchase_price=Decimal('10000'), current_value=Decimal('10000'),
            purchase_date=date.today() - timedelta(days=365),
        )
        asset3 = AssetFactory(
            user=test_user, asset_type=atype,
            purchase_price=Decimal('10000'), current_value=Decimal('10000'),
            purchase_date=date.today() - timedelta(days=365 * 3),
        )
        dep1 = calculate_depreciation(asset1, method='declining_balance')
        dep3 = calculate_depreciation(asset3, method='declining_balance')
        assert dep3['total_depreciation'] > dep1['total_depreciation']

    def test_schedule_does_not_crash_on_feb_29_purchase(self, test_user):
        """get_depreciation_schedule advances years safely (Feb 29 -> Feb 28)."""
        atype = AssetTypeFactory(
            user=test_user, depreciation_method='declining_balance',
            default_depreciation_rate=Decimal('10'),
        )
        asset = AssetFactory(
            user=test_user, asset_type=atype,
            purchase_date=date(2020, 2, 29),
            purchase_price=Decimal('5000'), current_value=Decimal('5000'),
        )
        # Should not raise ValueError on the leap-day year rollover.
        schedule = get_depreciation_schedule(asset, years=3)
        assert isinstance(schedule, list)
