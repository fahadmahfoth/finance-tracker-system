"""Audit: Asset computed values, maintenance/depreciation aggregates, insurance."""
import pytest
from datetime import date
from decimal import Decimal

from freezegun import freeze_time

from core.models import Asset, AssetMaintenance
from core.serializers import (
    AssetSerializer, AssetValueHistorySerializer, AssetInsuranceSerializer,
)
from core.tests.fixtures.factories import (
    AssetFactory, DebtFactory, CurrencyExchangeRateFactory,
)


@pytest.mark.django_db
class TestAssetNetValue:
    def test_debt_with_zero_remaining_does_not_reduce_value(self, test_user):
        debt = DebtFactory(user=test_user, currency='USD', total_amount=Decimal('100'),
                           remaining_amount=Decimal('0'))
        asset = AssetFactory(user=test_user, currency='USD', current_value=Decimal('500'), linked_debt=debt)
        assert asset.net_value == Decimal('500')

    def test_net_value_follows_remaining_after_payment(self, test_user):
        from core.models import DebtPayment
        debt = DebtFactory(user=test_user, currency='USD', total_amount=Decimal('1000'),
                           remaining_amount=Decimal('1000'))
        asset = AssetFactory(user=test_user, currency='USD', current_value=Decimal('5000'), linked_debt=debt)
        DebtPayment.objects.create(debt=debt, amount=Decimal('400'), payment_date=date(2024, 1, 1))
        asset = Asset.objects.get(pk=asset.pk)
        assert asset.net_value == Decimal('4400')

    def test_missing_rate_does_not_present_gross_as_net(self, test_user):
        debt = DebtFactory(user=test_user, currency='IQD', total_amount=Decimal('1000000'),
                           remaining_amount=Decimal('1000000'))
        asset = AssetFactory(user=test_user, currency='USD', current_value=Decimal('20000'), linked_debt=debt)
        assert AssetSerializer(asset).data['net_value'] is None


@pytest.mark.django_db
class TestAssetReturns:
    @freeze_time('2024-01-01')
    def test_appreciation_rate_annualised(self, test_user):
        a = AssetFactory(user=test_user, purchase_date=date(2022, 1, 1),
                         purchase_price=Decimal('100'), current_value=Decimal('110'))
        assert float(a.appreciation_rate) == pytest.approx(4.880884817, rel=0.00001)

    @freeze_time('2024-01-01')
    def test_appreciation_rate_edge_cases(self, test_user):
        zero_price = AssetFactory(user=test_user, purchase_date=date(2022, 1, 1),
                                  purchase_price=Decimal('0'), current_value=Decimal('10'))
        same_day = AssetFactory(user=test_user, purchase_date=date(2024, 1, 1),
                                purchase_price=Decimal('100'), current_value=Decimal('150'))
        loss = AssetFactory(user=test_user, purchase_date=date(2022, 1, 1),
                            purchase_price=Decimal('100'), current_value=Decimal('80'))
        assert zero_price.appreciation_rate == 0
        assert same_day.appreciation_rate == 0
        assert loss.appreciation_rate < 0

    def test_total_return_subtracts_maintenance(self, test_user):
        a = AssetFactory(user=test_user, purchase_price=Decimal('1000'), current_value=Decimal('1200'),
                         total_maintenance_cost=Decimal('50'))
        assert a.total_return == Decimal('150')


