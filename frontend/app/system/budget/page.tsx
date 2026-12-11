'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { budgetsAPI, expensesAPI, loadAllPages } from '@/lib/api';
import { formatAmount, formatNumber, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { CURRENCIES } from '@/lib/currencies';
import Modal from '@/components/Modal';
import Loading, { SkeletonPage } from '@/components/Loading';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePreferences } from '@/contexts/PreferencesContext';
import { useApi } from '@/hooks/useApi';
import { Icon } from '@/components/Icon';

export default function BudgetPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const { preferences } = usePreferences();
  const [budgets, setBudgets] = useState<any[]>([]);
  const [expenseCategories, setExpenseCategories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editingBudgetId, setEditingBudgetId] = useState<number | null>(null);

  const createEmptyBudgetForm = (currency: string) => ({
    name: '',
    amount: '',
    currency: currency || 'USD',
    period: 'monthly',
    start_date: '',
    end_date: '',
    category: '',
  });

  const [formData, setFormData] = useState(() => createEmptyBudgetForm(preferences.currency));

  useEffect(() => {
    setFormData((prev) => {
      const isPristine = !prev.name && !prev.amount && !prev.start_date && !prev.end_date && !prev.category;
      if (isPristine && prev.currency === 'USD' && preferences.currency && preferences.currency !== prev.currency) {
        return createEmptyBudgetForm(preferences.currency);
      }
      return prev;
    });
  }, [preferences.currency]);

  const [budgetTotals, setBudgetTotals] = useState<{
    currency: string;
    periods: { period: string; allocated: string; spent: string; remaining: string }[];
  } | null>(null);

  const summaryStats = useMemo(() => {
    const totalBudgets = budgets.length;
    const activeBudgets = budgets.filter((budget) => budget.is_active);
    
    // Calculate stats only for budgets in user's preferred currency
    // This avoids mixing currencies which gives meaningless numbers
    const userCurrency = preferences.currency || 'USD';
    const budgetsInUserCurrency = budgets.filter(
      (budget: any) => (budget.currency || userCurrency) === userCurrency
    );
    
    const month = budgetTotals?.periods.find((row) => row.period === 'monthly');
    const totalAmount = month ? Number(month.allocated) : 0;
    const totalSpent = month ? Number(month.spent) : 0;
    const totalRemaining = month ? Number(month.remaining) : 0;

    // Count budgets with different currencies
    const currenciesInUse = new Set(
      budgets.map((budget: any) => budget.currency || userCurrency)
    );
    const hasMultipleCurrencies = currenciesInUse.size > 1;

    const monthlyAllocations = budgetsInUserCurrency.reduce<Record<string, number>>(
      (acc, budget: any) => {
        const period = (budget.period ?? 'monthly').toLowerCase();
        const allocation = Number(budget.amount ?? 0);
        if (!acc[period]) {
          acc[period] = 0;
        }
        acc[period] += allocation;
        return acc;
      },
      {}
    );

    const groupedByCurrency = budgets.reduce<Record<string, { count: number; total: number; spent: number; remaining: number }>>(
      (acc, budget: any) => {
        const currency = budget.currency || userCurrency;
        if (!acc[currency]) {
          acc[currency] = { count: 0, total: 0, spent: 0, remaining: 0 };
        }
        acc[currency].count += 1;
        acc[currency].total += Number(budget.amount ?? 0);
        acc[currency].spent += Number(budget.spent_amount ?? 0);
        acc[currency].remaining += Number(budget.remaining_amount ?? 0);
        return acc;
      },
      {}
    );

    const upcomingBudgets = [...budgets]
      .filter((budget) => budget.start_date)
      .sort((a, b) => new Date(a.start_date).getTime() - new Date(b.start_date).getTime())
      .slice(0, 6);

    return {
      totalBudgets,
      activeBudgets,
      totalAmount,
      totalSpent,
      totalRemaining,
      monthlyAllocations,
      groupedByCurrency,
      upcomingBudgets,
      hasMultipleCurrencies,
      budgetsInUserCurrencyCount: budgetsInUserCurrency.length,
      userCurrency,
    };
  }, [budgets, preferences.currency, budgetTotals]);

  const quickActions = useMemo(
    () => [
      {
        title: t('budget.quick_action.add_budget'),
        description: t('budget.quick_action.add_budget_hint'),
        accent: 'from-blue-500 to-indigo-500',
        icon: 'add',
        onClick: () => {
          openBudgetModal();
        },
      },
      {
        title: t('budget.quick_action.review_reports'),
        description: t('budget.quick_action.review_reports_hint'),
        accent: 'from-purple-500 to-pink-500',
        icon: 'reports',
        onClick: () => router.push('/reports'),
      },
      {
        title: t('budget.quick_action.sync_goals'),
        description: t('budget.quick_action.sync_goals_hint'),
        accent: 'from-emerald-500 to-teal-500',
        icon: 'goals',
        onClick: () => router.push('/goals'),
      },
      {
        title: t('budget.quick_action.optimize_cashflow'),
        description: t('budget.quick_action.optimize_cashflow_hint'),
        accent: 'from-amber-500 to-orange-500',
        icon: 'idea',
        onClick: () => router.push('/analytics'),
      },
    ],
    [router, t, preferences.currency]
  );

  const getPeriodLabel = (period: string) => {
    const key = `budget.period.${period}`;
    const label = t(key);
    return label === key ? period : label;
  };

  useEffect(() => {
    loadBudgets();
    loadExpenseCategories();
  }, []);

  const loadExpenseCategories = async () => {
    try {
      setExpenseCategories(await loadAllPages<any>((page) => expensesAPI.categories.list({ page })));
    } catch (error) {
      console.error('Error loading expense categories:', error);
    }
  };

  const { execute: deleteBudget, loading: deletingBudget } = useApi({
    showErrorToast: true,
    showSuccessToast: true,
    successMessage: t('messages.success.deleted'),
  });

  const loadBudgets = async () => {
    try {
      const [records, summary] = await Promise.all([
        loadAllPages<any>((page) => budgetsAPI.list({ page })),
        budgetsAPI.summary().then(({ data }) => data).catch(() => null),
      ]);
      setBudgets(records);
      setBudgetTotals(summary);
    } catch (error: any) {
      console.error('Error loading budgets:', error);
      setBudgets([]);
    } finally {
      setLoading(false);
    }
  };

  const toDateInputValue = (value: any) => {
    if (!value) return '';
    if (typeof value === 'string' && value.length >= 10) {
      return value.slice(0, 10);
    }
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
      return '';
    }
    const offset = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
    return offset.toISOString().slice(0, 10);
  };

  const openBudgetModal = (budget?: any) => {
    if (budget) {
      setEditingBudgetId(budget.id ?? null);
      setFormData({
        name: budget.name || '',
        amount: budget.amount ? String(budget.amount) : '',
        currency: budget.currency || preferences.currency || 'USD',
        period: budget.period || 'monthly',
        start_date: toDateInputValue(budget.start_date),
        end_date: toDateInputValue(budget.end_date),
        category: budget.category_id ? String(budget.category_id) : (budget.category ? String(budget.category) : ''),
      });
    } else {
      setEditingBudgetId(null);
      setFormData(createEmptyBudgetForm(preferences.currency));
    }
    setShowModal(true);
  };

  const closeBudgetModal = () => {
    setShowModal(false);
    setEditingBudgetId(null);
    setFormData(createEmptyBudgetForm(preferences.currency));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        ...formData,
        currency: formData.currency || preferences.currency,
        amount: parseFloat(formData.amount || '0'),
        category_id: formData.category ? parseInt(formData.category) : null,
      };
      if (editingBudgetId) {
        await budgetsAPI.update(editingBudgetId, payload);
      } else {
        await budgetsAPI.create(payload);
      }
      closeBudgetModal();
      loadBudgets();
    } catch (error: any) {
      console.error('Error saving budget:', error);
      alert(error.message || t('messages.error.generic'));
    }
  };

  const handleDeleteBudget = async (id: number) => {
    const confirmMsg = t('budget.delete_confirm');
    if (!confirm(confirmMsg !== 'budget.delete_confirm' ? confirmMsg : t('common.confirm_delete'))) {
      return;
    }

    try {
      await deleteBudget(() => budgetsAPI.delete(id));
      loadBudgets();
    } catch (error) {
      console.error('Error deleting budget:', error);
    }
  };

  if (loading) {
    return <SkeletonPage />;
  }

  return (
    <ErrorBoundary>
      <div className="mx-auto max-w-7xl px-4 py-10 space-y-10">
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-indigo-900 via-blue-900 to-slate-900 p-8 text-white shadow-2xl">
          <div
            className="absolute inset-0 opacity-50"
            style={{
              backgroundImage:
                'radial-gradient(circle at top left, rgba(129,140,248,0.35), transparent 35%), radial-gradient(circle at bottom right, rgba(96,165,250,0.35), transparent 45%)',
            }}
          />
          <div className="relative z-10 grid gap-8 lg:grid-cols-[2fr_1fr]">
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-indigo-100">
                {t('budget.hero_badge')}
              </div>
              <div className="space-y-3">
                <h1 className="text-4xl font-black leading-tight text-white lg:text-5xl">
                  {t('budget.hero_title', { amount: formatAmount(summaryStats.totalAmount, preferences.currency) })}
                </h1>
                <p className="max-w-2xl text-sm text-indigo-100 lg:text-base">
                  {t('budget.hero_subtitle')}
                </p>
              </div>
              {summaryStats.hasMultipleCurrencies && (
                <div className="rounded-2xl bg-amber-500/20 border border-amber-400/30 p-4 backdrop-blur">
                  <p className="flex items-center gap-1 text-xs font-semibold text-amber-100">
                    <Icon name="warning" className="h-3.5 w-3.5" /> {t('budget.multiple_currencies_warning')}
                  </p>
                  <p className="mt-1 text-xs text-amber-200">
                    {t('budget.multiple_currencies_hint', {
                      count: summaryStats.budgetsInUserCurrencyCount,
                      total: summaryStats.totalBudgets,
                      currency: summaryStats.userCurrency,
                    })}
                  </p>
                </div>
              )}
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-indigo-200">
                    {t('budget.metric_total_budgets')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">{summaryStats.totalBudgets}</p>
                  <p className="mt-1 text-xs text-indigo-300">
                    {t('budget.metric_total_budgets_hint')}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur amount-container">
                  <p className="text-xs font-medium uppercase tracking-wider text-indigo-200">
                    {t('budget.metric_total_spent')}
                  </p>
                  <div className="mt-2 min-w-0">
                    <AmountDisplay
                      amount={summaryStats.totalSpent}
                      currency={summaryStats.userCurrency}
                      size="xl"
                      threshold={summaryStats.userCurrency === 'IQD' ? 1000 : 1000000}
                      className="text-white"
                    />
                  </div>
                  <p className="mt-1 text-xs text-indigo-300">
                    {t('budget.metric_total_spent_hint', {
                      count: summaryStats.budgetsInUserCurrencyCount,
                      currency: summaryStats.userCurrency,
                    })}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur amount-container">
                  <p className="text-xs font-medium uppercase tracking-wider text-indigo-200">
                    {t('budget.metric_total_remaining')}
                  </p>
                  <div className="mt-2 min-w-0">
                    <AmountDisplay
                      amount={summaryStats.totalRemaining}
                      currency={summaryStats.userCurrency}
                      size="xl"
                      threshold={summaryStats.userCurrency === 'IQD' ? 1000 : 1000000}
                      className={summaryStats.totalRemaining < 0 ? 'text-rose-300' : 'text-white'}
                    />
                  </div>
                  <p className="mt-1 text-xs text-indigo-300">
                    {t('budget.metric_total_remaining_hint', {
                      currency: summaryStats.userCurrency,
                    })}
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap gap-3">
                <button
                  onClick={() => openBudgetModal()}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white px-5 py-3 font-semibold text-slate-900 shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
                >
                  <Icon name="add" className="h-5 w-5" />
                  {t('budget.create_budget')}
                </button>
        <button
                  onClick={() => router.push('/analytics')}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white/10 px-5 py-3 font-semibold text-white shadow-lg backdrop-blur transition hover:-translate-y-0.5 hover:bg-white/20"
        >
                  <Icon name="analytics" className="h-5 w-5" />
                  {t('budget.explore_analytics')}
        </button>
      </div>
            </div>
            <div className="grid gap-4">
              <div className="rounded-2xl bg-white/10 p-5 backdrop-blur">
                <p className="text-xs font-semibold uppercase tracking-wider text-indigo-200">
                  {t('budget.metric_active_budgets')}
                </p>
                <p className="mt-2 text-2xl font-bold text-white">
                  {summaryStats.activeBudgets.length}
                </p>
                <p className="mt-2 text-xs text-indigo-100">
                  {t('budget.metric_active_hint')}
                </p>
              </div>
              <div className="rounded-2xl bg-white/10 p-5 backdrop-blur">
                <p className="text-xs font-semibold uppercase tracking-wider text-indigo-200">
                  {t('budget.metric_currency_mix')}
                </p>
                <p className="mt-1 text-xs text-indigo-300 mb-3">
                  {t('budget.metric_currency_mix_hint')}
                </p>
                <div className="mt-3 space-y-3 text-xs text-indigo-100">
                  {(Object.entries(summaryStats.groupedByCurrency) as Array<[
                    string,
                    { count: number; total: number; spent: number; remaining: number }
                  ]>).map(([currency, group]) => (
                    <div key={currency} className="rounded-xl bg-white/5 p-3 space-y-2">
                      <div className="flex items-center justify-between font-semibold">
                        <span>{currency}</span>
                        <span>{group.count} {t('budget.budgets_count')}</span>
                      </div>
                      <div className="space-y-1 text-xs">
                        <div className="flex items-center justify-between text-indigo-200">
                          <span>{t('budget.total_budget')}:</span>
                          <span>{formatAmount(group.total, currency)}</span>
                        </div>
                        <div className="flex items-center justify-between text-rose-300">
                          <span>{t('budget.spent')}:</span>
                          <span>{formatAmount(group.spent, currency)}</span>
                        </div>
                        <div className={`flex items-center justify-between ${group.remaining < 0 ? 'text-rose-300' : 'text-emerald-300'}`}>
                          <span>{t('budget.remaining')}:</span>
                          <span>{formatAmount(group.remaining, currency)}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="grid gap-6 xl:grid-cols-[minmax(0,2.1fr)_minmax(0,1fr)]">
          <div className="space-y-6">
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    {t('budget.quick_actions_title')}
                  </h2>
                  <p className="text-sm text-gray-500">{t('budget.quick_actions_subtitle')}</p>
                </div>
              </div>
              <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {quickActions.map((action) => (
                  <button
                    key={action.title}
                    onClick={action.onClick}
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
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    {t('budget.budgets_overview_title')}
                  </h2>
                  <p className="text-sm text-gray-500">{t('budget.budgets_overview_subtitle')}</p>
                </div>
              </div>
              {budgets.length === 0 ? (
                <div className="mt-8 rounded-2xl border border-dashed border-gray-200 bg-gray-50/80 p-8 text-center text-sm text-gray-500">
                  {t('budget.no_budgets')}
                  <div className="mt-4">
                    <button
                      onClick={() => setShowModal(true)}
                      className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
                    >
                      {t('budget.create_first_button')}
                    </button>
                  </div>
                </div>
              ) : (
                <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
                  {budgets.map((budget: any) => {
                    const progress = Number(budget.progress_percentage ?? 0);
                    // Use budget's currency explicitly, fallback to user preferences
                    const currency = budget.currency || preferences.currency || 'USD';
                    const remainingAmount = Number(budget.remaining_amount ?? 0);
                    const isOverBudget = remainingAmount < 0;
                    
                    return (
                      <div key={budget.id} className="group rounded-2xl border border-gray-100 bg-white p-5 shadow-lg transition hover:-translate-y-1 hover:shadow-xl">
                        <div className="flex items-start justify-between">
                          <div className="space-y-1">
                            <h3 className="text-lg font-semibold text-gray-900">{budget.name}</h3>
                            <p className="text-xs text-gray-500">
                              {t('budget.period_label')}: {getPeriodLabel(budget.period)}
                            </p>
                          </div>
                          <span
                            className={`rounded-full px-3 py-1 text-xs font-semibold ${
                              budget.is_active ? 'bg-emerald-100 text-emerald-700' : 'bg-gray-100 text-gray-600'
                  }`}
                          >
                            {budget.is_active ? t('budget.is_active') : t('budget.is_inactive')}
                          </span>
                        </div>
                        <div className="mt-6 space-y-3">
                          <div className="rounded-xl bg-gray-50 p-3 space-y-2">
                            <div className="flex items-center justify-between text-sm">
                              <span className="text-gray-600">{t('budget.budget_amount')}</span>
                              <span className="font-semibold text-gray-900">
                                {formatAmount(budget.amount ?? 0, currency)}
                              </span>
                            </div>
                            <p className="text-xs text-gray-500">
                              {t('budget.budget_amount_hint')}
                            </p>
                          </div>
                          <div className="rounded-xl bg-rose-50 p-3 space-y-2">
                            <div className="flex items-center justify-between text-sm">
                              <span className="text-gray-600">{t('budget.spent')}</span>
                              <span className="font-semibold text-rose-600">
                                {formatAmount(budget.spent_amount ?? 0, currency)}
                              </span>
                            </div>
                            <p className="text-xs text-gray-500">
                              {t('budget.spent_hint', {
                                start: budget.start_date ? formatDate(budget.start_date, { dateFormat: preferences.dateFormat }) : '',
                                end: budget.end_date ? formatDate(budget.end_date, { dateFormat: preferences.dateFormat }) : '',
                              })}
                            </p>
                          </div>
                          <div className={`rounded-xl p-3 space-y-2 ${isOverBudget ? 'bg-rose-50' : 'bg-emerald-50'}`}>
                            <div className="flex items-center justify-between text-sm">
                              <span className="text-gray-600">{t('budget.remaining')}</span>
                              <span className={`font-semibold ${isOverBudget ? 'text-rose-600' : 'text-emerald-600'}`}>
                                {formatAmount(remainingAmount, currency)}
                                {isOverBudget && (
                                  <span className="ml-2 text-xs text-rose-500">({t('budget.exceeded')})</span>
                                )}
                              </span>
                            </div>
                            <p className="text-xs text-gray-500">
                              {isOverBudget 
                                ? t('budget.remaining_negative_hint')
                                : t('budget.remaining_hint')
                              }
                            </p>
                          </div>
                        </div>
                        <div className="mt-4">
                          <div className="flex items-center justify-between text-xs font-semibold text-gray-600">
                            <span>{t('budget.progress')}</span>
                            <span>{budget.progress_percentage == null ? '—' : `${progress.toFixed(1)}%`}</span>
                          </div>
                          <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-gray-100">
                            <div
                              className={`h-full rounded-full transition-all duration-500 ${
                                progress >= 100 ? 'bg-rose-600' : progress >= 80 ? 'bg-amber-500' : 'bg-emerald-500'
                              }`}
                              style={{ width: `${Math.min(100, progress)}%` }}
                />
              </div>
            </div>
                        <div className="mt-4 text-xs text-gray-500">
                          {budget.start_date && budget.end_date ? (
                            <span>
                              {formatDate(budget.start_date, { dateFormat: preferences.dateFormat })} -
                              {formatDate(budget.end_date, { dateFormat: preferences.dateFormat })}
                            </span>
                          ) : (
                            t('common.not_available')
                          )}
                        </div>
                        <div className="mt-4 flex items-center gap-2 border-t border-gray-200 pt-4">
                          <button
                            type="button"
                            onClick={() => openBudgetModal(budget)}
                            className="flex-1 inline-flex items-center justify-center gap-2 rounded-lg border border-blue-200 px-3 py-2 text-xs font-semibold text-blue-600 transition hover:border-blue-300 hover:bg-blue-50"
                          >
                            <Icon name="edit" className="h-4 w-4" />
                            {t('common.edit') || 'Edit'}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteBudget(budget.id)}
                            disabled={deletingBudget}
                            className="flex-1 inline-flex items-center justify-center gap-2 rounded-lg border border-red-200 px-3 py-2 text-xs font-semibold text-red-600 transition hover:border-red-300 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed"
                          >
                            <Icon name="delete" className="h-4 w-4" />
                            {t('common.delete') || 'Delete'}
                          </button>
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
                {t('budget.period_distribution_title')}
              </h2>
              <div className="mt-4 space-y-2">
                {(Object.entries(summaryStats.monthlyAllocations) as Array<[string, number]>).map(
                  ([period, total]) => (
                    <div
                      key={period}
                      className="flex items-center justify-between rounded-2xl bg-gray-50 px-4 py-3 text-sm text-gray-600"
                    >
                      <span>{getPeriodLabel(period)}</span>
                      <span className="font-semibold text-gray-900">{formatNumber(total, { maximumFractionDigits: 0 })}</span>
                    </div>
                  )
                )}
              </div>
      </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h2 className="text-lg font-semibold text-gray-900">
                {t('budget.upcoming_title')}
              </h2>
              <div className="mt-4 space-y-3">
                {summaryStats.upcomingBudgets.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-4 text-sm text-gray-500">
                    {t('budget.upcoming_empty')}
                  </p>
                ) : (
                  summaryStats.upcomingBudgets.map((budget: any) => (
                    <div key={budget.id} className="rounded-2xl border border-gray-100 bg-indigo-50/80 p-4">
                      <p className="text-sm font-semibold text-indigo-700">{budget.name}</p>
                      <p className="text-xs text-indigo-600">
                        {budget.start_date ? formatDate(budget.start_date) : t('common.not_available')}
                      </p>
                      <p className="mt-1 text-xs text-indigo-600">
                        {formatAmount(budget.amount ?? 0, budget.currency || preferences.currency)}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>
          </aside>
        </section>

        <Modal
          isOpen={showModal}
          onClose={closeBudgetModal}
          title={editingBudgetId ? (t('budget.edit_budget') || t('budget.create_budget')) : t('budget.create_budget')}
          size="lg"
        >
          <form onSubmit={handleSubmit} className="space-y-6">
              <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('budget.budget_name')} <span className="text-red-500">*</span>
              </label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                placeholder={t('budget.budget_name_placeholder')}
                  required
                />
              </div>

            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm font-semibold text-gray-700">
                  {t('common.amount')} <span className="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  value={formData.amount}
                  onChange={(e) => setFormData({ ...formData, amount: e.target.value })}
                  className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  placeholder="0.00"
                  required
                  step="0.01"
                  min="0"
                />
              </div>
              <div>
                <label className="mb-2 block text-sm font-semibold text-gray-700">
                  {t('common.currency')} <span className="text-red-500">*</span>
                </label>
                <select
                  value={formData.currency}
                  onChange={(e) => setFormData({ ...formData, currency: e.target.value })}
                  className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  {CURRENCIES.map((currency) => (
                    <option key={currency.code} value={currency.code}>
                      {currency.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

              <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('budget.period_label')} <span className="text-red-500">*</span>
              </label>
                <select
                  value={formData.period}
                  onChange={(e) => setFormData({ ...formData, period: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                <option value="monthly">{t('budget.period.monthly')}</option>
                <option value="quarterly">{t('budget.period.quarterly')}</option>
                <option value="yearly">{t('budget.period.yearly')}</option>
                <option value="custom">{t('budget.period.custom')}</option>
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm font-semibold text-gray-700">
                  {t('budget.category')} <span className="text-gray-400 text-xs font-normal">({t('budget.category_optional')})</span>
                </label>
                <select
                  value={formData.category}
                  onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                  className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="">{t('budget.no_category')}</option>
                  {expenseCategories.map((category: any) => (
                    <option key={category.id} value={category.id}>
                      {category.name}
                    </option>
                  ))}
                </select>
                <p className="mt-1 text-xs text-gray-500">
                  {t('budget.category_hint')}
                </p>
              </div>

            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm font-semibold text-gray-700">
                  {t('common.start_date')} <span className="text-red-500">*</span>
                </label>
                <input
                  type="date"
                  value={formData.start_date}
                  onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
                  className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  required
                />
              </div>
              <div>
                <label className="mb-2 block text-sm font-semibold text-gray-700">
                  {t('common.end_date')} <span className="text-red-500">*</span>
                </label>
                <input
                  type="date"
                  value={formData.end_date}
                  onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
                  className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  required
                />
              </div>
            </div>

            <div className="flex gap-4 border-t border-gray-200 pt-4">
                <button
                  type="submit"
                className="flex-1 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
                >
                {editingBudgetId ? (t('common.save') || t('common.update')) : t('budget.create_budget')}
                </button>
                <button
                  type="button"
                  onClick={closeBudgetModal}
                className="flex-1 rounded-xl bg-gray-200 px-6 py-3 font-semibold text-gray-700 transition hover:bg-gray-300"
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
