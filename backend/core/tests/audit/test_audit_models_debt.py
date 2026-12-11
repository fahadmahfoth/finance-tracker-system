"""Audit: Debt / DebtPayment model logic and serializers (interest-free system)."""
import pytest
from datetime import date
from decimal import Decimal

from freezegun import freeze_time

from core.models import Debt, DebtPayment
from core.serializers import DebtSerializer, DebtPaymentSerializer
from core.tests.fixtures.factories import DebtFactory, DebtPaymentFactory


def _debt(user, total='1000', remaining=None, **kw):
    d = dict(user=user, currency='USD', total_amount=Decimal(total),
             remaining_amount=Decimal(remaining if remaining is not None else total),
             monthly_payment=Decimal('100'), start_date=date(2024, 1, 1),
             due_date=None, payment_schedule='monthly', is_active=True, end_date=None)
    d.update(kw)
    return DebtFactory(**d)


@pytest.mark.django_db
class TestDebtInterestFree:
    def test_model_and_serializer_have_no_interest_fields(self):
        names = {f.name for f in Debt._meta.get_fields()}
        assert not [n for n in names if 'interest' in n or n in ('rate', 'apr')]
        assert not [n for n in DebtSerializer.Meta.fields if 'interest' in n or n in ('rate', 'apr')]

    def test_remaining_never_grows_with_time(self, test_user):
        debt = _debt(test_user, '10000', monthly_payment=Decimal('500'))
        with freeze_time('2024-01-15'):
            DebtPayment.objects.create(debt=debt, amount=Decimal('500'), payment_date=date(2024, 1, 15))
        with freeze_time('2026-01-15'):  # two years of nothing
            debt.refresh_from_db()
            assert debt.remaining_amount == Decimal('9500.00')
            assert debt.total_paid == Decimal('500.00')
            assert debt.principal_paid == debt.total_paid

    def test_total_paid_equals_sum_of_payments_and_remaining_is_exact(self, test_user):
        debt = _debt(test_user, '1000')
        for amt in ('100.10', '200.20', '300.30'):
            DebtPayment.objects.create(debt=debt, amount=Decimal(amt), payment_date=date(2024, 2, 1))
        debt.refresh_from_db()
        assert debt.total_paid == Decimal('600.60')
        assert debt.remaining_amount == Decimal('399.40')


@pytest.mark.django_db
class TestDebtPaymentSaveDelete:
    def test_partial_payment_reduces_remaining_and_keeps_active(self, test_user):
        debt = _debt(test_user, '1000')
        DebtPayment.objects.create(debt=debt, amount=Decimal('250'), payment_date=date(2024, 2, 1))
        debt.refresh_from_db()
        assert (debt.remaining_amount, debt.is_active, debt.end_date) == (Decimal('750'), True, None)

    def test_full_payment_closes_debt(self, test_user):
        debt = _debt(test_user, '1000')
        DebtPayment.objects.create(debt=debt, amount=Decimal('1000'), payment_date=date(2024, 2, 1))
        debt.refresh_from_db()
        assert (debt.remaining_amount, debt.is_active, debt.end_date) == (Decimal('0'), False, date(2024, 2, 1))

    def test_overpayment_at_model_level_clamps_remaining_to_zero(self, test_user):
        debt = _debt(test_user, '1000')
        DebtPayment.objects.create(debt=debt, amount=Decimal('1200'), payment_date=date(2024, 2, 1))
        debt.refresh_from_db()
        assert debt.remaining_amount == Decimal('0')
        assert debt.completion_percentage == 100

    def test_delete_restores_remaining(self, test_user):
        debt = _debt(test_user, '1000')
        p1 = DebtPayment.objects.create(debt=debt, amount=Decimal('300'), payment_date=date(2024, 2, 1))
        DebtPayment.objects.create(debt=debt, amount=Decimal('200'), payment_date=date(2024, 3, 1))
        p1.delete()
        debt.refresh_from_db()
        assert debt.remaining_amount == Decimal('800')

    def test_payment_on_debt_with_prior_repayments_uses_remaining_not_total(self, test_user):
        debt = _debt(test_user, '10000', remaining='6000')
        DebtPayment.objects.create(debt=debt, amount=Decimal('500'), payment_date=date(2024, 2, 1))
        debt.refresh_from_db()
        assert debt.remaining_amount == Decimal('5500')

    def test_editing_payment_down_reactivates_debt(self, test_user):
        debt = _debt(test_user, '1000')
        p = DebtPayment.objects.create(debt=debt, amount=Decimal('1000'), payment_date=date(2024, 2, 1))
        p.amount = Decimal('400')
        p.save()
        debt.refresh_from_db()
        assert debt.remaining_amount == Decimal('600')
        assert debt.is_active is True
        assert debt.end_date is None

    def test_reassigning_payment_recomputes_old_debt(self, test_user):
        d1 = _debt(test_user, '1000')
        d2 = _debt(test_user, '1000')
        p = DebtPayment.objects.create(debt=d1, amount=Decimal('300'), payment_date=date(2024, 2, 1))
        p.debt = d2
        p.save()
        d1.refresh_from_db(); d2.refresh_from_db()
        assert d2.remaining_amount == Decimal('700')
        assert d1.remaining_amount == Decimal('1000')

    def test_planned_end_date_survives_payoff_and_undo(self, test_user):
        debt = _debt(test_user, '1000', end_date=date(2030, 1, 1))
        p = DebtPayment.objects.create(debt=debt, amount=Decimal('1000'), payment_date=date(2024, 2, 1))
        p.delete()
        debt.refresh_from_db()
        assert debt.end_date == date(2030, 1, 1)


