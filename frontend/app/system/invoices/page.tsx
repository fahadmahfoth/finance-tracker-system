'use client';

import { useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { invoicesAPI, loadAllPages } from '@/lib/api';
import { formatAmount, formatDate, formatNumber, groupByCurrency } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { CURRENCIES } from '@/lib/currencies';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import Modal from '@/components/Modal';
import Loading from '@/components/Loading';
import { useLanguage } from '@/contexts/LanguageContext';
import { useFeedback } from '@/hooks/useFeedback';
import { usePreferences } from '@/contexts/PreferencesContext';
import { useApi } from '@/hooks/useApi';
import { Icon } from '@/components/Icon';

export default function InvoicesPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const { notifyError } = useFeedback();
  const { preferences } = usePreferences();
  const [invoices, setInvoices] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [editingInvoiceId, setEditingInvoiceId] = useState<number | null>(null);
  const [formData, setFormData] = useState({
    invoice_number: '',
    client_name: '',
    client_email: '',
    client_address: '',
    amount: '',
    currency: preferences.currency || 'USD',
    tax_percentage: '0',
    discount_percentage: '0',
    issue_date: '',
    due_date: '',
    notes: '',
    items: [],
  });

  useEffect(() => {
    loadInvoicesList();
  }, []);

  const { execute: deleteInvoice, loading: deletingInvoice } = useApi({
    showErrorToast: true,
    showSuccessToast: true,
    successMessage: t('messages.success.deleted'),
  });

  const [ledgerSummary, setLedgerSummary] = useState<{
    currency: string; total: string; paid: string; outstanding: string;
    statuses: Record<string, { count: number; total: string }>;
    clients: { name: string; count: number; total: string }[];
  } | null>(null);

  const loadInvoicesList = async () => {
    try {
      const [records, summary] = await Promise.all([
        loadAllPages<any>((page) => invoicesAPI.list({ page })),
        invoicesAPI.summary().then(({ data }) => data).catch(() => null),
      ]);
      setInvoices(records);
      setLedgerSummary(summary);
    } catch (error: any) {
      console.error('Error loading invoices:', error);
      setInvoices([]);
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

  const openInvoiceModal = (invoice?: any) => {
    if (invoice) {
      setEditingInvoiceId(invoice.id ?? null);
      setFormData({
        invoice_number: invoice.invoice_number || '',
        client_name: invoice.client_name || '',
        client_email: invoice.client_email || '',
        client_address: invoice.client_address || '',
        amount: invoice.amount ? String(invoice.amount) : '',
        currency: invoice.currency || preferences.currency || 'USD',
        tax_percentage: invoice.tax_percentage ? String(invoice.tax_percentage) : '0',
        discount_percentage: invoice.discount_percentage ? String(invoice.discount_percentage) : '0',
        issue_date: toDateInputValue(invoice.issue_date),
        due_date: toDateInputValue(invoice.due_date),
        notes: invoice.notes || '',
        items: invoice.items || [],
      });
    } else {
      setEditingInvoiceId(null);
      setFormData({
        invoice_number: '',
        client_name: '',
        client_email: '',
        client_address: '',
        amount: '',
        currency: preferences.currency || 'USD',
        tax_percentage: '0',
        discount_percentage: '0',
        issue_date: '',
        due_date: '',
        notes: '',
        items: [],
      });
    }
    setShowModal(true);
  };

  const closeInvoiceModal = () => {
    setShowModal(false);
    setEditingInvoiceId(null);
    setFormData({
      invoice_number: '',
      client_name: '',
      client_email: '',
      client_address: '',
      amount: '',
      currency: preferences.currency || 'USD',
      tax_percentage: '0',
      discount_percentage: '0',
      issue_date: '',
      due_date: '',
      notes: '',
      items: [],
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const payload = {
        ...formData,
        amount: parseFloat(formData.amount || '0'),
        tax_percentage: parseFloat(formData.tax_percentage || '0'),
        discount_percentage: parseFloat(formData.discount_percentage || '0'),
      };
      if (editingInvoiceId) {
        await invoicesAPI.update(editingInvoiceId, payload);
      } else {
        await invoicesAPI.create(payload);
      }
      closeInvoiceModal();
      loadInvoicesList();
    } catch (error: any) {
      console.error('Error saving invoice:', error);
      alert(error.message || t('messages.error.generic'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDeleteInvoice = async (id: number) => {
    const confirmMsg = t('invoices.delete_confirm');
    if (!confirm(confirmMsg !== 'invoices.delete_confirm' ? confirmMsg : t('common.confirm_delete'))) {
      return;
    }

    try {
      await deleteInvoice(() => invoicesAPI.delete(id));
      loadInvoicesList();
    } catch (error) {
      console.error('Error deleting invoice:', error);
    }
  };

  const handleMarkPaid = async (id: number) => {
    if (!confirm(t('invoices.confirm_mark_paid'))) {
      return;
    }
    try {
      await invoicesAPI.markPaid(id);
      loadInvoicesList();
    } catch (error: any) {
      console.error('Error marking invoice as paid:', error);
      alert(error.message || t('messages.error.generic'));
    }
  };

  const getStatusBadge = (status: string) => {
    const styles = {
      paid: 'bg-green-100 text-green-800 border-green-200',
      overdue: 'bg-red-100 text-red-800 border-red-200',
      sent: 'bg-blue-100 text-blue-800 border-blue-200',
      draft: 'bg-gray-100 text-gray-800 border-gray-200',
    };
    return styles[status as keyof typeof styles] || styles.draft;
  };

  const summaryStats = useMemo(() => {
    const totalInvoices = invoices.length;
    const preferredCurrency = preferences.currency || 'USD';
    // Normalize the effective amount then group by currency so we never sum across currencies.
    const invoicesWithAmount = invoices.map((invoice: any) => ({
      ...invoice,
      _amount: Number(invoice.total_amount ?? invoice.amount ?? 0),
    }));
    const amountByCurrency = groupByCurrency(invoicesWithAmount, '_amount', { preferredCurrency });
    // All exposed money totals are preferred-currency only (currency-consistent).
    const totalAmount = ledgerSummary ? Number(ledgerSummary.total) : amountByCurrency.preferred.total;
    const invoicesInPreferred = invoices.filter(
      (invoice: any) => (invoice.currency || preferredCurrency) === preferredCurrency
    );
    const totalPaid = ledgerSummary ? Number(ledgerSummary.paid) : invoicesInPreferred
      .filter((invoice: any) => (invoice.status ?? '').toLowerCase() === 'paid')
      .reduce((sum, invoice: any) => sum + Number(invoice.total_amount ?? invoice.amount ?? 0), 0);
    const outstanding = ledgerSummary ? Number(ledgerSummary.outstanding) : invoicesInPreferred
      .filter((invoice: any) => ['sent', 'overdue'].includes(invoice.status))
      .reduce((sum, invoice: any) => sum + Number(invoice.total_amount ?? invoice.amount ?? 0), 0);
    const overdueInvoices = invoices.filter((invoice: any) => invoice.is_overdue || (invoice.status ?? '').toLowerCase() === 'overdue');
    const overdueAmount = invoicesInPreferred
      .filter((invoice: any) => invoice.is_overdue || (invoice.status ?? '').toLowerCase() === 'overdue')
      .reduce((sum, invoice: any) => sum + Number(invoice.total_amount ?? invoice.amount ?? 0), 0);

    const statusCounts = invoices.reduce<Record<string, { count: number; total: number }>>((acc, invoice: any) => {
      const status = invoice.is_overdue ? 'overdue' : (invoice.status ?? 'draft').toLowerCase();
      if (!acc[status]) {
        acc[status] = { count: 0, total: 0 };
      }
      acc[status].count += 1;
      if (invoice.currency === preferredCurrency) acc[status].total += Number(invoice.total_amount ?? invoice.amount ?? 0);
      return acc;
    }, {});

    const clientTotals = invoicesInPreferred.reduce<Record<string, { total: number; count: number; currency: string }>>(
      (acc, invoice: any) => {
        const key = invoice.client_name || t('invoices.unknown_client');
        if (!acc[key]) {
          acc[key] = { total: 0, count: 0, currency: invoice.currency || 'USD' };
        }
        acc[key].total += Number(invoice.total_amount ?? invoice.amount ?? 0);
        acc[key].count += 1;
        return acc;
      },
      {}
    );

    const topClients = ledgerSummary
      ? ledgerSummary.clients.map((client) => ({ ...client, total: Number(client.total), currency: ledgerSummary.currency }))
      : Object.entries(clientTotals)
      .map(([name, info]) => ({ name, ...info }))
      .sort((a, b) => b.total - a.total)
      .slice(0, 5);

    const recentInvoices = [...invoices]
      .filter((invoice) => invoice.issue_date)
      .sort((a, b) => new Date(b.issue_date).getTime() - new Date(a.issue_date).getTime())
      .slice(0, 6);

    return {
      totalInvoices,
      totalAmount,
      amountByCurrency,
      totalPaid,
      outstanding,
      overdueCount: overdueInvoices.length,
      overdueAmount,
      statusCounts: ledgerSummary ? Object.fromEntries(Object.entries(ledgerSummary.statuses).map(([key, value]) => [key, { ...value, total: Number(value.total) }])) : statusCounts,
      topClients,
      recentInvoices,
    };
  }, [invoices, t, preferences.currency, ledgerSummary]);

  const displayCurrency = preferences.currency || 'USD';

  const metricCards = useMemo(
    () => [
      {
        key: 'totalAmount',
        title: t('invoices.metric_total_amount'),
        value: formatAmount(summaryStats.totalAmount || 0, displayCurrency),
        hint: t('invoices.metric_total_amount_hint'),
        accent: 'from-blue-500/30 to-blue-500/0',
      },
      {
        key: 'outstanding',
        title: t('invoices.metric_outstanding'),
        value: formatAmount(summaryStats.outstanding || 0, displayCurrency),
        hint: t('invoices.metric_outstanding_hint'),
        accent: 'from-amber-500/30 to-amber-500/0',
      },
      {
        key: 'paid',
        title: t('invoices.metric_paid'),
        value: formatAmount(summaryStats.totalPaid || 0, displayCurrency),
        hint: t('invoices.metric_paid_hint'),
        accent: 'from-emerald-500/30 to-emerald-500/0',
      },
      {
        key: 'overdue',
        title: t('invoices.metric_overdue'),
        value: formatNumber(summaryStats.overdueCount),
        hint: t('invoices.metric_overdue_hint'),
        accent: 'from-rose-500/30 to-rose-500/0',
        extra: formatAmount(summaryStats.overdueAmount || 0, displayCurrency),
      },
    ],
    [formatNumber, displayCurrency, summaryStats, t]
  );

  const statusEntries = useMemo(() => {
    const order = ['paid', 'sent', 'draft', 'overdue'];
    return order.map((status) => {
      const data = summaryStats.statusCounts[status] || { count: 0, total: 0 };
      const percentage = summaryStats.totalInvoices
        ? Math.round((data.count / summaryStats.totalInvoices) * 100)
        : 0;
      return {
        status,
        label: t(`invoices.status.${status}`),
        count: data.count,
        total: data.total,
        percentage,
        formattedTotal: formatAmount(data.total || 0, displayCurrency),
      };
    });
  }, [displayCurrency, summaryStats, t]);

  const hasStatusData = statusEntries.some((entry) => entry.count > 0);
  const hasTopClients = summaryStats.topClients.length > 0;
  const hasRecentInvoices = summaryStats.recentInvoices.length > 0;

  const quickActions = useMemo(
    () => [
      {
        title: t('invoices.quick_action.new_invoice'),
        description: t('invoices.quick_action.new_invoice_hint'),
        accent: 'from-blue-600 to-indigo-600',
        icon: 'add',
        onClick: () => {
          openInvoiceModal();
        },
      },
      {
        title: t('invoices.quick_action.view_reports'),
        description: t('invoices.quick_action.view_reports_hint'),
        accent: 'from-purple-500 to-pink-500',
        icon: 'reports',
        onClick: () => router.push('/reports'),
      },
      {
        title: t('invoices.quick_action.sync_income'),
        description: t('invoices.quick_action.sync_income_hint'),
        accent: 'from-emerald-500 to-teal-500',
        icon: 'income',
        onClick: () => router.push('/income'),
      },
      {
        title: t('invoices.quick_action.manage_clients'),
        description: t('invoices.quick_action.manage_clients_hint'),
        accent: 'from-amber-500 to-orange-500',
        icon: 'users',
        onClick: () => router.push('/notifications'),
      },
    ],
    [router, t]
  );

  const totalInvoicesLabel = formatNumber(summaryStats.totalInvoices);

  if (loading) {
    return <Loading />;
  }

  return (
    <ErrorBoundary>
      <div className="container mx-auto px-4 py-10 max-w-7xl space-y-12">
        {/* Hero Section */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 text-white p-10">
          <div className="absolute inset-0 opacity-20">
            <div className="absolute -top-32 -right-24 h-72 w-72 rounded-full bg-white/20 blur-3xl" />
            <div className="absolute -bottom-20 left-1/3 h-64 w-64 rounded-full bg-blue-400/20 blur-3xl" />
          </div>
          <div className="relative z-10 flex flex-col gap-10 lg:flex-row lg:items-start">
            <div className="flex-1">
              <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-2 text-sm font-semibold uppercase tracking-wide text-white/90">
                {t('invoices.hero_badge')}
              </span>
              <h1 className="mt-6 text-4xl font-bold leading-tight lg:text-5xl">
                {t('invoices.hero_title', { count: totalInvoicesLabel })}
              </h1>
              <p className="mt-4 max-w-2xl text-lg text-white/80">
                {t('invoices.hero_subtitle')}
              </p>
              {summaryStats.amountByCurrency.hasMultipleCurrencies && (
                <div className="mt-6 max-w-md rounded-2xl bg-amber-500/20 border border-amber-400/30 p-4 backdrop-blur">
                  <p className="flex items-center gap-1 text-xs font-semibold text-amber-100">
                    <Icon name="warning" className="h-3.5 w-3.5" /> {t('budget.multiple_currencies_warning')}
                  </p>
                  <p className="mt-1 text-xs text-amber-200">
                    {t('budget.multiple_currencies_hint', {
                      count: summaryStats.amountByCurrency.preferred.count,
                      total: summaryStats.totalInvoices,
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
              <div className="mt-8 flex flex-wrap gap-4">
                <button
                  onClick={() => openInvoiceModal()}
                  className="rounded-xl bg-white px-6 py-3 font-semibold text-blue-700 shadow-lg transition-all duration-200 hover:shadow-xl"
                >
                  {t('invoices.hero_primary_cta')}
                </button>
                <button
                  onClick={() => router.push('/reports')}
                  className="rounded-xl border border-white/40 bg-white/10 px-6 py-3 font-semibold text-white transition-all duration-200 hover:bg-white/20"
                >
                  {t('invoices.hero_secondary_cta')}
                </button>
              </div>
            </div>
            <div className="w-full max-w-sm space-y-4 rounded-2xl border border-white/20 bg-white/10 p-6 backdrop-blur-sm">
              {[
                {
                  label: t('invoices.metric_total_amount'),
                  value: formatAmount(summaryStats.totalAmount || 0, displayCurrency),
                  hint: t('invoices.metric_total_amount_hint'),
                },
                {
                  label: t('invoices.metric_outstanding'),
                  value: formatAmount(summaryStats.outstanding || 0, displayCurrency),
                  hint: t('invoices.metric_outstanding_hint'),
                },
                {
                  label: t('invoices.metric_paid'),
                  value: formatAmount(summaryStats.totalPaid || 0, displayCurrency),
                  hint: t('invoices.metric_paid_hint'),
                },
              ].map((item, idx) => (
                <div key={item.label} className="border-b border-white/15 pb-4 last:border-none last:pb-0 amount-container">
                  <p className="text-sm text-white/70">{item.label}</p>
                  <div className="mt-2 min-w-0">
                    <AmountDisplay
                      amount={idx === 0 ? summaryStats.totalAmount || 0 : idx === 1 ? summaryStats.outstanding || 0 : summaryStats.totalPaid || 0}
                      currency={displayCurrency}
                      size="lg"
                      threshold={displayCurrency === 'IQD' ? 1000 : 1000000}
                      className="text-white"
                    />
                  </div>
                  <p className="mt-1 text-xs text-white/60">{item.hint}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Metric Cards */}
        <section>
          <div className="grid gap-6 sm:grid-cols-2 xl:grid-cols-4">
            {metricCards.map((metric) => (
              <div
                key={metric.key}
                className="relative overflow-hidden rounded-2xl border border-gray-100 bg-white p-6 shadow-lg"
              >
                <div className={`absolute inset-0 bg-gradient-to-br ${metric.accent}`} />
                <div className="relative z-10 space-y-3 amount-container">
                  <p className="text-sm font-medium text-gray-500">{metric.title}</p>
                  <div className="min-w-0">
                    {metric.key === 'totalAmount' || metric.key === 'outstanding' || metric.key === 'paid' ? (
                      <AmountDisplay
                        amount={metric.key === 'totalAmount' ? summaryStats.totalAmount || 0 : metric.key === 'outstanding' ? summaryStats.outstanding || 0 : summaryStats.totalPaid || 0}
                        currency={displayCurrency}
                        size="xl"
                        threshold={displayCurrency === 'IQD' ? 1000 : 1000000}
                        className="text-gray-900"
                      />
                    ) : (
                      <p className="text-3xl font-semibold text-gray-900">{metric.value}</p>
                    )}
                  </div>
                  {metric.extra && (
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-gray-600">
                        {t('invoices.metric_overdue_amount_label')}:{' '}
                        <AmountDisplay
                          amount={summaryStats.overdueAmount || 0}
                          currency={displayCurrency}
                          size="sm"
                          threshold={displayCurrency === 'IQD' ? 1000 : 1000000}
                          className="text-gray-600"
                        />
                      </p>
                    </div>
                  )}
                  <p className="text-sm text-gray-500">{metric.hint}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Analytics & Table */}
        <section className="grid grid-cols-1 gap-8 xl:grid-cols-3">
          <div className="space-y-8 xl:col-span-2">
            {/* Quick Actions */}
            <div className="rounded-2xl border border-gray-100 bg-white shadow-lg">
              <div className="flex flex-col gap-6 border-b border-gray-100 px-6 py-6 md:flex-row md:items-center md:justify-between">
                <div>
                  <h2 className="text-2xl font-semibold text-gray-900">{t('invoices.quick_actions_title')}</h2>
                  <p className="mt-2 max-w-2xl text-sm text-gray-500">{t('invoices.quick_actions_subtitle')}</p>
                </div>
        <button
          onClick={() => openInvoiceModal()}
                  className="rounded-xl bg-blue-600 px-5 py-3 font-semibold text-white shadow transition-all duration-200 hover:bg-blue-700"
        >
                  {t('invoices.create_invoice')}
        </button>
              </div>
              <div className="grid grid-cols-1 gap-6 p-6 md:grid-cols-2">
                {quickActions.map((action) => (
                  <button
                    key={action.title}
                    onClick={action.onClick}
                    className="group flex gap-4 rounded-2xl border border-gray-100 bg-gradient-to-br from-white to-gray-50 p-5 text-left transition-all duration-200 hover:border-blue-200 hover:shadow-lg"
                  >
                    <Icon name={action.icon} className="h-7 w-7 shrink-0" />
                    <div>
                      <p className="text-lg font-semibold text-gray-900 transition-colors group-hover:text-blue-700">
                        {action.title}
                      </p>
                      <p className="mt-2 text-sm text-gray-500">{action.description}</p>
                    </div>
                  </button>
                ))}
              </div>
      </div>

            {/* Invoices Table */}
            <div className="overflow-hidden rounded-2xl border border-gray-100 bg-white shadow-lg">
              <div className="flex flex-col gap-4 border-b border-gray-100 px-6 py-6 md:flex-row md:items-end md:justify-between">
                <div>
                  <h2 className="text-2xl font-semibold text-gray-900">{t('invoices.table_title')}</h2>
                  <p className="mt-2 text-sm text-gray-500">{t('invoices.table_subtitle')}</p>
                </div>
                <div className="text-sm text-gray-500">
                  {t('invoices.table_summary', { count: totalInvoicesLabel })}
                </div>
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full">
                  <thead className="bg-gradient-to-r from-gray-50 to-gray-100">
            <tr>
                      <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
                        {t('invoices.invoice_number_short')}
                      </th>
                      <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
                        {t('invoices.client')}
                      </th>
                      <th className="px-6 py-4 text-right text-xs font-semibold uppercase tracking-wider text-gray-600">
                        {t('common.amount')}
                      </th>
                      <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
                        {t('common.status')}
                      </th>
                      <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
                        {t('invoices.issue_date')}
                      </th>
                      <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
                        {t('invoices.due_date')}
                      </th>
                      <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
                        {t('common.actions')}
                      </th>
            </tr>
          </thead>
                  <tbody className="divide-y divide-gray-100 bg-white">
                    {invoices.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="px-6 py-16 text-center">
                          <div className="flex flex-col items-center justify-center">
                            <Icon name="invoices" className="mb-4 h-16 w-16 text-gray-300" />
                            <p className="text-lg font-medium text-gray-500">{t('invoices.no_invoices')}</p>
                            <p className="text-sm text-gray-400">{t('invoices.get_started')}</p>
                          </div>
                        </td>
                      </tr>
                    ) : (
                      invoices.map((invoice: any, index: number) => (
                        <tr
                          key={invoice.id ?? `${invoice.invoice_number}-${index}`}
                          className="transition-colors duration-150 hover:bg-gray-50"
                        >
                          <td className="px-6 py-4">
                            <div className="font-semibold text-gray-900">
                              {invoice.invoice_number || t('common.not_available')}
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            <div className="text-gray-900">
                              {invoice.client_name || t('invoices.unknown_client')}
                            </div>
                            {invoice.client_email && (
                              <div className="text-sm text-gray-500">{invoice.client_email}</div>
                            )}
                          </td>
                          <td className="px-6 py-4 text-right">
                            <div className="text-lg font-semibold text-gray-900">
                              {formatAmount(Number(invoice.total_amount ?? invoice.amount ?? 0), invoice.currency || displayCurrency)}
                            </div>
                </td>
                          <td className="px-6 py-4">
                            <span
                              className={`inline-flex items-center rounded-full px-3 py-1.5 text-xs font-semibold border ${getStatusBadge((invoice.status ?? 'draft').toLowerCase())}`}
                            >
                              {t(`invoices.status.${(invoice.status ?? 'draft').toLowerCase()}`)}
                  </span>
                </td>
                          <td className="px-6 py-4 text-sm text-gray-600">
                            {formatDate(invoice.issue_date)}
                          </td>
                          <td className="px-6 py-4 text-sm text-gray-600">
                            {formatDate(invoice.due_date)}
                          </td>
                          <td className="px-6 py-4 text-sm">
                            <div className="flex items-center gap-2">
                              <button
                                type="button"
                                onClick={() => openInvoiceModal(invoice)}
                                className="inline-flex items-center gap-1 rounded-lg border border-blue-200 px-3 py-2 text-xs font-semibold text-blue-600 transition hover:border-blue-300 hover:bg-blue-50"
                              >
                                <Icon name="edit" className="h-4 w-4" />
                                {t('common.edit') || 'Edit'}
                              </button>
                              {(invoice.status ?? '').toLowerCase() !== 'paid' && (
                    <button
                      onClick={() => handleMarkPaid(invoice.id)}
                                  className="rounded-lg bg-green-600 px-3 py-2 text-xs font-medium text-white shadow-sm transition-all duration-200 hover:bg-green-700 hover:shadow"
                    >
                                  {t('invoices.mark_paid')}
                    </button>
                  )}
                              <button
                                type="button"
                                onClick={() => handleDeleteInvoice(invoice.id)}
                                disabled={deletingInvoice}
                                className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-3 py-2 text-xs font-semibold text-red-600 transition hover:border-red-300 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed"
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
          </div>

          {/* Insight Sidebar */}
          <div className="space-y-8">
            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">{t('invoices.status_distribution_title')}</h2>
                <p className="mt-2 text-sm text-gray-500">{t('invoices.status_distribution_subtitle')}</p>
              </div>
              {hasStatusData ? (
                <div className="mt-6 space-y-4">
                  {statusEntries.map((entry) => (
                    <div key={entry.status} className="space-y-2">
                      <div className="flex items-center justify-between text-sm font-medium text-gray-700">
                        <span>{entry.label}</span>
                        <span>
                          {formatNumber(entry.count)} · {entry.percentage}%
                        </span>
                      </div>
                      <div className="flex justify-between text-xs text-gray-500">
                        <span>{entry.formattedTotal}</span>
                      </div>
                      <div className="h-2 rounded-full bg-gray-200">
                        <div
                          className={`h-2 rounded-full ${
                            entry.status === 'paid'
                              ? 'bg-emerald-500'
                              : entry.status === 'overdue'
                              ? 'bg-rose-500'
                              : entry.status === 'sent'
                              ? 'bg-blue-500'
                              : 'bg-gray-500'
                          }`}
                          style={{ width: `${Math.min(entry.percentage, 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-6 text-sm text-gray-500">{t('invoices.status_distribution_empty')}</p>
              )}
            </div>

            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">{t('invoices.top_clients_title')}</h2>
                <p className="mt-2 text-sm text-gray-500">{t('invoices.top_clients_subtitle')}</p>
              </div>
              {hasTopClients ? (
                <div className="mt-6 space-y-4">
                  {summaryStats.topClients.map((client) => (
                    <div key={client.name} className="flex items-center justify-between rounded-xl border border-gray-100 bg-gray-50 px-4 py-3">
                      <div>
                        <p className="text-sm font-semibold text-gray-900">{client.name}</p>
                        <p className="text-xs text-gray-500">
                          {t('invoices.top_clients_invoices', { count: formatNumber(client.count) })}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-sm font-semibold text-gray-900">
                          {formatAmount(client.total, client.currency || displayCurrency)}
                        </p>
                        <p className="text-xs text-gray-500">{t('invoices.total_billed_label')}</p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-6 text-sm text-gray-500">{t('invoices.top_clients_empty')}</p>
              )}
            </div>

            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">{t('invoices.recent_activity_title')}</h2>
                <p className="mt-2 text-sm text-gray-500">{t('invoices.recent_activity_subtitle')}</p>
              </div>
              {hasRecentInvoices ? (
                <div className="mt-6 space-y-4">
                  {summaryStats.recentInvoices.map((invoice: any) => (
                    <div key={invoice.id ?? `${invoice.invoice_number}-${invoice.issue_date}`} className="flex items-start justify-between gap-4">
                      <div>
                        <p className="text-sm font-semibold text-gray-900">
                          {invoice.invoice_number || t('common.not_available')}
                        </p>
                        <p className="text-xs text-gray-500">
                          {invoice.client_name || t('invoices.unknown_client')}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-sm font-semibold text-gray-900">
                          {formatAmount(Number(invoice.total_amount ?? invoice.amount ?? 0), invoice.currency || displayCurrency)}
                        </p>
                        <span
                          className={`mt-2 inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold border ${getStatusBadge((invoice.status ?? 'draft').toLowerCase())}`}
                        >
                          {t(`invoices.status.${(invoice.status ?? 'draft').toLowerCase()}`)}
                        </span>
                        <p className="mt-2 text-xs text-gray-400">
                          {formatDate(invoice.issue_date)}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-6 text-sm text-gray-500">{t('invoices.recent_activity_empty')}</p>
              )}
            </div>
          </div>
        </section>

        {/* Create Invoice Modal */}
        <Modal
          isOpen={showModal}
          onClose={closeInvoiceModal}
          title={editingInvoiceId ? (t('invoices.edit_invoice') || t('invoices.create_invoice')) : t('invoices.create_invoice')}
          size="xl"
        >
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Invoice Number & Currency */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                <label className="block mb-2 text-sm font-semibold text-gray-700">
                  {t('invoices.invoice_number')} <span className="text-red-500">*</span>
                </label>
                  <input
                    type="text"
                    value={formData.invoice_number}
                    onChange={(e) => setFormData({ ...formData, invoice_number: e.target.value })}
                  className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                  placeholder={t('invoices.placeholder.invoice_number')}
                    required
                  />
                </div>
                <div>
                <label className="block mb-2 text-sm font-semibold text-gray-700">
                  {t('common.currency')} <span className="text-red-500">*</span>
                </label>
                  <select
                    value={formData.currency}
                    onChange={(e) => setFormData({ ...formData, currency: e.target.value })}
                  className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                  >
                    {CURRENCIES.map((currency) => (
                      <option key={currency.code} value={currency.code}>
                        {currency.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

            {/* Client Information */}
            <div className="bg-gray-50 rounded-xl p-4 border border-gray-200">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">{t('invoices.client_information')}</h3>
              <div className="space-y-4">
              <div>
                  <label className="block mb-2 text-sm font-semibold text-gray-700">
                    {t('invoices.client_name')} <span className="text-red-500">*</span>
                  </label>
                <input
                  type="text"
                  value={formData.client_name}
                  onChange={(e) => setFormData({ ...formData, client_name: e.target.value })}
                    className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    placeholder={t('invoices.placeholder.client_name')}
                  required
                />
              </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">{t('invoices.client_email')}</label>
                <input
                  type="email"
                  value={formData.client_email}
                  onChange={(e) => setFormData({ ...formData, client_email: e.target.value })}
                      className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                      placeholder={t('invoices.placeholder.client_email')}
                />
              </div>
              <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">{t('invoices.client_address')}</label>
                <textarea
                  value={formData.client_address}
                  onChange={(e) => setFormData({ ...formData, client_address: e.target.value })}
                      className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                  rows={2}
                      placeholder={t('invoices.placeholder.client_address')}
                />
                  </div>
                </div>
              </div>
            </div>

            {/* Financial Information */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div>
                <label className="block mb-2 text-sm font-semibold text-gray-700">
                  {t('common.amount')} <span className="text-red-500">*</span>
                </label>
                  <input
                    type="number"
                    value={formData.amount}
                    onChange={(e) => setFormData({ ...formData, amount: e.target.value })}
                  className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                  placeholder="0.00"
                    required
                    step="0.01"
                    min="0"
                  />
                </div>
                <div>
                <label className="block mb-2 text-sm font-semibold text-gray-700">{t('invoices.tax_percentage')}</label>
                  <input
                    type="number"
                    value={formData.tax_percentage}
                    onChange={(e) => setFormData({ ...formData, tax_percentage: e.target.value })}
                  className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                  placeholder="0.00"
                    step="0.01"
                    min="0"
                  />
                </div>
                <div>
                <label className="block mb-2 text-sm font-semibold text-gray-700">{t('invoices.discount_percentage')}</label>
                  <input
                    type="number"
                    value={formData.discount_percentage}
                    onChange={(e) => setFormData({ ...formData, discount_percentage: e.target.value })}
                  className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                  placeholder="0.00"
                    step="0.01"
                    min="0"
                  />
                </div>
              </div>

            {/* Dates */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                <label className="block mb-2 text-sm font-semibold text-gray-700">
                  {t('invoices.issue_date')} <span className="text-red-500">*</span>
                </label>
                  <input
                    type="date"
                    value={formData.issue_date}
                    onChange={(e) => setFormData({ ...formData, issue_date: e.target.value })}
                  className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    required
                  />
                </div>
                <div>
                <label className="block mb-2 text-sm font-semibold text-gray-700">
                  {t('invoices.due_date')} <span className="text-red-500">*</span>
                </label>
                  <input
                    type="date"
                    value={formData.due_date}
                    onChange={(e) => setFormData({ ...formData, due_date: e.target.value })}
                  className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    required
                  />
                </div>
              </div>

            {/* Notes */}
              <div>
              <label className="block mb-2 text-sm font-semibold text-gray-700">{t('common.notes')}</label>
                <textarea
                  value={formData.notes}
                  onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                  rows={3}
                placeholder={t('invoices.notes_placeholder')}
                />
              </div>

            {/* Form Actions */}
            <div className="flex gap-4 pt-4 border-t border-gray-200">
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="flex-1 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-lg transition-all duration-200 hover:-translate-y-0.5 hover:shadow-xl disabled:cursor-not-allowed disabled:opacity-70"
                >
                  {isSubmitting 
                    ? t('common.saving') 
                    : editingInvoiceId 
                      ? (t('common.save') || t('common.update')) 
                      : t('invoices.create_invoice')}
                </button>
                <button
                  type="button"
                  onClick={closeInvoiceModal}
                className="flex-1 px-6 py-3 bg-gray-200 text-gray-700 font-semibold rounded-xl hover:bg-gray-300 transition-all duration-200"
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
