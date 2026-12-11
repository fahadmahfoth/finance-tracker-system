"""
Audit tests for core/services/asset_service.py
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta

from django.core.cache import cache

from core.models import AssetValueHistory
from core.services.asset_service import (
    calculate_depreciation, get_depreciation_schedule, update_asset_value,
    get_asset_net_worth, calculate_total_appreciation,
)
from core.tests.fixtures.factories import (
    AssetFactory, AssetTypeFactory, DebtFactory, CurrencyExchangeRateFactory,
)


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


def _asset(user, method='straight_line', rate='10', price='10000', purchase=None, **kw):
    atype = AssetTypeFactory(user=user, depreciation_method=method,
                             default_depreciation_rate=None if rate is None else Decimal(rate))
    return AssetFactory(
        user=user, asset_type=atype, purchase_price=Decimal(price),
        current_value=Decimal(price), currency=kw.pop('currency', 'USD'),
        purchase_date=purchase or (date.today() - timedelta(days=365)), **kw)


# --------------------------------------------------------------------------
# Depreciation
# --------------------------------------------------------------------------
@pytest.mark.django_db
class TestDepreciation:
    def test_straight_line_ten_years_to_zero_never_negative(self, test_user):
        a = _asset(test_user, purchase=date(2000, 1, 1))
        # 10% / yr => fully depreciated after 10y. 26y later must clamp at 0.
        res = calculate_depreciation(a, 'straight_line', date(2026, 1, 1))
        assert res['remaining_value'] == Decimal('0')

    def test_total_depreciation_capped_at_purchase_price(self, test_user):
        a = _asset(test_user, purchase=date(2000, 1, 1))
        res = calculate_depreciation(a, 'straight_line', date(2026, 1, 1))
        assert res['total_depreciation'] == Decimal('10000')
        assert res['depreciation_amount'] == Decimal('10000')

    def test_straight_line_half_life(self, test_user):
        a = _asset(test_user, purchase=date(2020, 1, 1))
        # 5 yrs (1827 d / 365.25 = 5.002) -> ~5000 depreciated
        res = calculate_depreciation(a, 'straight_line', date(2025, 1, 1))
        assert res['remaining_value'] == pytest.approx(Decimal('5000'), abs=Decimal('5'))

    def test_declining_balance_never_reaches_below_zero(self, test_user):
        a = _asset(test_user, method='declining_balance', rate='20', purchase=date(1950, 1, 1))
        res = calculate_depreciation(a, 'declining_balance', date(2026, 1, 1))
        assert res['remaining_value'] >= 0
        assert res['remaining_value'] < Decimal('1')

    def test_declining_balance_two_years(self, test_user):
        a = _asset(test_user, method='declining_balance', rate='10', purchase=date(2024, 1, 1))
        res = calculate_depreciation(a, 'declining_balance', date(2026, 1, 1))
        # 10000 * 0.9 ** (731/365.25 = 2.0014) ~= 8098.9 ; 8100 within 3
        assert res['remaining_value'] == pytest.approx(Decimal('8100'), abs=Decimal('3'))

    def test_before_purchase_returns_none(self, test_user):
        a = _asset(test_user, purchase=date(2024, 6, 1))
        assert calculate_depreciation(a, 'straight_line', date(2024, 5, 31)) is None

    def test_purchase_day_has_zero_depreciation(self, test_user):
        a = _asset(test_user, purchase=date(2024, 6, 1))
        res = calculate_depreciation(a, 'straight_line', date(2024, 6, 1))
        assert res['total_depreciation'] == Decimal('0') and res['remaining_value'] == Decimal('10000')

    def test_unknown_method_returns_none(self, test_user):
        assert calculate_depreciation(_asset(test_user), 'units_of_production') is None

    def test_missing_rate_defaults_to_ten_percent(self, test_user):
        a = _asset(test_user, rate=None, purchase=date(2020, 1, 1))
        res = calculate_depreciation(a, 'straight_line', date(2025, 1, 1))
        assert res['remaining_value'] == pytest.approx(Decimal('5000'), abs=Decimal('5'))

    def test_depreciation_amount_is_delta_vs_recorded_total(self, test_user):
        a = _asset(test_user, purchase=date(2023, 1, 1), total_depreciation=Decimal('400'))
        res = calculate_depreciation(a, 'straight_line', date(2024, 1, 1))
        # 365 d / 365.25 = 0.9993 yr -> cumulative 999.3 ; already recorded 400 -> delta ~ 599
        assert res['depreciation_amount'] == pytest.approx(Decimal('600'), abs=Decimal('2'))

    def test_explicit_zero_rate_means_no_depreciation(self, test_user):
        a = _asset(test_user, rate='0.00', purchase=date(2016, 1, 1))
        res = calculate_depreciation(a, 'straight_line', date(2026, 1, 1))
        assert res is None or res['remaining_value'] == Decimal('10000')

    def test_method_none_type_is_not_depreciated(self, test_user):
        a = _asset(test_user, method='none', rate='10', purchase=date(2020, 1, 1))
        assert calculate_depreciation(a, 'straight_line', date(2025, 1, 1)) is None

    def test_one_calendar_year_is_exactly_one_rate(self, test_user):
        a = _asset(test_user, purchase=date(2023, 1, 1))
        res = calculate_depreciation(a, 'straight_line', date(2024, 1, 1))
        assert res['remaining_value'] == pytest.approx(Decimal('9000'), abs=Decimal('0.01'))


@pytest.mark.django_db
class TestSchedule:
    def test_none_method_gives_empty_schedule(self, test_user):
        a = _asset(test_user, method='none', rate=None)
        assert get_depreciation_schedule(a, 5) == []

    def test_remaining_value_decreases_each_year(self, test_user):
        a = _asset(test_user, purchase=date(date.today().year - 4, 1, 1))
        rows = get_depreciation_schedule(a, 3)
        assert [r['year'] for r in rows] == [1, 2, 3]
        rem = [r['remaining_value'] for r in rows]
        assert rem == sorted(rem, reverse=True)
        # 10% straight line: ~9000, ~8000, ~7000
        for got, want in zip(rem, (9000, 8000, 7000)):
            assert got == pytest.approx(want, abs=5)

    def test_each_row_is_that_years_depreciation(self, test_user):
        a = _asset(test_user, purchase=date(date.today().year - 4, 1, 1))
        rows = get_depreciation_schedule(a, 3)
        for r in rows:
            assert r['depreciation_amount'] == pytest.approx(1000, abs=5)

    def test_schedule_projects_future_years(self, test_user):
        a = _asset(test_user, purchase=date.today() - timedelta(days=10))
        assert len(get_depreciation_schedule(a, 3)) == 3


# --------------------------------------------------------------------------
# update_asset_value
# --------------------------------------------------------------------------
@pytest.mark.django_db
class TestUpdateValue:
    def test_creates_history_and_updates_value(self, test_user):
        a = _asset(test_user)
        update_asset_value(a, Decimal('7500.50'), reason='market_update', notes='n')
        a.refresh_from_db()
        assert a.current_value == Decimal('7500.50')
        h = AssetValueHistory.objects.get(asset=a)
        assert h.value == Decimal('7500.50') and h.change_reason == 'market_update'

    def test_zero_allowed_negative_rejected(self, test_user):
        a = _asset(test_user)
        update_asset_value(a, Decimal('0'))
        with pytest.raises(ValueError):
            update_asset_value(a, Decimal('-0.01'))


# --------------------------------------------------------------------------
# Net worth
# --------------------------------------------------------------------------
@pytest.mark.django_db
class TestNetWorth:
    def test_mixed_currency_unlinked(self, test_user):
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('1.10'), date=date.today())
        AssetFactory(user=test_user, currency='EUR', current_value=Decimal('1000'), linked_debt=None)
        DebtFactory(user=test_user, currency='USD', total_amount=Decimal('100'),
                    remaining_amount=Decimal('100'))
        r = get_asset_net_worth(test_user)
        # assets 1000 EUR * 1.10 = 1100 ; debts 100 ; net 1000
        assert r['total_assets'] == pytest.approx(1100.0)
        assert r['total_debts'] == pytest.approx(100.0)
        assert r['net_worth'] == pytest.approx(1000.0)

    def test_only_active_assets_and_debts_counted(self, test_user):
        AssetFactory(user=test_user, current_value=Decimal('500'), status='sold', linked_debt=None)
        DebtFactory(user=test_user, total_amount=Decimal('50'), remaining_amount=Decimal('50'),
                    is_active=False)
        r = get_asset_net_worth(test_user)
        assert r['net_worth'] == 0.0

    def test_linked_debt_counted_once(self, test_user):
        debt = DebtFactory(user=test_user, currency='USD', total_amount=Decimal('5000'),
                           remaining_amount=Decimal('5000'))
        AssetFactory(user=test_user, currency='USD', current_value=Decimal('20000'), linked_debt=debt)
        r = get_asset_net_worth(test_user)
        # house 20000 - mortgage 5000 = 15000 (implementation: 15000 - 5000 = 10000)
        assert r['net_worth'] == pytest.approx(15000.0)

    def test_total_assets_is_gross_value(self, test_user):
        debt = DebtFactory(user=test_user, currency='USD', total_amount=Decimal('5000'),
                           remaining_amount=Decimal('5000'))
        AssetFactory(user=test_user, currency='USD', current_value=Decimal('20000'), linked_debt=debt)
        r = get_asset_net_worth(test_user)
        assert r['total_assets'] == pytest.approx(20000.0)
        assert r['total_debts'] == pytest.approx(5000.0)

    def test_underwater_asset_net_worth(self, test_user):
        debt = DebtFactory(user=test_user, currency='USD', total_amount=Decimal('50000'),
                           remaining_amount=Decimal('50000'))
        AssetFactory(user=test_user, currency='USD', current_value=Decimal('20000'), linked_debt=debt)
        assert get_asset_net_worth(test_user)['net_worth'] == pytest.approx(-30000.0)


# --------------------------------------------------------------------------
# Appreciation
# --------------------------------------------------------------------------
@pytest.mark.django_db
class TestAppreciation:
    def test_uses_history_value_at_period_start_and_converts(self, test_user):
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('1.10'), date=date.today())
        a = AssetFactory(user=test_user, currency='EUR', purchase_date=date.today() - timedelta(days=700),
                         purchase_price=Decimal('10000'), current_value=Decimal('15000'))
        AssetValueHistory.objects.create(asset=a, value_date=date.today() - timedelta(days=400),
                                         value=Decimal('12000'), currency='EUR')
        r = calculate_total_appreciation(test_user, 365)
        # (15000 - 12000) = 3000 EUR * 1.10 = 3300 USD ; 3000/12000 = 25 %
        assert r['total_appreciation'] == pytest.approx(3300.0)
        assert r['assets'][0]['appreciation_rate'] == pytest.approx(25.0)

    def test_falls_back_to_purchase_price_without_history(self, test_user):
        AssetFactory(user=test_user, currency='USD', purchase_date=date.today() - timedelta(days=700),
                     purchase_price=Decimal('10000'), current_value=Decimal('9000'))
        r = calculate_total_appreciation(test_user, 365)
        assert r['total_appreciation'] == pytest.approx(-1000.0)

    def test_asset_bought_within_period_is_included(self, test_user):
        AssetFactory(user=test_user, currency='USD', purchase_date=date.today() - timedelta(days=100),
                     purchase_price=Decimal('10000'), current_value=Decimal('11000'))
        assert calculate_total_appreciation(test_user, 365)['total_appreciation'] == pytest.approx(1000.0)