@pytest.mark.django_db
class TestDebtProperties:
    def test_months_remaining(self, test_user):
        assert _debt(test_user, '1000', remaining='1000', monthly_payment=Decimal('300')).months_remaining == 4
        assert _debt(test_user, '1000', remaining='900', monthly_payment=Decimal('300')).months_remaining == 3
        assert _debt(test_user, '1000', remaining='0', monthly_payment=Decimal('300')).months_remaining == 0
        assert _debt(test_user, '1000', monthly_payment=None).months_remaining is None
        assert _debt(test_user, '1000', monthly_payment=Decimal('0')).months_remaining is None

    def test_completion_percentage(self, test_user):
        assert _debt(test_user, '1000', remaining='750').completion_percentage == 25
        assert _debt(test_user, '0', remaining='0').completion_percentage == 0

    @freeze_time('2024-03-15')
    def test_is_overdue_basic_rules(self, test_user):
        assert _debt(test_user, due_date=date(2024, 3, 14)).is_overdue is True
        assert _debt(test_user, due_date=date(2024, 3, 15)).is_overdue is False
        assert _debt(test_user, due_date=date(2024, 3, 14), remaining='0').is_overdue is False
        assert _debt(test_user, due_date=date(2024, 3, 14), is_active=False).is_overdue is False
        assert _debt(test_user, due_date=None).is_overdue is False

    @freeze_time('2024-03-20')
    def test_on_time_payer_is_not_overdue(self, test_user):
        debt = _debt(test_user, '10000', due_date=date(2024, 1, 15), start_date=date(2024, 1, 1))
        for m in (1, 2, 3):
            DebtPayment.objects.create(debt=debt, amount=Decimal('100'), payment_date=date(2024, m, 15))
        debt.refresh_from_db()
        assert debt.next_payment_date == date(2024, 4, 15)
        assert debt.is_overdue is False


@pytest.mark.django_db
class TestDebtNextPaymentDate:
    @freeze_time('2024-03-15')
    def test_weekly_and_biweekly_advance_past_today(self, test_user):
        w = _debt(test_user, due_date=date(2024, 1, 1), payment_schedule='weekly')
        b = _debt(test_user, due_date=date(2024, 1, 1), payment_schedule='biweekly')
        assert w.next_payment_date == date(2024, 3, 18)   # Mondays: ... Mar 11, Mar 18
        assert b.next_payment_date == date(2024, 3, 25)   # Jan 1 + 2k weeks: ... Mar 11, Mar 25

    @freeze_time('2024-03-15')
    def test_future_due_date_returned_unchanged(self, test_user):
        assert _debt(test_user, due_date=date(2024, 5, 1)).next_payment_date == date(2024, 5, 1)

    @freeze_time('2024-03-15')
    def test_no_due_date_returns_none(self, test_user):
        assert _debt(test_user, due_date=None).next_payment_date is None

    @freeze_time('2024-03-15')
    def test_monthly_day_31_does_not_drift_after_february(self, test_user):
        debt = _debt(test_user, due_date=date(2024, 1, 31), payment_schedule='monthly')
        assert debt.next_payment_date == date(2024, 3, 31)

    @freeze_time('2024-03-15')
    def test_quarterly_and_yearly_roll_forward(self, test_user):
        q = _debt(test_user, due_date=date(2023, 1, 10), payment_schedule='quarterly')
        y = _debt(test_user, due_date=date(2023, 1, 10), payment_schedule='yearly')
        assert q.next_payment_date == date(2024, 4, 10)
        assert y.next_payment_date == date(2025, 1, 10)

    @freeze_time('2024-03-15')
    def test_recurrence_falling_on_today_is_returned(self, test_user):
        debt = _debt(test_user, due_date=date(2024, 1, 15), payment_schedule='monthly')
        assert debt.next_payment_date == date(2024, 3, 15)


@pytest.mark.django_db
class TestDebtSerializers:
    def test_payment_exceeding_remaining_rejected_on_create(self, test_user):
        debt = _debt(test_user, '1000', remaining='300')
        s = DebtPaymentSerializer(data={'debt': debt.id, 'amount': '300.01', 'payment_date': '2024-02-01'})
        assert not s.is_valid()
        s = DebtPaymentSerializer(data={'debt': debt.id, 'amount': '300.00', 'payment_date': '2024-02-01'})
        assert s.is_valid(), s.errors

    def test_editing_payment_validates_against_remaining_plus_own_amount(self, test_user):
        debt = _debt(test_user, '1000')
        p = DebtPayment.objects.create(debt=debt, amount=Decimal('500'), payment_date=date(2024, 2, 1))
        s = DebtPaymentSerializer(instance=p, data={'debt': debt.id, 'amount': '700',
                                                    'payment_date': '2024-02-01'})
        assert s.is_valid(), s.errors

    def test_patch_remaining_above_total_rejected(self, test_user):
        debt = _debt(test_user, '1000')
        s = DebtSerializer(instance=debt, data={'remaining_amount': '99999'}, partial=True)
        assert not s.is_valid()

    def test_serialised_numbers_are_consistent_for_normal_debt(self, test_user):
        debt = _debt(test_user, '1000')
        DebtPayment.objects.create(debt=debt, amount=Decimal('250'), payment_date=date(2024, 2, 1))
        debt.refresh_from_db()
        data = DebtSerializer(debt).data
        assert data['total_paid'] == 250.0 == data['principal_paid']
        assert data['completion_percentage'] == 25.0
        assert data['payments_count'] == 1
        assert float(data['remaining_amount']) == 750.0

    def test_paid_and_completion_agree_for_debt_with_prior_repayments(self, test_user):
        debt = _debt(test_user, '10000', remaining='6000')
        data = DebtSerializer(debt).data
        assert data['completion_percentage'] == 40.0
        assert data['total_paid'] == 4000.0
