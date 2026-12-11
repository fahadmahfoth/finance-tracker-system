"""
Audit of the numeric (non-TensorFlow) parts of core/services/ml_learning.py:
behaviour-profile statistics, health score, recommendation thresholds, admin report.

TensorFlow/numpy are NOT required: the module guards those imports and everything here only uses
the ORM.  Time is frozen at 2026-03-15 (180-day window starts 2025-09-16).
"""
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.db.models import QuerySet
from freezegun import freeze_time

from core.models import (
    AdminReport,
    UserBehaviorProfile,
    UserRecommendation,
)
from core.services.ml_learning import (
    AdminReportGenerator,
    RecommendationEngine,
    UserBehaviorLearner,
)
from core.tests.audit.audit_analytics_helpers import (
    add_expense,
    add_income,
    make_category,
    make_source,
    seed_rates,
)
from core.tests.fixtures.factories import (
    BudgetFactory,
    GoalFactory,
    UserFactory,
    UserProfileFactory,
    UserPreferencesFactory,
)

pytestmark = pytest.mark.django_db
TODAY = date(2026, 3, 15)

_real_select_related = QuerySet.select_related


@pytest.fixture
def drop_currency_select_related():
    """ml_learning calls .select_related('currency') but ``currency`` is a CharField, not a
    relation (BUG-22).  Strip that one argument so the *rest* of the arithmetic can be audited."""
    def patched(self, *fields):
        kept = [f for f in fields if f != 'currency']
        return _real_select_related(self, *kept) if kept else _real_select_related(self)
    with mock.patch.object(QuerySet, 'select_related', patched):
        yield


def _learner(user):
    return UserBehaviorLearner(user)


# --------------------------------------------------------------------------- #
@freeze_time('2026-03-15 12:00:00')
class TestProfileLearningIsReachable:
    def test_learn_all_populates_profile(self, test_user):
        add_income(test_user, 1000, TODAY - timedelta(days=10))
        add_expense(test_user, 400, TODAY - timedelta(days=9))
        learner = _learner(test_user)
        learner.learn_all()
        profile = UserBehaviorProfile.objects.get(user=test_user)
        assert profile.avg_monthly_income == Decimal('166.67')


# --------------------------------------------------------------------------- #
@freeze_time('2026-03-15 12:00:00')
@pytest.mark.usefixtures('drop_currency_select_related')
class TestBehaviourProfileStats:
    def test_category_and_source_shares_sum_to_100(self, test_user):
        food, rent, misc = (make_category(test_user, n) for n in ('Food', 'Rent', 'Misc'))
        add_expense(test_user, 600, TODAY - timedelta(days=5), category=food)
        add_expense(test_user, 300, TODAY - timedelta(days=6), category=rent)
        add_expense(test_user, 100, TODAY - timedelta(days=7), category=misc)
        add_income(test_user, 900, TODAY - timedelta(days=8), source=make_source(test_user, 'Job'))
        add_income(test_user, 100, TODAY - timedelta(days=9), source=make_source(test_user, 'Side'))
        learner = _learner(test_user)
        learner.learn_from_financial_data()
        p = learner.profile
        # expenses total 1000 -> 60 / 30 / 10 %
        assert [(c['category'], c['percentage']) for c in p.top_expense_categories] == [
            ('Food', pytest.approx(60.0)), ('Rent', pytest.approx(30.0)), ('Misc', pytest.approx(10.0))]
        assert sum(c['percentage'] for c in p.top_expense_categories) == pytest.approx(100.0)
        # income total 1000 -> 90 / 10 %
        assert [s['percentage'] for s in p.top_income_sources] == pytest.approx([90.0, 10.0])
        assert p.avg_monthly_expense == pytest.approx(Decimal('1000') / 6)   # 1000 / 6 months (unrounded until saved)

    def test_shares_use_converted_amounts(self, test_user):
        seed_rates()
        a, b = make_category(test_user, 'A'), make_category(test_user, 'B')
        add_expense(test_user, 100, TODAY - timedelta(days=5), category=a)                  # 100 USD
        add_expense(test_user, 400, TODAY - timedelta(days=6), category=b, currency='SAR')  # 100 USD
        learner = _learner(test_user)
        learner.learn_from_financial_data()
        assert [c['percentage'] for c in learner.profile.top_expense_categories] == pytest.approx(
            [50.0, 50.0])

    def test_income_and_expense_averages_use_the_same_divisor(self, test_user):
        add_income(test_user, 2000, TODAY - timedelta(days=10))
        add_expense(test_user, 600, TODAY - timedelta(days=9))
        learner = _learner(test_user)
        learner.learn_from_financial_data()
        # consistent divisor (either 6 or 1): (2000 - 600) / 2000 = 70 %
        # actual: income avg 2000/1 = 2000 ; expense avg 600/6 = 100 ; rate = 95 %
        assert float(learner.profile.saving_rate) == pytest.approx(70.0)

    def test_data_points_count_is_not_cumulative_across_runs(self, test_user):
        add_income(test_user, 100, TODAY - timedelta(days=3))
        add_expense(test_user, 10, TODAY - timedelta(days=2))
        add_expense(test_user, 20, TODAY - timedelta(days=1))
        learner = _learner(test_user)
        learner.learn_from_financial_data()
        learner.learn_from_financial_data()
        assert learner.profile.data_points_count == 3   # actual: 6

    def test_goal_completion_rate(self, test_user):
        GoalFactory(user=test_user, status='achieved')
        GoalFactory(user=test_user, status='active')
        GoalFactory(user=test_user, status='failed')
        GoalFactory(user=test_user, status='achieved')
        learner = _learner(test_user)
        learner.learn_from_goals()
        assert learner.profile.goal_completion_rate == Decimal('50.00')   # 2 of 4

    def test_budget_adherence_is_100_when_within_budget(self, test_user):
        category = make_category(test_user, 'Food')
        add_expense(test_user, 80, TODAY - timedelta(days=3), category=category)
        BudgetFactory(user=test_user, category=category, amount=Decimal('100'), currency='USD',
                      start_date=date(2026, 3, 1), end_date=date(2026, 3, 31), is_active=True)
        learner = _learner(test_user)
        learner.learn_from_budgets()
        assert learner.profile.budget_adherence_rate == Decimal('100.00')   # actual: 20.00


