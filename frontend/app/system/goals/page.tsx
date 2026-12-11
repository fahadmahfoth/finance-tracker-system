'use client';

import { useEffect, useState, useMemo, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { goalsAPI, loadAllPages } from '@/lib/api';
import GoalCard from '@/components/GoalCard';
import FilterBar from '@/components/FilterBar';
import Loading, { SkeletonPage, SkeletonCard } from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { useToast } from '@/components/Toast';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { validateGoalDates, validateRequired, validateNumber } from '@/lib/validation';
import Modal from '@/components/Modal';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePreferences } from '@/contexts/PreferencesContext';
import { formatNumber as formatNumberUtil, formatAmount, groupByCurrency } from '@/lib/format';
import { Icon } from '@/components/Icon';

export default function GoalsPage() {
  const router = useRouter();
  const { showToast } = useToast();
  const { t } = useLanguage();
  const { preferences } = usePreferences();
  const [goals, setGoals] = useState<any[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [editingGoal, setEditingGoal] = useState<any>(null);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    target_amount: '',
    current_amount: '0',
    start_date: '',
    end_date: '',
    category: 'saving',
    status: 'active',
  });
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});
  
  // Filter states
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [startDateAfter, setStartDateAfter] = useState('');
  const [startDateBefore, setStartDateBefore] = useState('');
  const [minTarget, setMinTarget] = useState<number | undefined>();
  const [maxTarget, setMaxTarget] = useState<number | undefined>();

  const { execute: loadGoals, loading } = useApi({ showErrorToast: true });
  const { execute: createGoal, loading: creating } = useApi({ 
    showErrorToast: true, 
    showSuccessToast: true, 
    successMessage: t('messages.success.created')
  });
  const { execute: updateGoal, loading: updating } = useApi({ 
    showErrorToast: true, 
    showSuccessToast: true, 
    successMessage: t('messages.success.updated')
  });
  const { execute: deleteGoal, loading: deleting } = useApi({ 
    showErrorToast: true, 
    showSuccessToast: true, 
    successMessage: t('messages.success.deleted')
  });

  useEffect(() => {
    loadGoalsData();
  }, [searchTerm, statusFilter, categoryFilter, startDateAfter, startDateBefore, minTarget, maxTarget]);

  const loadGoalsData = async () => {
    const params: any = {};
    if (searchTerm) params.search = searchTerm;
    if (statusFilter) params.status = statusFilter;
    if (categoryFilter) params.category = categoryFilter;
    if (startDateAfter) params.start_date_after = startDateAfter;
    if (startDateBefore) params.start_date_before = startDateBefore;
    if (minTarget !== undefined) params.min_target = minTarget;
    if (maxTarget !== undefined) params.max_target = maxTarget;

    try {
      const data = await loadGoals(async () => ({ data: await loadAllPages<any>((page) => goalsAPI.list({ ...params, page })) }));
      if (data) {
        setGoals(Array.isArray(data) ? data : (data.results || []));
      }
    } catch (error) {
      console.error('Error loading goals:', error);
    }
  };

  const validateForm = (): boolean => {
    const errors: Record<string, string> = {};
    
    const titleError = validateRequired(formData.title, 'Title');
    if (titleError) errors.title = titleError.message;
    
    const targetError = validateNumber(formData.target_amount, 'Target Amount', 0.01);
    if (targetError) errors.target_amount = targetError.message;
    
    const currentError = validateNumber(formData.current_amount, 'Current Amount', 0);
    if (currentError) errors.current_amount = currentError.message;
    
    const dateError = validateGoalDates(formData.start_date, formData.end_date);
    if (dateError) errors[dateError.field] = dateError.message;
    
    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!validateForm()) {
      return;
    }
    
    try {
      const goalData = {
        ...formData,
        target_amount: parseFloat(formData.target_amount),
        current_amount: parseFloat(formData.current_amount),
      };
      
      if (editingGoal) {
        await updateGoal(() => goalsAPI.update(editingGoal.id, goalData));
      } else {
        await createGoal(() => goalsAPI.create(goalData));
      }
      
      resetForm();
      loadGoalsData();
    } catch (error) {
      console.error('Error saving goal:', error);
    }
  };

  const handleEdit = (goal: any) => {
    setEditingGoal(goal);
    setFormData({
      title: goal.title || '',
      description: goal.description || '',
      target_amount: goal.target_amount?.toString() || '',
      current_amount: goal.current_amount?.toString() || '0',
      start_date: goal.start_date || '',
      end_date: goal.end_date || '',
      category: goal.category || 'saving',
      status: goal.status || 'active',
    });
    setShowModal(true);
  };

  const handleDelete = async (id: number) => {
    if (!confirm(t('goals.delete_confirm'))) {
      return;
    }
    
    try {
      await deleteGoal(() => goalsAPI.delete(id));
      loadGoalsData();
    } catch (error) {
      console.error('Error deleting goal:', error);
    }
  };

  const resetForm = () => {
    setFormData({
      title: '',
      description: '',
      target_amount: '',
      current_amount: '0',
      start_date: '',
      end_date: '',
      category: 'saving',
      status: 'active',
    });
    setFormErrors({});
    setEditingGoal(null);
    setShowModal(false);
  };

  const resetFilters = () => {
    setSearchTerm('');
    setStatusFilter('');
    setCategoryFilter('');
    setStartDateAfter('');
    setStartDateBefore('');
    setMinTarget(undefined);
    setMaxTarget(undefined);
  };

  const filteredGoals = useMemo(() => {
    return goals;
  }, [goals]);

  const formatNumber = useCallback(
    (value: number | string) =>
      formatNumberUtil(value, { minimumFractionDigits: 0, maximumFractionDigits: 0 }),
    []
  );

  const summaryStats = useMemo(() => {
    const totalGoals = filteredGoals.length;
    const activeGoals = filteredGoals.filter((goal: any) => (goal.status ?? '').toLowerCase() === 'active');
    const achievedGoals = filteredGoals.filter((goal: any) => (goal.status ?? '').toLowerCase() === 'achieved');
    const failedGoals = filteredGoals.filter((goal: any) => (goal.status ?? '').toLowerCase() === 'failed');

    // Group by currency so we never sum target/current amounts across different currencies.
    const targetByCurrency = groupByCurrency(filteredGoals, 'target_amount', { preferredCurrency: preferences.currency });
    const currentByCurrency = groupByCurrency(filteredGoals, 'current_amount', { preferredCurrency: preferences.currency });
    // Exposed totals are the preferred-currency bucket only (currency-consistent).
    const totalTarget = targetByCurrency.preferred.total;
    const totalCurrent = currentByCurrency.preferred.total;
    const weightedProgress = targetByCurrency.currencies.length === 1 && totalTarget > 0
      ? (totalCurrent / totalTarget) * 100
      : null;
    const averageProgress = totalGoals
      ? filteredGoals.reduce((sum, goal: any) => sum + Number(goal.progress_percentage ?? 0), 0) / totalGoals
      : 0;

    const categoryMap = filteredGoals.reduce<Record<string, { count: number; total: number }>>((acc, goal: any) => {
      const key = (goal.category ?? 'other').toLowerCase();
      if (!acc[key]) {
        acc[key] = { count: 0, total: 0 };
      }
      acc[key].count += 1;
      if (goal.currency === preferences.currency) acc[key].total += Number(goal.target_amount ?? 0);
      return acc;
    }, {});

    const timeline = [...filteredGoals]
      .filter((goal) => goal.end_date)
      .sort((a, b) => new Date(a.end_date).getTime() - new Date(b.end_date).getTime());

    return {
      totalGoals,
      activeGoals,
      achievedGoals,
      failedGoals,
      totalTarget,
      totalCurrent,
      targetByCurrency,
      averageProgress,
      weightedProgress,
      categoryMap,
      timeline,
    };
  }, [filteredGoals, preferences.currency]);

  const quickActions = useMemo(
    () => [
      {
        title: t('goals.quick_actions.add_goal'),
        description: t('goals.quick_actions.add_goal_hint'),
        action: () => {
          resetForm();
          setShowModal(true);
        },
        accent: 'from-blue-600 to-indigo-600',
        icon: 'add',
      },
      {
        title: t('goals.quick_actions.view_analytics'),
        description: t('goals.quick_actions.view_analytics_hint'),
        action: () => router.push('/analytics'),
        accent: 'from-purple-500 to-pink-500',
        icon: 'analytics',
      },
      {
        title: t('goals.quick_actions.manage_budget'),
        description: t('goals.quick_actions.manage_budget_hint'),
        action: () => router.push('/budget'),
        accent: 'from-emerald-500 to-teal-500',
        icon: 'budget',
      },
      {
        title: t('goals.quick_actions.generate_report'),
        description: t('goals.quick_actions.generate_report_hint'),
        action: () => router.push('/reports'),
        accent: 'from-amber-500 to-orange-500',
        icon: 'reports',
      },
    ],
    [router, t]
  );

  if (loading && goals.length === 0) {
    return (
      <div className="container mx-auto px-4 py-8 max-w-7xl">
        <h1 className="text-4xl font-bold text-gray-900 mb-8">{t('goals.title')}</h1>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      </div>
    );
  }

  return (
    <ErrorBoundary>
      <div className="mx-auto max-w-7xl px-4 py-10 space-y-10">
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-emerald-900 via-slate-900 to-blue-900 p-8 text-white shadow-2xl">
          <div className="absolute inset-0 opacity-50" style={{ backgroundImage: 'radial-gradient(circle at top left, rgba(52,211,153,0.35), transparent 40%), radial-gradient(circle at bottom right, rgba(76,29,149,0.35), transparent 45%)' }} />
          <div className="relative z-10 grid gap-8 lg:grid-cols-[2fr_1fr]">
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-emerald-100">
                {t('goals.hero_badge')}
              </div>
              <div className="space-y-3">
                <h1 className="text-4xl font-black leading-tight text-white lg:text-5xl">
                  {t('goals.hero_title', { count: summaryStats.totalGoals })}
                </h1>
                <p className="max-w-2xl text-sm text-emerald-100 lg:text-base">
                  {t('goals.hero_subtitle')}
                </p>
              </div>
              {summaryStats.targetByCurrency.hasMultipleCurrencies && (
                <div className="rounded-2xl bg-amber-500/20 border border-amber-400/30 p-4 backdrop-blur">
                  <p className="flex items-center gap-1 text-xs font-semibold text-amber-100">
                    <Icon name="warning" className="h-3.5 w-3.5" /> {t('budget.multiple_currencies_warning')}
                  </p>
                  <p className="mt-1 text-xs text-amber-200">
                    {t('budget.multiple_currencies_hint', {
                      count: summaryStats.targetByCurrency.preferred.count,
                      total: summaryStats.totalGoals,
                      currency: summaryStats.targetByCurrency.preferred.currency,
                    })}
                  </p>
                  <div className="mt-3 space-y-2">
                    {summaryStats.targetByCurrency.buckets.map((bucket) => (
                      <div
                        key={bucket.currency}
                        className="flex items-center justify-between rounded-xl bg-white/10 px-3 py-2 text-xs text-white/90"
                      >
                        <span className="font-semibold">{bucket.currency}</span>
                        <span>{formatAmount(bucket.total, bucket.currency)} ({bucket.count})</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-emerald-200">
                    {t('goals.metric_active')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">
                    {summaryStats.activeGoals.length}
                    <span className="ml-2 text-sm font-normal text-emerald-100">
                      / {summaryStats.totalGoals}
                    </span>
                  </p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-emerald-200">
                    {t('goals.metric_achieved')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">{summaryStats.achievedGoals.length}</p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-emerald-200">
                    {t('goals.metric_avg_progress')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">{summaryStats.averageProgress.toFixed(0)}%</p>
                  <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-white/20">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-emerald-300 to-cyan-200"
                      style={{ width: `${Math.min(100, Math.max(0, summaryStats.averageProgress))}%` }}
                    />
                  </div>
                </div>
              </div>
          <button
            onClick={() => {
              resetForm();
              setShowModal(true);
            }}
                className="inline-flex items-center gap-3 rounded-2xl bg-white px-5 py-3 font-semibold text-slate-900 shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
              >
                <Icon name="add" className="h-5 w-5" />
                {t('goals.add_goal')}
              </button>
            </div>
            <div className="grid gap-4">
              <div className="rounded-2xl bg-white/10 p-5 backdrop-blur">
                <p className="text-xs font-semibold uppercase tracking-wider text-emerald-200">
                  {t('goals.metric_total_target')}
                </p>
                <p className="mt-2 text-2xl font-bold text-white">
                  {formatNumber(summaryStats.totalTarget)}
                </p>
                <p className="mt-2 text-xs text-emerald-100">
                  {t('goals.metric_current_value', { value: formatNumber(summaryStats.totalCurrent) })}{summaryStats.weightedProgress !== null && <> · {summaryStats.weightedProgress.toFixed(1)}%</>}
                </p>
              </div>
              <div className="rounded-2xl bg-white/10 p-5 backdrop-blur">
                <p className="text-xs font-semibold uppercase tracking-wider text-emerald-200">
                  {t('goals.metric_failed')}
                </p>
                <p className="mt-2 text-2xl font-bold text-white">{summaryStats.failedGoals.length}</p>
                <p className="mt-2 text-xs text-emerald-100">
                  {t('goals.metric_failed_hint')}
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="grid gap-6 xl:grid-cols-[minmax(0,2.1fr)_minmax(0,1fr)]">
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {Object.entries(summaryStats.categoryMap).map(([key, value]) => (
                <div key={key} className="rounded-2xl border border-gray-100 bg-white p-5 shadow-lg">
                  <p className="text-xs font-semibold uppercase tracking-widest text-gray-400">
                    {t(`goals.category.${key}`)}
                  </p>
                  <p className="mt-2 text-2xl font-bold text-gray-900">{value.count}</p>
                  <p className="mt-1 text-xs text-gray-500">
                    {t('goals.category_target_sum', { amount: formatNumber(value.total) })}
                  </p>
                </div>
              ))}
            </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">{t('goals.quick_actions_title')}</h2>
                  <p className="text-sm text-gray-500">{t('goals.quick_actions_subtitle')}</p>
                </div>
              </div>
              <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {quickActions.map((action) => (
                  <button
                    key={action.title}
                    onClick={action.action}
                    className={`group relative overflow-hidden rounded-2xl bg-gradient-to-br ${action.accent} p-4 text-left text-white shadow-lg transition hover:scale-[1.01]`}
                  >
                    <div className="relative z-10 space-y-2">
                      <Icon name={action.icon} className="h-7 w-7" />
                      <p className="text-sm font-semibold leading-tight">{action.title}</p>
                      <p className="text-xs text-white/80">{action.description}</p>
                    </div>
                    <div className="absolute inset-0 opacity-0 transition group-hover:opacity-20" style={{ backgroundImage: 'radial-gradient(circle at top right, white, transparent 55%)' }} />
                  </button>
                ))}
              </div>
            </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">{t('goals.timeline_title')}</h2>
                  <p className="text-sm text-gray-500">{t('goals.timeline_subtitle')}</p>
                </div>
                <button
                  onClick={resetFilters}
                  className="inline-flex items-center gap-2 rounded-full bg-gray-100 px-4 py-2 text-xs font-semibold uppercase tracking-widest text-gray-600 transition hover:bg-gray-200"
                >
                  {t('common.reset')}
          </button>
              </div>
              <div className="mt-6 space-y-3">
                {summaryStats.timeline.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-6 text-center text-sm text-gray-500">
                    {t('goals.timeline_empty')}
                  </p>
                ) : (
                  summaryStats.timeline.slice(0, 6).map((goal: any) => {
                    const progress = Number(goal.progress_percentage ?? 0);
                    return (
                      <div key={goal.id} className="flex flex-col gap-2 rounded-2xl border border-gray-100 bg-gray-50/80 p-4">
                        <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
                          <div>
                            <p className="text-sm font-semibold text-gray-800">{goal.title}</p>
                            <p className="text-xs text-gray-500">
                              {t('goals.timeline_due', { date: goal.end_date || t('common.not_available') })}
                            </p>
                          </div>
                          <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-gray-600">
                            {progress.toFixed(0)}%
                          </span>
                        </div>
                        <div className="h-2 w-full overflow-hidden rounded-full bg-white">
                          <div
                            className={`h-full rounded-full ${
                              progress >= 100 ? 'bg-emerald-500' : progress >= 75 ? 'bg-blue-500' : progress >= 50 ? 'bg-amber-500' : 'bg-rose-500'
                            }`}
                            style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
                          />
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
        </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
        <FilterBar
          filters={{
            search: {
                    placeholder: t('goals.search_placeholder'),
              value: searchTerm,
              onChange: setSearchTerm,
            },
            select: [
              {
                name: 'status',
                      label: t('common.status'),
                options: [
                        { value: '', label: t('common.filter') },
                        { value: 'active', label: t('goals.status.active') },
                        { value: 'achieved', label: t('goals.status.achieved') },
                        { value: 'failed', label: t('goals.status.failed') },
                ],
                value: statusFilter,
                onChange: setStatusFilter,
              },
              {
                name: 'category',
                      label: t('goals.category'),
                options: [
                        { value: '', label: t('common.filter') },
                        { value: 'saving', label: t('goals.category.saving') },
                        { value: 'income', label: t('goals.category.income') },
                        { value: 'expense_reduction', label: t('goals.category.expense_reduction') },
                ],
                value: categoryFilter,
                onChange: setCategoryFilter,
              },
            ],
            dateRange: {
              startDate: startDateAfter,
              endDate: startDateBefore,
              onStartDateChange: setStartDateAfter,
              onEndDateChange: setStartDateBefore,
            },
            numberRange: [
              {
                name: 'target',
                      label: t('goals.target_amount'),
                min: 0,
                max: 1000000,
                value: { min: minTarget, max: maxTarget },
                onChange: (value) => {
                  setMinTarget(value.min);
                  setMaxTarget(value.max);
                },
              },
            ],
          }}
          onReset={resetFilters}
        />

        {filteredGoals.length === 0 ? (
                <div className="mt-8 rounded-2xl border border-dashed border-gray-200 bg-gray-50/80 p-12 text-center">
                  <Icon name="success" className="mx-auto mb-4 h-16 w-16 text-gray-300" />
                  <p className="text-lg font-medium text-gray-500">
                    {goals.length === 0 ? t('goals.no_goals') : t('goals.no_match')}
            </p>
            {goals.length === 0 && (
              <button
                onClick={() => {
                  resetForm();
                  setShowModal(true);
                }}
                      className="mt-6 inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
              >
                      {t('goals.create_first')}
              </button>
            )}
          </div>
        ) : (
                <div className="mt-8 grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-12">
                  {filteredGoals.map((goal: any) => {
                    const progress = Number(goal.progress_percentage ?? 0);
                    const status = (goal.status ?? '').toLowerCase();
                    const statusClass =
                      status === 'achieved'
                        ? 'bg-emerald-100 text-emerald-700'
                        : status === 'failed'
                        ? 'bg-rose-100 text-rose-700'
                        : 'bg-blue-100 text-blue-700';
                    const spanClass = filteredGoals.length > 4 ? 'xl:col-span-4' : filteredGoals.length > 2 ? 'xl:col-span-6' : 'xl:col-span-4';

                    return (
                      <div key={goal.id} className={`group relative ${spanClass}`}>
                        <div className="rounded-3xl border border-gray-100 bg-white p-5 shadow-lg transition hover:-translate-y-1 hover:shadow-xl">
                          <div className="flex items-start justify-between gap-3">
                            <div className="space-y-2">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold ${statusClass}`}>
                                  {t(`goals.status.${status}`)}
                                </span>
                                <span className="inline-flex items-center gap-1 rounded-full bg-gray-100 px-3 py-1 text-[11px] font-semibold text-gray-600">
                                  <Icon name="goals" className="h-3.5 w-3.5" />
                                  {t(`goals.category.${(goal.category ?? 'saving').toLowerCase()}`)}
                                </span>
                              </div>
                              <h3 className="text-lg font-semibold text-gray-900">{goal.title}</h3>
                              {goal.description && (
                                <p className="text-sm text-gray-500 line-clamp-2">{goal.description}</p>
                              )}
                            </div>
                            <div className="flex flex-col items-end gap-2 opacity-0 transition group-hover:opacity-100">
                  <button
                    onClick={() => handleEdit(goal)}
                                className="flex items-center gap-2 rounded-xl bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-600 transition hover:bg-blue-100"
                  >
                                <Icon name="edit" className="h-4 w-4" /> {t('common.edit')}
                  </button>
                  <button
                    onClick={() => handleDelete(goal.id)}
                                className="flex items-center gap-2 rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-600 transition hover:bg-rose-100"
                  >
                                <Icon name="delete" className="h-4 w-4" /> {t('common.delete')}
                  </button>
                            </div>
                          </div>
                          <div className="mt-6 space-y-3">
                            <div className="flex items-center justify-between text-xs text-gray-500">
                              <span>{t('goals.current_amount')}</span>
                              <span>{formatNumber(goal.current_amount ?? 0)} / {formatNumber(goal.target_amount ?? 0)}</span>
                            </div>
                            <div className="h-2.5 w-full overflow-hidden rounded-full bg-gray-100">
                              <div
                                className={`h-full rounded-full ${
                                  progress >= 100 ? 'bg-emerald-500' : progress >= 75 ? 'bg-blue-500' : progress >= 50 ? 'bg-amber-500' : 'bg-rose-500'
                                }`}
                                style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
                              />
                            </div>
                            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-gray-500">
                              <span>{t('goals.start_date')}: {goal.start_date || t('common.not_available')}</span>
                              <span>{t('goals.end_date')}: {goal.end_date || t('common.not_available')}</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          <aside className="space-y-6">
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h2 className="text-lg font-semibold text-gray-900">
                {t('goals.achievements_title')}
              </h2>
              <div className="mt-4 space-y-3">
                {summaryStats.achievedGoals.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-4 text-sm text-gray-500">
                    {t('goals.achievements_empty')}
                  </p>
                ) : (
                  summaryStats.achievedGoals.slice(0, 4).map((goal: any) => (
                    <div key={goal.id} className="rounded-2xl bg-emerald-50/80 p-4 text-sm text-emerald-700">
                      <p className="font-semibold">{goal.title}</p>
                      <p className="mt-1 text-xs text-emerald-600">
                        {t('goals.achievement_progress', {
                          amount: formatNumber(goal.target_amount ?? 0),
                        })}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h2 className="text-lg font-semibold text-gray-900">
                {t('goals.focus_points_title')}
              </h2>
              <div className="mt-4 space-y-3">
                {summaryStats.failedGoals.length === 0 && summaryStats.activeGoals.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-4 text-sm text-gray-500">
                    {t('goals.focus_points_empty')}
                  </p>
                ) : (
                  <>
                    {summaryStats.failedGoals.slice(0, 2).map((goal: any) => (
                      <div key={goal.id} className="rounded-2xl bg-rose-50/90 p-4 text-sm text-rose-700">
                        <p className="font-semibold">{goal.title}</p>
                        <p className="mt-1 text-xs text-rose-600">
                          {t('goals.focus_failed_hint')}
                        </p>
              </div>
            ))}
                    {summaryStats.activeGoals.slice(0, 2).map((goal: any) => (
                      <div key={goal.id} className="rounded-2xl bg-amber-50/90 p-4 text-sm text-amber-700">
                        <p className="font-semibold">{goal.title}</p>
                        <p className="mt-1 text-xs text-amber-600">
                          {t('goals.focus_active_hint', {
                            progress: Number(goal.progress_percentage ?? 0).toFixed(0),
                          })}
                        </p>
          </div>
                    ))}
                  </>
        )}
              </div>
            </div>
          </aside>
        </section>

        <Modal
          isOpen={showModal}
          onClose={resetForm}
          title={editingGoal ? t('goals.edit_goal') : t('goals.add_new_goal')}
          size="lg"
        >
          <form onSubmit={handleSubmit} className="space-y-6">
                <div>
                  <label className="block mb-2 font-medium text-gray-700">{t('goals.title_label')} *</label>
                  <input
                    type="text"
                    value={formData.title}
                    onChange={(e) => {
                      setFormData({ ...formData, title: e.target.value });
                      if (formErrors.title) setFormErrors({ ...formErrors, title: '' });
                    }}
                    className={`w-full border-2 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 transition-all bg-white text-gray-900 ${
                      formErrors.title 
                        ? 'border-red-400 focus:ring-red-400 focus:border-red-500' 
                        : 'border-gray-300 focus:ring-blue-500 focus:border-blue-500'
                    }`}
                    required
                  />
                  {formErrors.title && (
                    <p className="text-red-600 text-sm mt-1.5 flex items-center gap-1">
                      <Icon name="warning" className="h-4 w-4" /> {formErrors.title}
                    </p>
                  )}
                </div>
                
                <div>
                  <label className="block mb-2 font-medium text-gray-700">{t('common.description')}</label>
                  <textarea
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all resize-none bg-white text-gray-900"
                    rows={3}
                    placeholder="Add a description for your goal..."
                  />
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block mb-2 font-medium text-gray-700">{t('goals.target_amount')} *</label>
                    <input
                      type="number"
                      value={formData.target_amount}
                      onChange={(e) => {
                        setFormData({ ...formData, target_amount: e.target.value });
                        if (formErrors.target_amount) setFormErrors({ ...formErrors, target_amount: '' });
                      }}
                      className={`w-full border-2 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 transition-all bg-white text-gray-900 ${
                        formErrors.target_amount 
                          ? 'border-red-400 focus:ring-red-400 focus:border-red-500' 
                          : 'border-gray-300 focus:ring-blue-500 focus:border-blue-500'
                      }`}
                      required
                      step="0.01"
                      min="0.01"
                      placeholder="0.00"
                    />
                    {formErrors.target_amount && (
                      <p className="text-red-600 text-sm mt-1.5 flex items-center gap-1">
                        <Icon name="warning" className="h-4 w-4" /> {formErrors.target_amount}
                      </p>
                    )}
                  </div>
                  <div>
                    <label className="block mb-2 font-medium text-gray-700">{t('goals.current_amount')}</label>
                    <input
                      type="number"
                      value={formData.current_amount}
                      onChange={(e) => {
                        setFormData({ ...formData, current_amount: e.target.value });
                        if (formErrors.current_amount) setFormErrors({ ...formErrors, current_amount: '' });
                      }}
                      className={`w-full border-2 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 transition-all bg-white text-gray-900 ${
                        formErrors.current_amount 
                          ? 'border-red-400 focus:ring-red-400 focus:border-red-500' 
                          : 'border-gray-300 focus:ring-blue-500 focus:border-blue-500'
                      }`}
                      step="0.01"
                      min="0"
                      placeholder="0.00"
                    />
                    {formErrors.current_amount && (
                      <p className="text-red-600 text-sm mt-1.5 flex items-center gap-1">
                        <Icon name="warning" className="h-4 w-4" /> {formErrors.current_amount}
                      </p>
                    )}
                  </div>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block mb-2 font-medium text-gray-700">{t('goals.category')}</label>
                    <select
                      value={formData.category}
                      onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                      className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    >
                      <option value="saving">{t('goals.category.saving')}</option>
                      <option value="income">{t('goals.category.income')}</option>
                      <option value="expense_reduction">{t('goals.category.expense_reduction')}</option>
                    </select>
                  </div>
                  <div>
                    <label className="block mb-2 font-medium text-gray-700">{t('goals.status')}</label>
                    <select
                      value={formData.status}
                      onChange={(e) => setFormData({ ...formData, status: e.target.value })}
                      className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    >
                      <option value="active">{t('goals.status.active')}</option>
                      <option value="achieved">{t('goals.status.achieved')}</option>
                      <option value="failed">{t('goals.status.failed')}</option>
                    </select>
                  </div>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block mb-2 font-medium text-gray-700">{t('goals.start_date')} *</label>
                    <input
                      type="date"
                      value={formData.start_date}
                      onChange={(e) => {
                        setFormData({ ...formData, start_date: e.target.value });
                        if (formErrors.start_date) setFormErrors({ ...formErrors, start_date: '' });
                      }}
                      className={`w-full border-2 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 transition-all bg-white text-gray-900 ${
                        formErrors.start_date 
                          ? 'border-red-400 focus:ring-red-400 focus:border-red-500' 
                          : 'border-gray-300 focus:ring-blue-500 focus:border-blue-500'
                      }`}
                      required
                    />
                    {formErrors.start_date && (
                      <p className="text-red-600 text-sm mt-1.5 flex items-center gap-1">
                        <Icon name="warning" className="h-4 w-4" /> {formErrors.start_date}
                      </p>
                    )}
                  </div>
                  <div>
                    <label className="block mb-2 font-medium text-gray-700">{t('goals.end_date')} *</label>
                    <input
                      type="date"
                      value={formData.end_date}
                      onChange={(e) => {
                        setFormData({ ...formData, end_date: e.target.value });
                        if (formErrors.end_date) setFormErrors({ ...formErrors, end_date: '' });
                      }}
                      className={`w-full border-2 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 transition-all bg-white text-gray-900 ${
                        formErrors.end_date 
                          ? 'border-red-400 focus:ring-red-400 focus:border-red-500' 
                          : 'border-gray-300 focus:ring-blue-500 focus:border-blue-500'
                      }`}
                      required
                    />
                    {formErrors.end_date && (
                      <p className="text-red-600 text-sm mt-1.5 flex items-center gap-1">
                        <Icon name="warning" className="h-4 w-4" /> {formErrors.end_date}
                      </p>
                    )}
                  </div>
                </div>
                
                <div className="flex gap-3 pt-4 border-t border-gray-200">
                  <button
                    type="submit"
                    disabled={creating || updating}
                    className="flex-1 bg-gradient-to-r from-blue-600 to-indigo-600 text-white px-6 py-3 rounded-xl hover:from-blue-700 hover:to-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 font-semibold shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 disabled:transform-none"
                  >
                    {creating || updating ? (
                      <span className="flex items-center justify-center gap-2">
                        <Icon name="refresh" className="h-5 w-5 animate-spin" />
                        {t('common.save')}...
                      </span>
                    ) : (
                      editingGoal ? t('common.update') : t('common.create')
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={resetForm}
                    className="flex-1 bg-gray-200 text-gray-700 px-6 py-3 rounded-xl hover:bg-gray-300 transition-all duration-200 font-semibold"
                  >
                    {t('common.cancel')}
                  </button>
                </div>
          </form>
        </Modal>
      </div>
    </ErrorBoundary>
  );
}
