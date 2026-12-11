"""
Audit tests for core/services/debt_analysis.py

Debts are interest-free by design: any schedule must sum to exactly the
remaining principal, never more.
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta

from django.core.cache import cache

from core.services.debt_analysis import (
    calculate_debt_to_income_ratio, calculate_total_monthly_debt_payments,
    calculate_debt_payoff_timeline, identify_high_priority_debts,
    suggest_debt_payoff_strategy, calculate_savings_from_early_payoff,
    get_debt_summary,
)
from core.tests.fixtures.factories import (
    DebtFactory, IncomeEntryFactory, IncomeSourceFactory, CurrencyExchangeRateFactory,
)


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


def _debt(user, **kw):
    kw.setdefault('currency', 'USD')
    kw.setdefault('total_amount', Decimal('1000'))
    kw.setdefault('remaining_amount', kw['total_amount'])
    return DebtFactory(user=user, **kw)


# --------------------------------------------------------------------------
# Debt-to-income
# --------------------------------------------------------------------------
@pytest.mark.django_db
class TestDebtToIncome:
    def _income(self, user, amount, days_ago=10, currency='USD'):
        src = IncomeSourceFactory(user=user, currency=currency)
        return IncomeEntryFactory(user=user, source=src, amount=Decimal(amount),
                                  currency=currency, date=date.today() - timedelta(days=days_ago))

    def test_ratio_is_payments_over_three_month_average_income(self, test_user):
        # income: 3 x 1000 in last 90d -> avg 1000/month ; debt payment 350
        for d in (5, 35, 65):
            self._income(test_user, '1000', d)
        _debt(test_user, monthly_payment=Decimal('350'))
        r = calculate_debt_to_income_ratio(test_user)
        # 350 / 1000 * 100 = 35 %
        assert r['ratio'] == pytest.approx(35.0)
        assert r['status'] == 'healthy'
        assert r['monthly_income'] == pytest.approx(1000.0)

    @pytest.mark.parametrize('payment,status', [
        ('359', 'healthy'),     # 35.9 %
        ('360', 'warning'),     # exactly 36 %
        ('429', 'warning'),     # 42.9 %
        ('430', 'critical'),    # exactly 43 %
    ])
    def test_status_thresholds(self, test_user, payment, status):
        for d in (5, 35, 65):
            self._income(test_user, '1000', d)
        _debt(test_user, monthly_payment=Decimal(payment))
        assert calculate_debt_to_income_ratio(test_user)['status'] == status

    def test_mixed_currency_payments_and_income_are_converted(self, test_user):
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('1.10'), date=date.today())
        for d in (5, 35, 65):
            self._income(test_user, '1000', d)
        _debt(test_user, currency='EUR', monthly_payment=Decimal('200'))
        # 200 EUR * 1.10 = 220 USD ; 220/1000 = 22 %
        assert calculate_debt_to_income_ratio(test_user)['ratio'] == pytest.approx(22.0)
        assert calculate_total_monthly_debt_payments(test_user) == pytest.approx(220.0)

    def test_no_income_gives_no_income_status_not_division_error(self, test_user):
        _debt(test_user, monthly_payment=Decimal('100'))
        r = calculate_debt_to_income_ratio(test_user)
        assert r['status'] == 'no_income' and r['ratio'] == 0

    def test_inactive_debts_ignored(self, test_user):
        _debt(test_user, monthly_payment=Decimal('999'), is_active=False)
        assert calculate_total_monthly_debt_payments(test_user) == 0.0


# --------------------------------------------------------------------------
# Payoff timeline
# --------------------------------------------------------------------------
@pytest.mark.django_db
class TestPayoffTimeline:
    def test_interest_free_schedule_sums_to_remaining(self, test_user):
        debt = _debt(test_user, total_amount=Decimal('1000'), monthly_payment=Decimal('300'),
                     due_date=date(2099, 1, 15))
        res = calculate_debt_payoff_timeline(test_user, debt)
        pays = [p['payment_amount'] for p in res['timeline']]
        # 300 + 300 + 300 + 100 = 1000 : no interest component
        assert pays == [300.0, 300.0, 300.0, 100.0]
        assert sum(pays) == 1000.0
        assert res['timeline'][-1]['remaining_after'] == 0.0
        assert res['total_months'] == 4

    def test_partially_paid_debt_only_schedules_remaining(self, test_user):
        debt = _debt(test_user, total_amount=Decimal('1000'), remaining_amount=Decimal('250'),
                     monthly_payment=Decimal('100'), due_date=date(2099, 1, 15))
        res = calculate_debt_payoff_timeline(test_user, debt)
        # 100 + 100 + 50
        assert [p['payment_amount'] for p in res['timeline']] == [100.0, 100.0, 50.0]

    @pytest.mark.parametrize('mp', [None, Decimal('0')])
    def test_no_monthly_payment_returns_none(self, test_user, mp):
        debt = _debt(test_user, monthly_payment=mp)
        assert calculate_debt_payoff_timeline(test_user, debt) is None

    def test_zero_remaining_gives_empty_timeline(self, test_user):
        debt = _debt(test_user, remaining_amount=Decimal('0'), monthly_payment=Decimal('100'))
        res = calculate_debt_payoff_timeline(test_user, debt)
        assert res['timeline'] == [] and res['total_months'] == 0

    def test_long_debt_is_not_truncated_at_ten_years(self, test_user):
        debt = _debt(test_user, debt_type='mortgage', total_amount=Decimal('150000'),
                     monthly_payment=Decimal('1000'), due_date=date(2099, 1, 15))
        res = calculate_debt_payoff_timeline(test_user, debt)
        # 150000 / 1000 = 150 months
        assert res['total_months'] == 150
        assert res['timeline'][-1]['remaining_after'] == 0.0

    def test_total_payments_equals_sum_of_scheduled_payments(self, test_user):
        debt = _debt(test_user, total_amount=Decimal('1000'), remaining_amount=Decimal('400'),
                     monthly_payment=Decimal('100'), due_date=date(2099, 1, 15))
        res = calculate_debt_payoff_timeline(test_user, debt)
        # scheduled: 4 x 100 = 400 ; implementation returns 1000-400 = 600
        assert res['total_payments'] == pytest.approx(400.0)

    def test_dates_keep_original_day_of_month(self, test_user):
        debt = _debt(test_user, total_amount=Decimal('400'), monthly_payment=Decimal('100'),
                     due_date=date(2099, 1, 31))
        res = calculate_debt_payoff_timeline(test_user, debt)
        dates = [p['payment_date'] for p in res['timeline']]
        # 2099 is not a leap year: Jan 31, Feb 28, Mar 31, Apr 30
        assert dates == ['2099-01-31', '2099-02-28', '2099-03-31', '2099-04-30']


# --------------------------------------------------------------------------
# Priority & strategy
# --------------------------------------------------------------------------
@pytest.mark.django_db
class TestPriority:
    def test_priority_compares_in_base_currency(self, test_user):
        CurrencyExchangeRateFactory(from_currency='IQD', to_currency='USD',
                                    rate=Decimal('0.0007'), date=date.today())
        # IQD 100,000 monthly = 70 USD ; USD 50 monthly. Same completion, none overdue.
        iqd = _debt(test_user, name='iqd', currency='IQD', total_amount=Decimal('1000000'),
                    monthly_payment=Decimal('100000'), due_date=date.today() + timedelta(days=5))
        usd = _debt(test_user, name='usd', currency='USD', total_amount=Decimal('1000'),
                    monthly_payment=Decimal('50'), due_date=date.today() + timedelta(days=5))
        assert identify_high_priority_debts(test_user)[0].id == iqd.id

    def test_overdue_debt_ranks_before_non_overdue(self, test_user):
        overdue = _debt(test_user, name='overdue', monthly_payment=Decimal('10'),
                        due_date=date.today() - timedelta(days=5))
        big = _debt(test_user, name='big', monthly_payment=Decimal('200'),
                    due_date=date.today() + timedelta(days=5))
        order = [d.id for d in identify_high_priority_debts(test_user)]
        assert order[0] == overdue.id


@pytest.mark.django_db
class TestStrategy:
    def test_no_debts(self, test_user):
        assert suggest_debt_payoff_strategy(test_user)['strategy'] == 'no_debts'

    def test_snowball_orders_smallest_remaining_first_and_minimums_sum(self, test_user):
        a = _debt(test_user, name='a', total_amount=Decimal('900'), monthly_payment=Decimal('90'),
                  due_date=date.today() + timedelta(days=9))
        b = _debt(test_user, name='b', total_amount=Decimal('100'), monthly_payment=Decimal('10'),
                  due_date=date.today() + timedelta(days=9))
        res = suggest_debt_payoff_strategy(test_user)
        step2 = next(s for s in res['steps'] if s['step'] == 2)
        step3 = next(s for s in res['steps'] if s['step'] == 3)
        assert step2['total_minimum'] == pytest.approx(100.0)   # 90 + 10
        assert [d['id'] for d in step3['recommended_order']] == [b.id, a.id]
        assert res['total_remaining'] == pytest.approx(1000.0)  # 900 + 100

    def test_mixed_currency_minimum_converted(self, test_user):
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD',
                                    rate=Decimal('1.10'), date=date.today())
        _debt(test_user, currency='EUR', monthly_payment=Decimal('100'),
              due_date=date.today() + timedelta(days=9))
        _debt(test_user, currency='USD', monthly_payment=Decimal('50'),
              due_date=date.today() + timedelta(days=9))
        step2 = next(s for s in suggest_debt_payoff_strategy(test_user)['steps'] if s['step'] == 2)
        assert step2['total_minimum'] == pytest.approx(160.0)   # 100*1.10 + 50

    def test_minimum_includes_overdue_debts(self, test_user):
        _debt(test_user, name='late', monthly_payment=Decimal('500'),
              due_date=date.today() - timedelta(days=3))
        _debt(test_user, name='ok', monthly_payment=Decimal('100'),
              due_date=date.today() + timedelta(days=9))
        step2 = next(s for s in suggest_debt_payoff_strategy(test_user)['steps'] if s['step'] == 2)
        assert step2['total_minimum'] == pytest.approx(600.0)


# --------------------------------------------------------------------------
# Early payoff
# --------------------------------------------------------------------------
@pytest.mark.django_db
class TestEarlyPayoff:
    def test_months_saved(self, test_user):
        debt = _debt(test_user, total_amount=Decimal('1000'), monthly_payment=Decimal('300'))
        r = calculate_savings_from_early_payoff(debt, Decimal('200'))
        # normal ceil(1000/300)=4 ; accelerated ceil(1000/500)=2
        assert (r['normal_months'], r['accelerated_months'], r['months_saved']) == (4, 2, 2)

    def test_exact_division_has_no_extra_month(self, test_user):
        debt = _debt(test_user, total_amount=Decimal('900'), monthly_payment=Decimal('300'))
        r = calculate_savings_from_early_payoff(debt, Decimal('0'))
        assert (r['normal_months'], r['accelerated_months'], r['months_saved']) == (3, 3, 0)

    def test_none_when_no_monthly_payment(self, test_user):
        assert calculate_savings_from_early_payoff(_debt(test_user, monthly_payment=None), Decimal('5')) is None

    def test_total_extra_paid_accounts_for_partial_last_payment(self, test_user):
        debt = _debt(test_user, total_amount=Decimal('900'), monthly_payment=Decimal('300'))
        r = calculate_savings_from_early_payoff(debt, Decimal('200'))
        # accelerated payments: 500 then 400 (=900). Minimum would have been 300 + 300.
        # extra = (500-300) + (400-300) = 300   (implementation says 200*2 = 400)
        assert r['total_extra_paid'] == pytest.approx(300.0)

    def test_negative_extra_payment_rejected(self, test_user):
        debt = _debt(test_user, total_amount=Decimal('900'), monthly_payment=Decimal('300'))
        with pytest.raises(ValueError):
            calculate_savings_from_early_payoff(debt, Decimal('-300'))


# --------------------------------------------------------------------------
# Summary
# --------------------------------------------------------------------------
@pytest.mark.django_db
class TestSummary:
    def test_summary_numbers(self, test_user):
        _debt(test_user, total_amount=Decimal('1000'), remaining_amount=Decimal('400'),
              monthly_payment=Decimal('100'), due_date=date.today() + timedelta(days=9))
        _debt(test_user, total_amount=Decimal('500'), remaining_amount=Decimal('500'),
              monthly_payment=None, due_date=date.today() + timedelta(days=9))
        s = get_debt_summary(test_user)
        assert s['total_debt'] == pytest.approx(1500.0)
        assert s['total_remaining'] == pytest.approx(900.0)
        assert s['total_paid'] == pytest.approx(600.0)
        # 600 / 1500 = 40 %
        assert s['completion_percentage'] == pytest.approx(40.0)
        assert s['total_monthly_payments'] == pytest.approx(100.0)

    def test_empty_summary_no_division_by_zero(self, test_user):
        s = get_debt_summary(test_user)
        assert s['total_debt'] == 0 and s['completion_percentage'] == 0