# --------------------------------------------------------------------------- #
@freeze_time('2026-03-15 12:00:00')
class TestFinancialHealth:
    def _profile(self, user, **kw):
        learner = _learner(user)
        for k, v in kw.items():
            setattr(learner.profile, k, v)
        learner.profile.save()
        return learner

    def test_good_profile_scores_100_and_low_risk(self, test_user):
        learner = self._profile(test_user, avg_monthly_income=Decimal('1000'),
                                avg_monthly_expense=Decimal('600'), goal_completion_rate=Decimal('50'),
                                budget_adherence_rate=Decimal('50'), saving_rate=Decimal('40'))
        learner.calculate_financial_health()
        # 50 base + 20 (expense ratio 0.6 < 0.7) + 10 (50*0.2) + 5 (50*0.1) + 15 (rate >= 20) = 100
        assert learner.profile.financial_health_score == 100
        assert learner.profile.risk_level == 'low'

    def test_overspending_profile_is_high_risk(self, test_user):
        learner = self._profile(test_user, avg_monthly_income=Decimal('1000'),
                                avg_monthly_expense=Decimal('1200'), saving_rate=Decimal('-20'))
        learner.calculate_financial_health()
        # 50 - 30 (ratio 1.2 > 1) - 20 (rate < 0) = 0
        assert learner.profile.financial_health_score == 5
        assert learner.profile.risk_level == 'high'