@pytest.mark.django_db
class TestAssetAggregatesViaApi:
    """total_maintenance_cost / total_depreciation are stored aggregates maintained by the viewsets."""

    def _asset(self, user, currency='USD'):
        return AssetFactory(user=user, currency=currency, purchase_date=date(2020, 1, 1),
                            purchase_price=Decimal('1000'), current_value=Decimal('1000'))

    def test_creating_maintenance_increments_total(self, authenticated_api_client, test_user):
        a = self._asset(test_user)
        r = authenticated_api_client.post('/api/asset-maintenance/', {
            'asset': a.id, 'maintenance_date': '2024-02-01', 'maintenance_type': 'repair',
            'cost': '100.00', 'currency': 'USD'}, format='json')
        assert r.status_code == 201, r.content
        a.refresh_from_db()
        assert a.total_maintenance_cost == Decimal('100.00')

    def test_deleting_maintenance_decrements_total(self, authenticated_api_client, test_user):
        a = self._asset(test_user)
        r = authenticated_api_client.post('/api/asset-maintenance/', {
            'asset': a.id, 'maintenance_date': '2024-02-01', 'maintenance_type': 'repair',
            'cost': '100.00', 'currency': 'USD'}, format='json')
        mid = r.json()['id']
        assert authenticated_api_client.delete(f'/api/asset-maintenance/{mid}/').status_code == 204
        a.refresh_from_db()
        assert a.total_maintenance_cost == Decimal('0')

    def test_total_return_uses_asset_currency_for_maintenance(self, authenticated_api_client, test_user):
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD', rate=Decimal('1.10'),
                                    date=date(2024, 2, 1))
        a = AssetFactory(user=test_user, currency='EUR', purchase_date=date(2020, 1, 1),
                         purchase_price=Decimal('1000'), current_value=Decimal('1200'))
        r = authenticated_api_client.post('/api/asset-maintenance/', {
            'asset': a.id, 'maintenance_date': '2024-02-01', 'maintenance_type': 'repair',
            'cost': '100.00', 'currency': 'EUR'}, format='json')
        assert r.status_code == 201, r.content
        a.refresh_from_db()
        assert a.total_return == Decimal('100')


@pytest.mark.django_db
class TestAssetSerializers:
    def test_net_value_and_return_serialised_as_float(self, test_user):
        a = AssetFactory(user=test_user, currency='USD', purchase_price=Decimal('1000'),
                         current_value=Decimal('1200'))
        data = AssetSerializer(a).data
        assert data['net_value'] == 1200.0 and data['total_return'] == 200.0

    def test_cannot_link_another_users_debt(self, test_user):
        from types import SimpleNamespace
        other_debt = DebtFactory(currency='USD')  # belongs to a different user
        payload = dict(name='House', purchase_date='2024-01-01', purchase_price='1000', currency='USD',
                       current_value='1000', linked_debt=other_debt.id)
        s = AssetSerializer(data=payload, context={'request': SimpleNamespace(user=test_user)})
        assert not s.is_valid()

    def test_value_history_before_purchase_rejected(self, test_user):
        a = AssetFactory(user=test_user, purchase_date=date(2024, 1, 10))
        s = AssetValueHistorySerializer(data={'asset': a.id, 'value_date': '2024-01-09', 'value': '10',
                                              'currency': a.currency})
        assert not s.is_valid()

    def test_value_history_currency_must_match_asset(self, test_user):
        a = AssetFactory(user=test_user, currency='USD', purchase_date=date(2024, 1, 1))
        s = AssetValueHistorySerializer(data={'asset': a.id, 'value_date': '2024-02-01', 'value': '10',
                                              'currency': 'EUR'})
        assert not s.is_valid()


@pytest.mark.django_db
class TestAssetInsurance:
    def _ins(self, asset, **kw):
        from core.models import AssetInsurance
        d = dict(asset=asset, insurance_provider='X', coverage_amount=Decimal('1'),
                 premium_amount=Decimal('1'), start_date=date(2023, 1, 1),
                 expiry_date=date(2024, 7, 1), is_active=True)
        d.update(kw)
        return AssetInsurance.objects.create(**d)

    @freeze_time('2024-06-01')
    def test_expiring_soon_window(self, test_user):
        a = AssetFactory(user=test_user, purchase_date=date(2020, 1, 1))
        assert self._ins(a, expiry_date=date(2024, 6, 1)).is_expiring_soon is True    # today
        assert self._ins(a, expiry_date=date(2024, 7, 1)).is_expiring_soon is True    # +30
        assert self._ins(a, expiry_date=date(2024, 7, 2)).is_expiring_soon is False   # +31
        assert self._ins(a, expiry_date=date(2024, 5, 31)).is_expiring_soon is False  # expired
        assert self._ins(a, expiry_date=date(2024, 6, 10), is_active=False).is_expiring_soon is False

    def test_serializer_rejects_expiry_before_start(self, test_user):
        a = AssetFactory(user=test_user, purchase_date=date(2020, 1, 1))
        s = AssetInsuranceSerializer(data={
            'asset': a.id, 'insurance_provider': 'X', 'coverage_amount': '1', 'premium_amount': '1',
            'start_date': '2024-06-01', 'expiry_date': '2024-05-01'})
        assert not s.is_valid()
