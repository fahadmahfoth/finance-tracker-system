'use client';

import { useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { expensesAPI, loadAllPages } from '@/lib/api';
import { formatAmount, formatDate, groupByCurrency } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import Modal from '@/components/Modal';
import Loading, { SkeletonPage } from '@/components/Loading';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePreferences } from '@/contexts/PreferencesContext';
import { CURRENCIES } from '@/lib/currencies';
import { useApi } from '@/hooks/useApi';
import { Icon } from '@/components/Icon';

export default function ExpensesPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const { preferences } = usePreferences();
  const [categories, setCategories] = useState<any[]>([]);
  const [entries, setEntries] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCategoryModal, setShowCategoryModal] = useState(false);
  const [showEntryModal, setShowEntryModal] = useState(false);
  const [editingEntryId, setEditingEntryId] = useState<number | null>(null);
  const [editingCategoryId, setEditingCategoryId] = useState<number | null>(null);
  const [categoryForm, setCategoryForm] = useState({
    name: '',
    type: 'variable',
    monthly_limit: '',
  });

  const createEmptyEntryForm = (currency: string) => ({
    category: '',
    amount: '',
    date: '',
    currency: currency || 'USD',
    notes: '',
  });

  const [entryForm, setEntryForm] = useState(() => createEmptyEntryForm(preferences.currency));

  useEffect(() => {
    setEntryForm((prev) => {
      const isPristine = !prev.category && !prev.amount && !prev.date && !prev.notes;
      if (isPristine && prev.currency === 'USD' && preferences.currency && preferences.currency !== prev.currency) {
        return createEmptyEntryForm(preferences.currency);
      }
      return prev;
    });
  }, [preferences.currency]);

  const [ledgerSummary, setLedgerSummary] = useState<{ total: string; month_to_date: string } | null>(null);

  const summaryStats = useMemo(() => {
    const totalCategories = categories.length;
    const totalEntries = entries.length;
    // Group entries by currency so we never sum across different currencies.
    const amountByCurrency = groupByCurrency(entries, 'amount', { preferredCurrency: preferences.currency });
    // Exposed total is the preferred-currency bucket only (currency-consistent).
    const nativeEntries = entries.filter((entry: any) => entry.currency === preferences.currency);
    const totalAmount = ledgerSummary ? Number(ledgerSummary.total) : amountByCurrency.preferred.total;
    const monthValue = ledgerSummary ? Number(ledgerSummary.month_to_date) : 0;

    const categoryTotals = categories.reduce<Record<string, { count: number; total: number }>>(
      (acc, category: any) => {
        const id = category.id;
        const key = (category.type ?? 'variable').toLowerCase();
        if (!acc[key]) {
          acc[key] = { count: 0, total: 0 };
        }
        acc[key].count += 1;
        const totalForCategory = nativeEntries
          .filter((entry: any) => entry.category === id || entry.category_name === category.name)
          .reduce((sum, entry: any) => sum + Number(entry.amount ?? 0), 0);
        acc[key].total += totalForCategory;
        return acc;
      },
      {}
    );

    const topCategories = categories
      .map((category: any) => {
        const total = nativeEntries
          .filter((entry: any) => entry.category === category.id || entry.category_name === category.name)
          .reduce((sum, entry: any) => sum + Number(entry.amount ?? 0), 0);
        return {
          id: category.id,
          name: category.name,
          type: (category.type ?? 'variable').toLowerCase(),
          total,
        };
      })
      .sort((a, b) => b.total - a.total)
      .slice(0, 6);

    const recentEntries = [...entries]
      .filter((entry) => entry.date)
      .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
      .slice(0, 6);

    return {
      totalCategories,
      totalEntries,
      totalAmount,
      amountByCurrency,
      monthValue,
      categoryTotals,
      topCategories,
      recentEntries,
    };
  }, [categories, entries, preferences.currency, ledgerSummary]);

  const quickActions = useMemo(
    () => [
      {
        title: t('expenses.quick_action.add_category'),
        description: t('expenses.quick_action.add_category_hint'),
        accent: 'from-orange-500 to-red-500',
        icon: 'add',
        onClick: () => {
          openCategoryModal();
        },
      },
      {
        title: t('expenses.quick_action.add_entry'),
        description: t('expenses.quick_action.add_entry_hint'),
        accent: 'from-rose-500 to-pink-500',
        icon: 'add-expense',
        onClick: () => {
          openEntryModal();
        },
      },
      {
        title: t('expenses.quick_action.view_reports'),
        description: t('expenses.quick_action.view_reports_hint'),
        accent: 'from-purple-500 to-indigo-500',
        icon: 'reports',
        onClick: () => router.push('/reports'),
      },
      {
        title: t('expenses.quick_action.optimize_budget'),
        description: t('expenses.quick_action.optimize_budget_hint'),
        accent: 'from-amber-500 to-orange-500',
        icon: 'budget',
        onClick: () => router.push('/budget'),
      },
    ],
    [router, t]
  );

  useEffect(() => {
    loadData();
  }, []);

  const { execute: deleteEntry, loading: deletingEntry } = useApi({
    showErrorToast: true,
    showSuccessToast: true,
    successMessage: t('messages.success.deleted'),
  });

  const { execute: deleteCategory, loading: deletingCategory } = useApi({
    showErrorToast: true,
    showSuccessToast: true,
    successMessage: t('messages.success.deleted'),
  });

  const loadData = async () => {
    try {
      const [groups, records, summary] = await Promise.all([
        loadAllPages<any>((page) => expensesAPI.categories.list({ page })),
        loadAllPages<any>((page) => expensesAPI.entries.list({ page })),
        expensesAPI.entries.summary().then((response) => response.data).catch(() => null),
      ]);
      setCategories(groups);
      setEntries(records);
      setLedgerSummary(summary);
    } catch (error: any) {
      console.error('Error loading expenses data:', error);
      setCategories([]);
      setEntries([]);
    } finally {
      setLoading(false);
    }
  };

  const openCategoryModal = (category?: any) => {
    if (category) {
      setEditingCategoryId(category.id ?? null);
      setCategoryForm({
        name: category.name || '',
        type: category.type || 'variable',
        monthly_limit: category.monthly_limit ? String(category.monthly_limit) : '',
      });
    } else {
      setEditingCategoryId(null);
      setCategoryForm({ name: '', type: 'variable', monthly_limit: '' });
    }
    setShowCategoryModal(true);
  };

  const closeCategoryModal = () => {
    setShowCategoryModal(false);
    setEditingCategoryId(null);
    setCategoryForm({ name: '', type: 'variable', monthly_limit: '' });
  };

  const handleSubmitCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        ...categoryForm,
        monthly_limit: categoryForm.monthly_limit ? parseFloat(categoryForm.monthly_limit) : null,
      };
      if (editingCategoryId) {
        await expensesAPI.categories.update(editingCategoryId, payload);
      } else {
        await expensesAPI.categories.create(payload);
      }
      closeCategoryModal();
      loadData();
    } catch (error: any) {
      console.error('Error saving category:', error);
      alert(error.message || t('messages.error.generic'));
    }
  };

  const handleDeleteCategory = async (id: number) => {
    const confirmMsg = t('expenses.categories.delete_confirm');
    if (!confirm(confirmMsg !== 'expenses.categories.delete_confirm' ? confirmMsg : t('common.confirm_delete'))) {
      return;
    }

    try {
      await deleteCategory(() => expensesAPI.categories.delete(id));
      loadData();
    } catch (error) {
      console.error('Error deleting category:', error);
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

  const openEntryModal = (entry?: any) => {
    if (entry) {
      setEditingEntryId(entry.id ?? null);
      setEntryForm({
        category: entry.category !== undefined && entry.category !== null ? String(entry.category) : '',
        amount: entry.amount !== undefined && entry.amount !== null ? String(entry.amount) : '',
        date: toDateInputValue(entry.date),
        currency: entry.currency || preferences.currency || 'USD',
        notes: entry.notes || '',
      });
    } else {
      setEditingEntryId(null);
      setEntryForm(createEmptyEntryForm(preferences.currency));
    }
    setShowEntryModal(true);
  };

  const closeEntryModal = () => {
    setShowEntryModal(false);
    setEditingEntryId(null);
    setEntryForm(createEmptyEntryForm(preferences.currency));
  };

  const handleSubmitEntry = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        ...entryForm,
        currency: entryForm.currency || preferences.currency,
        amount: parseFloat(entryForm.amount),
        category: parseInt(entryForm.category),
      };
      if (editingEntryId) {
        await expensesAPI.entries.update(editingEntryId, payload);
      } else {
        await expensesAPI.entries.create(payload);
      }
      closeEntryModal();
      loadData();
    } catch (error: any) {
      console.error('Error saving entry:', error);
      alert(error.message || t('messages.error.generic'));
    }
  };

  const handleDeleteEntry = async (id: number) => {
    const confirmMsg = t('expenses.entries.delete_confirm');
    if (!confirm(confirmMsg !== 'expenses.entries.delete_confirm' ? confirmMsg : t('common.confirm_delete'))) {
      return;
    }

    try {
      await deleteEntry(() => expensesAPI.entries.delete(id));
      loadData();
    } catch (error) {
      console.error('Error deleting entry:', error);
    }
  };

  if (loading) {
    return <SkeletonPage />;
  }

  return (
    <ErrorBoundary>
      <div className="mx-auto max-w-7xl px-4 py-10 space-y-10">
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-rose-900 via-orange-900 to-amber-900 p-8 text-white shadow-2xl">
          <div
            className="absolute inset-0 opacity-50"
            style={{
              backgroundImage:
                'radial-gradient(circle at top left, rgba(248,113,113,0.35), transparent 35%), radial-gradient(circle at bottom right, rgba(251,191,36,0.35), transparent 45%)',
            }}
          />
          <div className="relative z-10 grid gap-8 lg:grid-cols-[2fr_1fr]">
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-rose-100">
                {t('expenses.hero_badge')}
              </div>
              <div className="space-y-3">
                <h1 className="text-4xl font-black leading-tight text-white lg:text-5xl">
                  {t('expenses.hero_title', { amount: formatAmount(summaryStats.totalAmount, preferences.currency) })}
                </h1>
                <p className="max-w-2xl text-sm text-amber-100 lg:text-base">
                  {t('expenses.hero_subtitle')}
                </p>
              </div>
              {summaryStats.amountByCurrency.hasMultipleCurrencies && (
                <div className="rounded-2xl bg-amber-500/20 border border-amber-400/30 p-4 backdrop-blur">
                  <p className="flex items-center gap-1 text-xs font-semibold text-amber-100">
                    <Icon name="warning" className="h-3.5 w-3.5" /> {t('budget.multiple_currencies_warning')}
                  </p>
                  <p className="mt-1 text-xs text-amber-200">
                    {t('budget.multiple_currencies_hint', {
                      count: summaryStats.amountByCurrency.preferred.count,
                      total: summaryStats.totalEntries,
                      currency: summaryStats.amountByCurrency.preferred.currency,
                    })}
                  </p>
                  <div className="mt-3 space-y-2">
                    {summaryStats.amountByCurrency.buckets.map((bucket) => (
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
                  <p className="text-xs font-medium uppercase tracking-wider text-rose-200">
                    {t('expenses.metric_total_categories')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">{summaryStats.totalCategories}</p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-rose-200">
                    {t('expenses.metric_total_entries')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">{summaryStats.totalEntries}</p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur amount-container">
                  <p className="text-xs font-medium uppercase tracking-wider text-rose-200">
                    {t('expenses.metric_monthly_spend')}
                  </p>
                  <div className="mt-2 min-w-0">
                    <AmountDisplay
                      amount={summaryStats.monthValue}
                      currency={preferences.currency}
                      size="xl"
                      threshold={preferences.currency === 'IQD' ? 1000 : 1000000}
                      className="text-white"
                    />
                  </div>
                  <p className="mt-2 text-xs text-amber-100">{t('expenses.metric_monthly_spend_hint')}</p>
                </div>
              </div>
              <div className="flex flex-wrap gap-3">
          <button
                  onClick={() => openCategoryModal()}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white px-5 py-3 font-semibold text-slate-900 shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
          >
                  <Icon name="add" className="h-5 w-5" />
                  {t('expenses.add_category')}
          </button>
          <button
                  onClick={() => openEntryModal()}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white/10 px-5 py-3 font-semibold text-white shadow-lg backdrop-blur transition hover:-translate-y-0.5 hover:bg-white/20"
          >
                  <Icon name="add-expense" className="h-5 w-5" />
                  {t('expenses.add_entry')}
          </button>
        </div>
      </div>
            <div className="grid gap-4">
              <div className="rounded-2xl bg-white/10 p-5 backdrop-blur">
                <p className="text-xs font-semibold uppercase tracking-wider text-rose-200">
                  {t('expenses.metric_recent_spend')}
                </p>
                <div className="mt-2 min-w-0">
                  <AmountDisplay
                    amount={summaryStats.recentEntries.length
                      ? summaryStats.recentEntries[0].amount ?? 0
                      : 0}
                    currency={preferences.currency}
                    size="lg"
                    threshold={preferences.currency === 'IQD' ? 1000 : 1000000}
                    className="text-white"
                  />
                </div>
                <p className="mt-2 text-xs text-amber-100">
                  {summaryStats.recentEntries.length
                    ? t('expenses.metric_last_entry', {
                        date: summaryStats.recentEntries[0].date
                          ? formatDate(summaryStats.recentEntries[0].date)
                          : t('common.not_available'),
                      })
                    : t('expenses.metric_last_entry_empty')}
                </p>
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
                    {t('expenses.categories_overview_title')}
                  </h2>
                  <p className="text-sm text-gray-500">{t('expenses.categories_overview_subtitle')}</p>
                </div>
              </div>
              {categories.length === 0 ? (
                <div className="mt-8 rounded-2xl border border-dashed border-gray-200 bg-gray-50/80 p-8 text-center text-sm text-gray-500">
                  {t('expenses.no_categories')}
                </div>
              ) : (
                <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
                  {categories.map((category: any) => {
                    const type = (category.type ?? 'variable').toLowerCase();
                    const typeKey = `expenses.category_type.${type}`;
                    const totalForCategory = entries
                      .filter((entry: any) => entry.currency === preferences.currency && (entry.category === category.id || entry.category_name === category.name))
                      .reduce((sum, entry: any) => sum + Number(entry.amount ?? 0), 0);

                    return (
                      <div key={category.id} className="rounded-2xl border border-gray-100 bg-gradient-to-br from-rose-50 to-orange-50 p-5 shadow-lg">
                        <div className="flex items-start justify-between">
                          <div>
                            <h3 className="text-lg font-semibold text-gray-900">{category.name}</h3>
                            <p className="text-xs text-gray-500">{t(typeKey)}</p>
                          </div>
                          <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-rose-700">
                            {category.monthly_limit
                              ? formatAmount(category.monthly_limit, category.currency || preferences.currency)
                              : t('expenses.no_limit')}
                          </span>
                        </div>
                        <div className="mt-6 space-y-2 text-sm text-gray-500">
                          <div className="flex items-center justify-between">
                            <span>{t('expenses.category_total_spent')}</span>
                            <span className="font-semibold text-rose-600">
                              {formatAmount(totalForCategory, category.currency || preferences.currency)}
                            </span>
                          </div>
                          <div className="flex items-center justify-between text-xs">
                            <span>{t('expenses.entries')}</span>
                            <span>
                              {
                                entries.filter(
                                  (entry: any) => entry.category === category.id || entry.category_name === category.name
                                ).length
                              }
                            </span>
                          </div>
                        </div>
                        <div className="mt-4 flex items-center gap-2 border-t border-gray-200 pt-4">
                          <button
                            type="button"
                            onClick={() => openCategoryModal(category)}
                            className="flex-1 inline-flex items-center justify-center gap-2 rounded-lg border border-blue-200 px-3 py-2 text-xs font-semibold text-blue-600 transition hover:border-blue-300 hover:bg-blue-50"
                          >
                            <Icon name="edit" className="h-4 w-4" />
                            {t('common.edit') || 'Edit'}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteCategory(category.id)}
                            disabled={deletingCategory}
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

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    {t('expenses.quick_actions_title')}
                  </h2>
                  <p className="text-sm text-gray-500">{t('expenses.quick_actions_subtitle')}</p>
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
                    {t('expenses.top_categories_title')}
                  </h2>
                  <p className="text-sm text-gray-500">{t('expenses.top_categories_subtitle')}</p>
                </div>
              </div>
              <div className="mt-6 space-y-3">
                {summaryStats.topCategories.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-6 text-center text-sm text-gray-500">
                    {t('expenses.top_categories_empty')}
                  </p>
                ) : (
                  summaryStats.topCategories.map((category) => (
                    <div key={category.id} className="flex flex-col gap-2 rounded-2xl border border-gray-100 bg-gray-50/80 p-4">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-sm font-semibold text-gray-800">{category.name}</p>
                          <p className="text-xs text-gray-500">
                            {t(`expenses.category_type.${category.type}`)}
                          </p>
                        </div>
                        <span className="text-sm font-semibold text-rose-600">
                          {formatAmount(category.total, preferences.currency as string)}
                        </span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-white">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-rose-500 to-orange-500"
                          style={{
                            width: `${Math.min(100, Math.max(4, (category.total / (summaryStats.totalAmount || 1)) * 100))}%`,
                          }}
                        />
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>

          <aside className="space-y-6">
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h2 className="text-lg font-semibold text-gray-900">
                {t('expenses.recent_activity_title')}
              </h2>
              <div className="mt-4 space-y-3">
                {summaryStats.recentEntries.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-4 text-sm text-gray-500">
                    {t('expenses.recent_activity_empty')}
                  </p>
                ) : (
                  summaryStats.recentEntries.map((entry: any) => (
                    <div key={entry.id} className="rounded-2xl border border-gray-100 bg-rose-50/80 p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="text-sm font-semibold text-rose-700">
                            {entry.category_name || entry.category || t('expenses.unknown_category')}
                          </p>
                          <p className="text-xs text-rose-600">
                            {entry.date ? formatDate(entry.date) : t('common.not_available')}
                          </p>
                        </div>
                        <span className="text-sm font-semibold text-rose-700">
                          {formatAmount(entry.amount || 0, entry.currency || preferences.currency)}
                        </span>
                      </div>
                      {entry.notes && (
                        <p className="mt-2 text-xs text-rose-600 line-clamp-2">{entry.notes}</p>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          </aside>
        </section>

        <section className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
              <h2 className="text-lg font-semibold text-gray-900">
                {t('expenses.entries_table_title')}
              </h2>
              <p className="text-sm text-gray-500">{t('expenses.entries_table_subtitle')}</p>
            </div>
          </div>
          <div className="mt-6 overflow-hidden rounded-2xl border border-gray-100">
            <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                    <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('common.date')}
                    </th>
                    <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('expenses.category_name')}
                    </th>
                    <th className="px-6 py-4 text-right text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('expenses.entries_amount')}
                    </th>
                    <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('expenses.entries_currency')}
                    </th>
                    <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('expenses.entries_notes')}
                    </th>
                    <th className="px-6 py-4 text-right text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('common.actions')}
                    </th>
              </tr>
            </thead>
                <tbody className="divide-y divide-gray-100 bg-white">
                  {entries.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-6 py-16 text-center text-sm text-gray-500">
                        {t('expenses.no_entries')}
                      </td>
                    </tr>
                  ) : (
                    entries.map((entry: any) => (
                      <tr key={entry.id} className="transition hover:bg-gray-50">
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                          {entry.date ? formatDate(entry.date) : t('common.not_available')}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-semibold text-gray-700">
                          {entry.category_name || entry.category || t('common.not_available')}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-semibold text-rose-600">
                          {formatAmount(entry.amount || 0, entry.currency || 'USD')}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                          {entry.currency || 'USD'}
                        </td>
                        <td className="px-6 py-4 text-sm text-gray-500">
                          {entry.notes || t('common.not_available')}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-right text-sm">
                          <div className="flex items-center justify-end gap-2">
                            <button
                              type="button"
                              onClick={() => openEntryModal(entry)}
                              className="inline-flex items-center gap-2 rounded-lg border border-blue-200 px-3 py-2 font-semibold text-blue-600 transition hover:border-blue-300 hover:bg-blue-50"
                            >
                              <Icon name="edit" className="h-4 w-4" />
                              {t('common.edit') || 'Edit'}
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDeleteEntry(entry.id)}
                              disabled={deletingEntry}
                              className="inline-flex items-center gap-2 rounded-lg border border-red-200 px-3 py-2 font-semibold text-red-600 transition hover:border-red-300 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                              <Icon name="delete" className="h-4 w-4" />
                              {t('common.delete') || 'Delete'}
                            </button>
                          </div>
                        </td>
                </tr>
                    ))
                  )}
            </tbody>
          </table>
        </div>
      </div>
        </section>

        <Modal
          isOpen={showCategoryModal}
          onClose={closeCategoryModal}
          title={editingCategoryId ? (t('expenses.edit_category') || t('expenses.add_category')) : t('expenses.add_category')}
          size="md"
        >
          <form onSubmit={handleSubmitCategory} className="space-y-6">
              <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('expenses.category_name')} <span className="text-red-500">*</span>
              </label>
                <input
                  type="text"
                  value={categoryForm.name}
                  onChange={(e) => setCategoryForm({ ...categoryForm, name: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-red-500 focus:outline-none focus:ring-2 focus:ring-red-500"
                placeholder={t('expenses.category_name_placeholder')}
                  required
                />
              </div>
              <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('expenses.category_type')} <span className="text-red-500">*</span>
              </label>
                <select
                  value={categoryForm.type}
                  onChange={(e) => setCategoryForm({ ...categoryForm, type: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-red-500 focus:outline-none focus:ring-2 focus:ring-red-500"
                >
                <option value="fixed">{t('expenses.category_type.fixed')}</option>
                <option value="variable">{t('expenses.category_type.variable')}</option>
                </select>
              </div>
              <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('expenses.monthly_limit_label')}
              </label>
                <input
                  type="number"
                  value={categoryForm.monthly_limit}
                  onChange={(e) => setCategoryForm({ ...categoryForm, monthly_limit: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-red-500 focus:outline-none focus:ring-2 focus:ring-red-500"
                placeholder="0.00"
                  step="0.01"
                  min="0"
                />
              </div>
            <div className="flex gap-4 border-t border-gray-200 pt-4">
                <button
                  type="submit"
                className="flex-1 rounded-xl bg-gradient-to-r from-orange-600 to-red-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
                >
                {editingCategoryId ? (t('common.save') || t('common.update')) : t('common.create')}
                </button>
                <button
                  type="button"
                  onClick={closeCategoryModal}
                className="flex-1 rounded-xl bg-gray-200 px-6 py-3 font-semibold text-gray-700 transition hover:bg-gray-300"
                >
                {t('common.cancel')}
                </button>
              </div>
            </form>
        </Modal>

        <Modal
          isOpen={showEntryModal}
          onClose={closeEntryModal}
          title={editingEntryId ? (t('expenses.edit_entry') || t('expenses.add_entry')) : t('expenses.add_entry')}
          size="md"
        >
          <form onSubmit={handleSubmitEntry} className="space-y-6">
              <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('expenses.category_name')} <span className="text-red-500">*</span>
              </label>
                <select
                  value={entryForm.category}
                  onChange={(e) => setEntryForm({ ...entryForm, category: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-red-500 focus:outline-none focus:ring-2 focus:ring-red-500"
                  required
                >
                <option value="">{t('expenses.select_category')}</option>
                  {categories.map((category: any) => (
                    <option key={category.id} value={category.id}>
                      {category.name}
                    </option>
                  ))}
                </select>
              </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="mb-2 block text-sm font-semibold text-gray-700">
                  {t('common.amount')} <span className="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  value={entryForm.amount}
                  onChange={(e) => setEntryForm({ ...entryForm, amount: e.target.value })}
                  className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-red-500 focus:outline-none focus:ring-2 focus:ring-red-500"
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
                  value={entryForm.currency || preferences.currency}
                  onChange={(e) => setEntryForm({ ...entryForm, currency: e.target.value })}
                  className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-red-500 focus:outline-none focus:ring-2 focus:ring-red-500"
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
                {t('common.date')} <span className="text-red-500">*</span>
              </label>
              <input
                type="date"
                value={entryForm.date}
                onChange={(e) => setEntryForm({ ...entryForm, date: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-red-500 focus:outline-none focus:ring-2 focus:ring-red-500"
                required
              />
              </div>
              <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">{t('common.notes')}</label>
                <textarea
                  value={entryForm.notes}
                  onChange={(e) => setEntryForm({ ...entryForm, notes: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-red-500 focus:outline-none focus:ring-2 focus:ring-red-500"
                  rows={3}
                placeholder={t('expenses.notes_placeholder')}
                />
              </div>
            <div className="flex gap-4 border-t border-gray-200 pt-4">
                <button
                  type="submit"
                className="flex-1 rounded-xl bg-gradient-to-r from-red-600 to-pink-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
                >
                {editingEntryId ? (t('common.save') || t('common.update')) : t('expenses.add_entry')}
                </button>
                <button
                  type="button"
                  onClick={closeEntryModal}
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
