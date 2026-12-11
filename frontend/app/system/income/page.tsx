'use client';

import { useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { incomeAPI, loadAllPages } from '@/lib/api';
import { CURRENCIES } from '@/lib/currencies';
import { formatAmount, formatDate, groupByCurrency } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import Modal from '@/components/Modal';
import Loading, { SkeletonPage } from '@/components/Loading';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePreferences } from '@/contexts/PreferencesContext';
import { useApi } from '@/hooks/useApi';
import { Icon } from '@/components/Icon';

export default function IncomePage() {
  const router = useRouter();
  const { t } = useLanguage();
  const { preferences } = usePreferences();
  const [sources, setSources] = useState<any[]>([]);
  const [entries, setEntries] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showSourceModal, setShowSourceModal] = useState(false);
  const [showEntryModal, setShowEntryModal] = useState(false);
  const [editingEntryId, setEditingEntryId] = useState<number | null>(null);
  const [editingSourceId, setEditingSourceId] = useState<number | null>(null);
  const [ledgerSummary, setLedgerSummary] = useState<{ total: string; month_to_date: string } | null>(null);

  const summaryStats = useMemo(() => {
    const totalEntries = entries.length;
    const totalSources = sources.length;
    // Group entries by currency so we never sum across different currencies.
    const amountByCurrency = groupByCurrency(entries, 'amount', { preferredCurrency: preferences.currency });
    // Exposed total is the preferred-currency bucket only (currency-consistent).
    const nativeEntries = entries.filter((entry: any) => entry.currency === preferences.currency);
    const totalAmount = ledgerSummary ? Number(ledgerSummary.total) : amountByCurrency.preferred.total;
    const monthValue = ledgerSummary ? Number(ledgerSummary.month_to_date) : 0;

    const categoryBreakdown = sources.reduce<Record<string, { count: number; total: number }>>(
      (acc, source: any) => {
        const type = (source.type ?? 'other').toLowerCase();
        if (!acc[type]) {
          acc[type] = { count: 0, total: 0 };
        }
        acc[type].count += 1;
        const sourceTotal = nativeEntries
          .filter((entry: any) => entry.source === source.id || entry.source_name === source.name)
          .reduce((sum, entry: any) => sum + Number(entry.amount ?? 0), 0);
        acc[type].total += sourceTotal;
        return acc;
      },
      {}
    );

    const recentEntries = [...entries]
      .filter((entry) => entry.date)
      .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
      .slice(0, 6);

    return {
      totalEntries,
      totalSources,
      totalAmount,
      amountByCurrency,
      monthValue,
      categoryBreakdown,
      recentEntries,
    };
  }, [entries, sources, preferences.currency]);

  const [sourceForm, setSourceForm] = useState({
    name: '',
    type: 'salary',
    currency: preferences.currency || 'USD',
  });
  const [entryForm, setEntryForm] = useState({
    source: '',
    amount: '',
    date: '',
    currency: preferences.currency || 'USD',
    notes: '',
  });

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    setSourceForm((prev) => ({ ...prev, currency: preferences.currency || prev.currency }));
    if (!editingEntryId) {
      setEntryForm((prev) => ({ ...prev, currency: preferences.currency || prev.currency }));
    }
  }, [preferences.currency, editingEntryId]);

  const { execute: deleteEntry, loading: deletingEntry } = useApi({
    showErrorToast: true,
    showSuccessToast: true,
    successMessage: t('messages.success.deleted'),
  });

  const { execute: deleteSource, loading: deletingSource } = useApi({
    showErrorToast: true,
    showSuccessToast: true,
    successMessage: t('messages.success.deleted'),
  });

  const loadData = async () => {
    try {
      const [groups, records, summary] = await Promise.all([
        loadAllPages<any>((page) => incomeAPI.sources.list({ page })),
        loadAllPages<any>((page) => incomeAPI.entries.list({ page })),
        incomeAPI.entries.summary().then((response) => response.data).catch(() => null),
      ]);
      setSources(groups);
      setEntries(records);
      setLedgerSummary(summary);
    } catch (error: any) {
      console.error('Error loading income data:', error);
      setSources([]);
      setEntries([]);
    } finally {
      setLoading(false);
    }
  };

  const openSourceModal = (source?: any) => {
    if (source) {
      setEditingSourceId(source.id ?? null);
      setSourceForm({
        name: source.name || '',
        type: source.type || 'salary',
        currency: source.currency || preferences.currency || 'USD',
      });
    } else {
      setEditingSourceId(null);
      setSourceForm({ name: '', type: 'salary', currency: preferences.currency || 'USD' });
    }
    setShowSourceModal(true);
  };

  const closeSourceModal = () => {
    setShowSourceModal(false);
    setEditingSourceId(null);
    setSourceForm({ name: '', type: 'salary', currency: preferences.currency || 'USD' });
  };

  const handleSubmitSource = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingSourceId) {
        await incomeAPI.sources.update(editingSourceId, sourceForm);
      } else {
        await incomeAPI.sources.create(sourceForm);
      }
      closeSourceModal();
      loadData();
    } catch (error: any) {
      console.error('Error saving source:', error);
      alert(error.message || 'Failed to save source');
    }
  };

  const handleDeleteSource = async (id: number) => {
    const confirmMsg = t('income.sources.delete_confirm');
    if (!confirm(confirmMsg !== 'income.sources.delete_confirm' ? confirmMsg : t('common.confirm_delete'))) {
      return;
    }

    try {
      await deleteSource(() => incomeAPI.sources.delete(id));
      loadData();
    } catch (error) {
      console.error('Error deleting source:', error);
    }
  };

  const resetEntryForm = () => {
    setEntryForm({
      source: '',
      amount: '',
      date: '',
      currency: preferences.currency || 'USD',
      notes: '',
    });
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
        source: entry.source !== undefined && entry.source !== null ? String(entry.source) : '',
        amount: entry.amount !== undefined && entry.amount !== null ? String(entry.amount) : '',
        date: toDateInputValue(entry.date),
        currency: entry.currency || preferences.currency || 'USD',
        notes: entry.notes || '',
      });
    } else {
      setEditingEntryId(null);
      resetEntryForm();
    }
    setShowEntryModal(true);
  };

  const closeEntryModal = () => {
    setShowEntryModal(false);
    setEditingEntryId(null);
    resetEntryForm();
  };

  const handleSubmitEntry = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const amountValue = Number(entryForm.amount);
      const sourceId = Number(entryForm.source);

      if (Number.isNaN(amountValue) || amountValue < 0) {
        alert(t('income.error_invalid_amount'));
        return;
      }

      if (Number.isNaN(sourceId)) {
        alert(t('income.error_invalid_source'));
        return;
      }

      const payload = {
        ...entryForm,
        amount: amountValue,
        source: sourceId,
      };

      if (editingEntryId) {
        await incomeAPI.entries.update(editingEntryId, payload);
      } else {
        await incomeAPI.entries.create(payload);
      }

      closeEntryModal();
      loadData();
    } catch (error: any) {
      console.error('Error creating entry:', error);
      alert(error.message || 'Failed to create entry');
    }
  };

  const handleDeleteEntry = async (id: number) => {
    const confirmMsg = t('income.entries.delete_confirm');
    if (!confirm(confirmMsg !== 'income.entries.delete_confirm' ? confirmMsg : t('common.confirm_delete'))) {
      return;
    }

    try {
      await deleteEntry(() => incomeAPI.entries.delete(id));
      loadData();
    } catch (error) {
      console.error('Error deleting entry:', error);
    }
  };

  const getTypeIcon = (type: string) => {
    const icons: Record<string, string> = {
      salary: 'salary',
      freelance: 'freelance',
      investment: 'investment',
      business: 'business',
      other: 'cash',
    };
    return icons[type] || 'cash';
  };

  if (loading) {
    return <SkeletonPage />;
  }

  return (
    <ErrorBoundary>
      <div className="mx-auto max-w-7xl px-4 py-10 space-y-10">
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-sky-900 via-blue-900 to-indigo-900 p-8 text-white shadow-2xl">
          <div className="absolute inset-0 opacity-50" style={{ backgroundImage: 'radial-gradient(circle at top left, rgba(56,189,248,0.35), transparent 35%), radial-gradient(circle at bottom right, rgba(99,102,241,0.35), transparent 45%)' }} />
          <div className="relative z-10 grid gap-8 lg:grid-cols-[2fr_1fr]">
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-sky-100">
                {t('income.hero_badge')}
              </div>
              <div className="space-y-3">
                <h1 className="text-4xl font-black leading-tight text-white lg:text-5xl">
                  {t('income.hero_title', { amount: formatAmount(summaryStats.totalAmount, preferences.currency) })}
                </h1>
                <p className="max-w-2xl text-sm text-sky-100 lg:text-base">
                  {t('income.hero_subtitle')}
                </p>
              </div>
              {summaryStats.amountByCurrency.hasMultipleCurrencies && (
                <div className="rounded-2xl bg-amber-500/20 border border-amber-400/30 p-4 backdrop-blur">
                  <p className="flex items-center gap-1 text-xs font-semibold text-amber-100">
                    <Icon name="warning" className="h-4 w-4" /> {t('budget.multiple_currencies_warning')}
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
                  <p className="text-xs font-medium uppercase tracking-wider text-sky-200">
                    {t('income.metric_total_sources')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">
                    {summaryStats.totalSources}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-sky-200">
                    {t('income.metric_total_entries')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">
                    {summaryStats.totalEntries}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur amount-container">
                  <p className="text-xs font-medium uppercase tracking-wider text-sky-200">
                    {t('income.metric_monthly_income')}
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
                  <p className="mt-2 text-xs text-sky-100">
                    {t('income.metric_monthly_income_hint')}
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap gap-3">
          <button
            onClick={() => openSourceModal()}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white px-5 py-3 font-semibold text-slate-900 shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
          >
                  <Icon name="add" className="h-5 w-5" />
                  {t('income.add_source')}
          </button>
          <button
            onClick={() => openEntryModal()}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white/10 px-5 py-3 font-semibold text-white shadow-lg backdrop-blur transition hover:-translate-y-0.5 hover:bg-white/20"
          >
                  <Icon name="invoices" className="h-5 w-5" />
                  {t('income.add_entry')}
          </button>
        </div>
      </div>
            <div className="grid gap-4">
              <div className="rounded-2xl bg-white/10 p-5 backdrop-blur">
                <p className="text-xs font-semibold uppercase tracking-wider text-sky-200">
                  {t('income.metric_recent_flow')}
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
                <p className="mt-2 text-xs text-sky-100">
                  {summaryStats.recentEntries.length
                    ? t('income.metric_last_entry', {
                        date: summaryStats.recentEntries[0].date
                          ? formatDate(summaryStats.recentEntries[0].date)
                          : t('common.not_available'),
                      })
                    : t('income.metric_last_entry_empty')}
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="grid gap-6 xl:grid-cols-[minmax(0,2.1fr)_minmax(0,1fr)]">
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {Object.entries(summaryStats.categoryBreakdown).map(([key, value]) => (
                <div key={key} className="rounded-2xl border border-gray-100 bg-white p-5 shadow-lg">
                  <p className="text-xs font-semibold uppercase tracking-widest text-gray-400">
                    {t(`income.source_type.${key}`)}
                  </p>
                  <p className="mt-2 text-2xl font-bold text-gray-900">{value.count}</p>
                  <p className="mt-1 text-xs text-gray-500">
                    {t('income.category_total', { amount: formatAmount(value.total, preferences.currency) })}
                  </p>
            </div>
          ))}
        </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    {t('income.sources_overview_title')}
                  </h2>
                  <p className="text-sm text-gray-500">
                    {t('income.sources_overview_subtitle')}
                  </p>
                </div>
              </div>
              {sources.length === 0 ? (
                <div className="mt-8 rounded-2xl border border-dashed border-gray-200 bg-gray-50/80 p-8 text-center text-sm text-gray-500">
                  {t('income.no_sources')}
                </div>
              ) : (
                <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
                  {sources.map((source: any) => {
                    const normalizedType = (source.type || 'other').toLowerCase();
                    const typeKey = `income.source_type.${normalizedType}`;
                    const totalFromSource = entries
                      .filter((entry: any) => entry.source === source.id || entry.source_name === source.name)
                      .reduce((sum, entry: any) => sum + Number(entry.amount ?? 0), 0);

                    return (
                      <div key={source.id} className="rounded-2xl border border-gray-100 bg-gradient-to-br from-sky-50 to-indigo-50 p-5 shadow-lg">
                        <div className="flex items-start justify-between">
                          <div className="flex items-center gap-3">
                            <Icon name={getTypeIcon(source.type)} className="h-8 w-8 text-gray-700" />
                            <div>
                              <h3 className="text-lg font-semibold text-gray-900">{source.name}</h3>
                              <p className="text-xs text-gray-500">{t(typeKey)}</p>
                            </div>
                          </div>
                          <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-gray-700">
                            {source.currency || 'USD'}
                          </span>
                        </div>
                        <div className="mt-6 space-y-2 text-sm text-gray-500">
                          <div className="flex items-center justify-between">
                            <span>{t('income.category_total', { amount: formatAmount(totalFromSource, source.currency || preferences.currency) })}</span>
                          </div>
                          <div className="flex items-center justify-between text-xs">
                            <span>{t('income.metric_total_entries')}</span>
                            <span>{entries.filter((entry: any) => entry.source === source.id || entry.source_name === source.name).length}</span>
                          </div>
                        </div>
                        <div className="mt-4 flex items-center gap-2 border-t border-gray-200 pt-4">
                          <button
                            type="button"
                            onClick={() => openSourceModal(source)}
                            className="flex-1 inline-flex items-center justify-center gap-2 rounded-lg border border-blue-200 px-3 py-2 text-xs font-semibold text-blue-600 transition hover:border-blue-300 hover:bg-blue-50"
                          >
                            <Icon name="edit" className="h-4 w-4" />
                            {t('common.edit') || 'Edit'}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteSource(source.id)}
                            disabled={deletingSource}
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
                    {t('income.quick_actions_title')}
                  </h2>
                  <p className="text-sm text-gray-500">{t('income.quick_actions_subtitle')}</p>
                </div>
              </div>
              <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <button
                  onClick={() => openSourceModal()}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="pin" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">{t('income.quick_action.add_source')}</p>
                    <p className="text-xs text-white/80">{t('income.quick_action.add_source_hint')}</p>
                  </div>
                  <div className="absolute inset-0 opacity-0 transition group-hover:opacity-20" style={{ backgroundImage: 'radial-gradient(circle at top right, white, transparent 55%)' }} />
                </button>
                <button
                  onClick={() => openEntryModal()}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="note" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">{t('income.quick_action.add_entry')}</p>
                    <p className="text-xs text-white/80">{t('income.quick_action.add_entry_hint')}</p>
                  </div>
                  <div className="absolute inset-0 opacity-0 transition group-hover:opacity-20" style={{ backgroundImage: 'radial-gradient(circle at top right, white, transparent 55%)' }} />
                </button>
                <button
                  onClick={() => router.push('/reports')}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-purple-500 to-pink-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="chart" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">{t('income.quick_action.view_reports')}</p>
                    <p className="text-xs text-white/80">{t('income.quick_action.view_reports_hint')}</p>
                  </div>
                  <div className="absolute inset-0 opacity-0 transition group-hover:opacity-20" style={{ backgroundImage: 'radial-gradient(circle at top right, white, transparent 55%)' }} />
                </button>
                <button
                  onClick={() => router.push('/goals')}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-amber-500 to-orange-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="goals" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">{t('income.quick_action.manage_goals')}</p>
                    <p className="text-xs text-white/80">{t('income.quick_action.manage_goals_hint')}</p>
                  </div>
                  <div className="absolute inset-0 opacity-0 transition group-hover:opacity-20" style={{ backgroundImage: 'radial-gradient(circle at top right, white, transparent 55%)' }} />
                </button>
              </div>
        </div>
      </div>

          <aside className="space-y-6">
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h2 className="text-lg font-semibold text-gray-900">
                {t('income.recent_activity_title')}
              </h2>
              <div className="mt-4 space-y-3">
                {summaryStats.recentEntries.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-4 text-sm text-gray-500">
                    {t('income.recent_activity_empty')}
                  </p>
                ) : (
                  summaryStats.recentEntries.map((entry: any) => (
                    <div key={entry.id} className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="text-sm font-semibold text-gray-800">
                            {entry.source_name || entry.source || t('income.unknown_source')}
                          </p>
                          <p className="text-xs text-gray-500">
                            {entry.date ? formatDate(entry.date) : t('common.not_available')}
                          </p>
                        </div>
                        <span className="text-sm font-semibold text-emerald-600">
                          {formatAmount(entry.amount || 0, entry.currency || preferences.currency)}
                        </span>
                      </div>
                      {entry.notes && (
                        <p className="mt-2 text-xs text-gray-500 line-clamp-2">{entry.notes}</p>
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
                {t('income.entries_table_title')}
              </h2>
              <p className="text-sm text-gray-500">{t('income.entries_table_subtitle')}</p>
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
                      {t('income.source_name')}
                    </th>
                    <th className="px-6 py-4 text-right text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('income.entries_amount')}
                    </th>
                    <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('income.entries_currency')}
                    </th>
                    <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('income.entries_notes')}
                    </th>
                    <th className="px-6 py-4 text-right text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {t('income.entries_actions')}
                    </th>
              </tr>
            </thead>
                <tbody className="divide-y divide-gray-100 bg-white">
                  {entries.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-6 py-16 text-center text-sm text-gray-500">
                        {t('income.no_entries')}
                      </td>
                    </tr>
                  ) : (
                    entries.map((entry: any) => (
                      <tr key={entry.id} className="transition hover:bg-gray-50">
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                          {entry.date ? formatDate(entry.date) : t('common.not_available')}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-semibold text-gray-700">
                          {entry.source_name || entry.source || t('common.not_available')}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-semibold text-emerald-600">
                          {formatAmount(entry.amount || 0, entry.currency || preferences.currency)}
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
                              {t('common.edit') || t('income.entries_edit')}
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
        isOpen={showSourceModal}
        onClose={closeSourceModal}
          title={editingSourceId ? t('income.edit_source') || t('income.add_source') : t('income.add_source')}
        size="md"
      >
        <form onSubmit={handleSubmitSource} className="space-y-6">
          <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('income.source_name')} <span className="text-red-500">*</span>
              </label>
            <input
              type="text"
              value={sourceForm.name}
              onChange={(e) => setSourceForm({ ...sourceForm, name: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                placeholder={t('income.source_name_placeholder')}
              required
            />
          </div>
          <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('income.source_type')} <span className="text-red-500">*</span>
              </label>
            <select
              value={sourceForm.type}
              onChange={(e) => setSourceForm({ ...sourceForm, type: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            >
                <option value="salary">{t('income.source_type.salary')}</option>
                <option value="freelance">{t('income.source_type.freelance')}</option>
                <option value="investment">{t('income.source_type.investment')}</option>
                <option value="business">{t('income.source_type.business')}</option>
                <option value="other">{t('income.source_type.other')}</option>
            </select>
          </div>
          <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('common.currency')} <span className="text-red-500">*</span>
              </label>
            <select
              value={sourceForm.currency}
              onChange={(e) => setSourceForm({ ...sourceForm, currency: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            >
              {CURRENCIES.map((currency) => (
                <option key={currency.code} value={currency.code}>
                  {currency.name}
                </option>
              ))}
            </select>
          </div>
            <div className="flex gap-4 border-t border-gray-200 pt-4">
            <button
              type="submit"
                className="flex-1 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
            >
                {editingSourceId ? (t('common.save') || t('common.update')) : t('common.create')}
            </button>
            <button
              type="button"
              onClick={closeSourceModal}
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
        title={editingEntryId ? t('income.edit_entry') : t('income.add_entry')}
        size="md"
      >
        <form onSubmit={handleSubmitEntry} className="space-y-6">
          <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">
                {t('income.source_name')} <span className="text-red-500">*</span>
              </label>
            <select
              value={entryForm.source}
              onChange={(e) => setEntryForm({ ...entryForm, source: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            >
                <option value="">{t('income.select_source')}</option>
              {sources.map((source: any) => (
                <option key={source.id} value={source.id}>
                  {source.name}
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
                  className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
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
                value={entryForm.currency}
                onChange={(e) => setEntryForm({ ...entryForm, currency: e.target.value })}
                  className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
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
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            />
          </div>
          <div>
              <label className="mb-2 block text-sm font-semibold text-gray-700">{t('common.notes')}</label>
            <textarea
              value={entryForm.notes}
              onChange={(e) => setEntryForm({ ...entryForm, notes: e.target.value })}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              rows={3}
                placeholder={t('income.notes_placeholder')}
            />
          </div>
          <div className="flex gap-4 border-t border-gray-200 pt-4">
            <button
              type="submit"
              className="flex-1 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
            >
              {editingEntryId ? t('income.save_entry') : t('income.add_entry')}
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
