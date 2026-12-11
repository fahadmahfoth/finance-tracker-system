"""Audit: Goal and Budget computed properties."""
import pytest
from datetime import date
from decimal import Decimal

from freezegun import freeze_time

from core.serializers import BudgetSerializer
from core.services.currency_exchange import ExchangeRateUnavailable
from core.tests.fixtures.factories import (
    BudgetFactory, CurrencyExchangeRateFactory, ExpenseCategoryFactory,
    ExpenseEntryFactory, GoalFactory,
)


@pytest.mark.django_db
class TestGoalProgress:
    def test_half_way(self, test_user):
        g = GoalFactory(user=test_user, target_amount=Decimal('1000'), current_amount=Decimal('500'))
        assert g.progress_percentage == Decimal('50')

    def test_capped_at_100(self, test_user):
        g = GoalFactory(user=test_user, target_amount=Decimal('1000'), current_amount=Decimal('2500'))
        assert g.progress_percentage == 100

    def test_zero_target_does_not_divide_by_zero(self, test_user):
        g = GoalFactory(user=test_user, target_amount=Decimal('0'), current_amount=Decimal('10'))
        assert g.progress_percentage == 0

    def test_zero_current_is_zero(self, test_user):
        g = GoalFactory(user=test_user, target_amount=Decimal('1000'), current_amount=Decimal('0'))
        assert g.progress_percentage == 0

    def test_recurring_fraction_is_exact_enough(self, test_user):
        g = GoalFactory(user=test_user, target_amount=Decimal('3'), current_amount=Decimal('1'))
        assert abs(g.progress_percentage - Decimal('33.3333')) < Decimal('0.001')

    @freeze_time('2024-06-10')
    def test_days_remaining_future_today_and_past(self, test_user):
        future = GoalFactory(user=test_user, start_date=date(2024, 1, 1), end_date=date(2024, 6, 20))
        today = GoalFactory(user=test_user, start_date=date(2024, 1, 1), end_date=date(2024, 6, 10))
        past = GoalFactory(user=test_user, start_date=date(2024, 1, 1), end_date=date(2024, 6, 1))
        assert future.days_remaining == 10
        assert today.days_remaining == 0
        assert past.days_remaining == 0


@pytest.mark.django_db
class TestBudgetSpent:
    def _budget(self, user, **kw):
        defaults = dict(
            user=user, category=None, amount=Decimal('1000'), currency='USD',
            start_date=date(2024, 6, 1), end_date=date(2024, 6, 30),
        )
        defaults.update(kw)
        return BudgetFactory(**defaults)

    def test_sums_only_in_period_inclusive_bounds(self, test_user):
        cat = ExpenseCategoryFactory(user=test_user)
        b = self._budget(test_user)
        for d, amt in [(date(2024, 5, 31), 999), (date(2024, 6, 1), 10),
                       (date(2024, 6, 30), 20), (date(2024, 7, 1), 999)]:
            ExpenseEntryFactory(user=test_user, category=cat, amount=Decimal(amt), date=d, currency='USD')
        assert b.spent_amount == Decimal('30')

    def test_category_budget_filters_category(self, test_user):
        c1 = ExpenseCategoryFactory(user=test_user, name='a')
        c2 = ExpenseCategoryFactory(user=test_user, name='b')
        b = self._budget(test_user, category=c1)
        ExpenseEntryFactory(user=test_user, category=c1, amount=Decimal('40'), date=date(2024, 6, 5), currency='USD')
        ExpenseEntryFactory(user=test_user, category=c2, amount=Decimal('60'), date=date(2024, 6, 5), currency='USD')
        assert b.spent_amount == Decimal('40')

    def test_other_users_expenses_ignored(self, test_user):
        other_cat = ExpenseCategoryFactory()
        ExpenseEntryFactory(user=other_cat.user, category=other_cat, amount=Decimal('500'),
                            date=date(2024, 6, 5), currency='USD')
        assert self._budget(test_user).spent_amount == Decimal('0')

    def test_remaining_and_percent(self, test_user):
        cat = ExpenseCategoryFactory(user=test_user)
        b = self._budget(test_user, amount=Decimal('200'))
        ExpenseEntryFactory(user=test_user, category=cat, amount=Decimal('50'), date=date(2024, 6, 5), currency='USD')
        assert b.remaining_amount == Decimal('150')
        assert b.progress_percentage == Decimal('25')

    def test_zero_amount_budget_no_zero_division(self, test_user):
        assert self._budget(test_user, amount=Decimal('0')).progress_percentage == 0

    def test_cross_currency_expense_converted_into_budget_currency(self, test_user):
        # user base currency is USD; budget in EUR; expense in USD.
        CurrencyExchangeRateFactory(from_currency='USD', to_currency='EUR',
                                    rate=Decimal('0.90'), date=date(2024, 6, 5))
        cat = ExpenseCategoryFactory(user=test_user)
        b = self._budget(test_user, currency='EUR')
        ExpenseEntryFactory(user=test_user, category=cat, amount=Decimal('100'), date=date(2024, 6, 5), currency='USD')
        assert b.spent_amount == Decimal('90.00')

    def test_same_currency_expense_is_not_distorted_by_round_trip(self, test_user):
        d = date(2024, 6, 5)
        CurrencyExchangeRateFactory(from_currency='EUR', to_currency='USD', rate=Decimal('1.10'), date=d)
        CurrencyExchangeRateFactory(from_currency='USD', to_currency='EUR', rate=Decimal('0.90'), date=d)
        cat = ExpenseCategoryFactory(user=test_user)
        b = self._budget(test_user, currency='EUR')
        ExpenseEntryFactory(user=test_user, category=cat, amount=Decimal('100'), date=d, currency='EUR')
        assert b.spent_amount == Decimal('100')

    def test_missing_rate_does_not_break_budget_serialization(self, test_user):
        cat = ExpenseCategoryFactory(user=test_user)
        b = self._budget(test_user)
        ExpenseEntryFactory(user=test_user, category=cat, amount=Decimal('10'),
                            date=date(2024, 6, 5), currency='IQD')  # no IQD->USD rate stored
        try:
            BudgetSerializer(b).data
        except ExchangeRateUnavailable:
            pytest.fail('serializer raised ExchangeRateUnavailable')

    def test_overspent_budget_reports_over_100_percent(self, test_user):
        cat = ExpenseCategoryFactory(user=test_user)
        b = self._budget(test_user, amount=Decimal('100'))
        ExpenseEntryFactory(user=test_user, category=cat, amount=Decimal('150'), date=date(2024, 6, 5), currency='USD')
        assert b.progress_percentage == Decimal('150')

    def test_overspent_remaining_is_negative(self, test_user):
        """Characterisation: remaining goes negative (UI must handle it)."""
        cat = ExpenseCategoryFactory(user=test_user)
        b = self._budget(test_user, amount=Decimal('100'))
        ExpenseEntryFactory(user=test_user, category=cat, amount=Decimal('150'), date=date(2024, 6, 5), currency='USD')
        assert b.remaining_amount == Decimal('-50')