# --------------------------------------------------------------------------- #
@freeze_time('2026-03-15 12:00:00')
class TestRecommendations:
    def _engine(self, user, **profile_kw):
        profile, _ = UserBehaviorProfile.objects.get_or_create(user=user)
        for k, v in profile_kw.items():
            setattr(profile, k, v)
        profile.save()
        return RecommendationEngine(user)

    def test_low_saving_rate_tip_between_0_and_10_percent(self, test_user):
        engine = self._engine(test_user, avg_monthly_income=Decimal('1000'), saving_rate=Decimal('5'))
        recs = engine.generate_saving_recommendations()
        assert [r['priority'] for r in recs] == ['medium']
        assert '5.0%' in recs[0]['message']

    def test_healthy_saving_rate_has_no_recommendation(self, test_user):
        engine = self._engine(test_user, avg_monthly_income=Decimal('1000'), saving_rate=Decimal('25'))
        assert engine.generate_saving_recommendations() == []

    def test_negative_saving_rate_triggers_urgent_warning(self, test_user):
        engine = self._engine(test_user, avg_monthly_income=Decimal('1000'), saving_rate=Decimal('-20'))
        recs = engine.generate_saving_recommendations()
        assert recs[0]['priority'] == 'urgent'   # actual: 'medium'

    def test_top_category_threshold_is_strictly_above_40_percent(self, test_user):
        engine = self._engine(test_user, top_expense_categories=[
            {'category': 'Food', 'amount': 400.0, 'percentage': 40.0}])
        assert engine.generate_budget_recommendations() == []
        engine = self._engine(test_user, top_expense_categories=[
            {'category': 'Food', 'amount': 410.0, 'percentage': 41.0}])
        recs = engine.generate_budget_recommendations()
        assert len(recs) == 1 and '41.0%' in recs[0]['message']

    def test_overspent_budget_is_high_priority_and_reports_real_percentage(self, test_user):
        category = make_category(test_user, 'Food')
        add_expense(test_user, 150, TODAY - timedelta(days=3), category=category)
        BudgetFactory(user=test_user, category=category, amount=Decimal('100'), currency='USD',
                      start_date=date(2026, 3, 1), end_date=date(2026, 3, 31), is_active=True)
        engine = self._engine(test_user)
        rec = engine.generate_budget_recommendations()[0]
        assert rec['priority'] == 'high'                 # actual: 'medium'
        assert '150.0%' in rec['message']                # actual: '100.0%'

    def test_budget_nearly_exhausted_message_reports_remaining(self, test_user):
        category = make_category(test_user, 'Food')
        add_expense(test_user, 95, TODAY - timedelta(days=3), category=category)
        BudgetFactory(user=test_user, category=category, amount=Decimal('100'), currency='USD',
                      start_date=date(2026, 3, 1), end_date=date(2026, 3, 31), is_active=True)
        rec = self._engine(test_user).generate_budget_recommendations()[0]
        assert rec['priority'] == 'medium'
        assert '95.0%' in rec['message'] and '5.00 USD' in rec['message']   # 100 - 95

    def test_goal_behind_schedule_reports_required_daily_amount(self, test_user):
        GoalFactory(user=test_user, status='active', target_amount=Decimal('1000'),
                    current_amount=Decimal('250'), start_date=TODAY - timedelta(days=50),
                    end_date=TODAY + timedelta(days=10))
        recs = self._engine(test_user).generate_goal_recommendations()
        # progress 25 % < 50 % and 10 < 30 days left -> (1000 - 250) / 10 = 75.00 per day
        assert recs[0]['priority'] == 'high'
        assert '75.00' in recs[0]['message'] and '25.0%' in recs[0]['message']

    def test_recommendations_are_not_duplicated_while_unread(self, test_user):
        engine = self._engine(test_user, avg_monthly_income=Decimal('1000'), saving_rate=Decimal('5'))
        engine.generate_all_recommendations()
        n = UserRecommendation.objects.filter(user=test_user).count()
        engine.generate_all_recommendations()
        assert UserRecommendation.objects.filter(user=test_user).count() == n


# --------------------------------------------------------------------------- #
@freeze_time('2026-03-15 12:00:00')
class TestAdminReport:
    def test_platform_totals_are_converted_to_one_currency(self, test_user):
        seed_rates()
        add_income(test_user, 100, TODAY - timedelta(days=2))                       # 100 USD
        add_income(test_user, 100, TODAY - timedelta(days=3), currency='EUR')       # 110 USD
        data = AdminReportGenerator().generate_user_behavior_report(period_days=30)
        assert data['key_metrics']['total_income'] == pytest.approx(210.0)   # actual: 200.0

    def test_activity_rate_and_goal_counts(self, test_user):
        from core.tests.fixtures.factories import ActivityLogFactory
        UserFactory()   # second active user without activity
        ActivityLogFactory(user=test_user)
        GoalFactory(user=test_user, status='achieved')
        GoalFactory(user=test_user, status='active')
        m = AdminReportGenerator().generate_user_behavior_report()['key_metrics']
        assert m['total_users'] == 2 and m['active_users'] == 1
        assert m['activity_rate'] == pytest.approx(50.0)
        assert (m['total_goals'], m['achieved_goals'], m['active_goals']) == (2, 1, 1)

    def test_one_report_per_run_regardless_of_owner_count(self, test_user):
        from core.tasks import generate_admin_reports
        for _ in range(2):
            owner = UserFactory()
            UserProfileFactory(user=owner, role='owner')
        generate_admin_reports()
        assert AdminReport.objects.count() == 1   # actual: 2
