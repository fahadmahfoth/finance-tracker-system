'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { reportsAPI } from '@/lib/api';
import ReportCard from '@/components/ReportCard';
import FilterBar from '@/components/FilterBar';
import { SkeletonPage, SkeletonCard } from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { validateDateRange } from '@/lib/validation';
import Modal from '@/components/Modal';
import { useLanguage } from '@/contexts/LanguageContext';
import { formatAmount, formatNumber, formatDate, formatDateTime } from '@/lib/format';
import { usePreferences } from '@/contexts/PreferencesContext';
import { Icon } from '@/components/Icon';

export default function ReportsPage() {
  const router = useRouter();
  const { t, language } = useLanguage();
  const { preferences } = usePreferences();
  const [reports, setReports] = useState<any[]>([]);
  const [totals, setTotals] = useState<{
    total_income: string;
    total_expense: string;
    net_balance: string;
    base_currency: string;
  } | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});
  
  // Filter states
  const [baseCurrencyFilter, setBaseCurrencyFilter] = useState('');
  const [periodAfter, setPeriodAfter] = useState('');
  const [periodBefore, setPeriodBefore] = useState('');

  const { execute: loadReports, loading } = useApi({ showErrorToast: true });
  const { execute: generateReport, loading: generating } = useApi({ 
    showErrorToast: true, 
    showSuccessToast: true, 
    successMessage: t('reports.success.generated') 
  });

  const formatNumberValue = useCallback(
    (value: number | string | undefined | null) => {
      const numeric = typeof value === 'string' ? parseFloat(value) : value ?? 0;
      return formatNumber(numeric, { maximumFractionDigits: 0 });
    },
    []
  );

  const formatDateRange = useCallback(
    (start?: string, end?: string) => {
      if (!start || !end) {
        return '';
      }
      return `${formatDate(start)} – ${formatDate(end)}`;
    },
    []
  );

  const summaryStats = useMemo(() => {
    if (reports.length === 0) {
      return {
        totalReports: 0,
        totalIncome: 0,
        totalExpense: 0,
        netTotal: 0,
        averageNet: 0,
        positiveRate: 0,
        best: undefined as undefined | { report: any; net: number; currency: string },
        worst: undefined as undefined | { report: any; net: number; currency: string },
        recentReports: [] as any[],
        currencyDistribution: [] as Array<{ currency: string; count: number; percentage: number }>,
        primaryCurrency: 'USD',
      };
    }

    let snapshotNet = 0;
    let positiveCount = 0;
    const currencyCounts: Record<string, number> = {};
    let bestReport: any | null = null;
    let bestNet = Number.NEGATIVE_INFINITY;
    let bestCurrency = 'USD';
    let worstReport: any | null = null;
    let worstNet = Number.POSITIVE_INFINITY;
    let worstCurrency = 'USD';

    const snapshotCurrency = reports[0].base_currency || 'USD';
    const comparable = reports.every((report) => (report.base_currency || 'USD') === snapshotCurrency)
      && (!totals || totals.base_currency === snapshotCurrency);

    reports.forEach((report) => {
      const income = Number(report.total_income ?? 0);
      const expense = Number(report.total_expense ?? 0);
      const net = Number(report.net_balance ?? income - expense);
      const currency = report.base_currency || report.currency || 'USD';

      if (comparable) snapshotNet += net;

      if (net > 0) {
        positiveCount += 1;
      }

      if (comparable && net > bestNet) {
        bestNet = net;
        bestReport = report;
        bestCurrency = currency;
      }

      if (comparable && net < worstNet) {
        worstNet = net;
        worstReport = report;
        worstCurrency = currency;
      }

      currencyCounts[currency] = (currencyCounts[currency] || 0) + 1;
    });

    const totalReports = reports.length;
    const averageNet = comparable && totalReports ? snapshotNet / totalReports : null;
    const positiveRate = totalReports ? (positiveCount / totalReports) * 100 : 0;

    const currencyDistribution = Object.entries(currencyCounts)
      .map(([currency, count]) => ({
        currency,
        count,
        percentage: (count / totalReports) * 100,
      }))
      .sort((a, b) => b.count - a.count);

    const primaryCurrency = totals?.base_currency || snapshotCurrency;

    const recentReports = [...reports]
      .sort((a, b) => new Date(b.generated_at).getTime() - new Date(a.generated_at).getTime())
      .slice(0, 6);

    return {
      totalReports,
      totalIncome: totals?.total_income ?? null,
      totalExpense: totals?.total_expense ?? null,
      netTotal: totals?.net_balance ?? null,
      averageNet,
      positiveRate,
      best: bestReport ? { report: bestReport, net: bestNet, currency: bestCurrency } : undefined,
      worst: worstReport ? { report: worstReport, net: worstNet, currency: worstCurrency } : undefined,
      recentReports,
      currencyDistribution,
      primaryCurrency,
    };
  }, [reports, totals]);

  useEffect(() => {
    loadReportsData();
  }, [baseCurrencyFilter, periodAfter, periodBefore]);

  const loadReportsData = async () => {
    const params: Record<string, string> = {};
    if (baseCurrencyFilter) params.base_currency = baseCurrencyFilter;
    if (periodAfter) params.period_after = periodAfter;
    if (periodBefore) params.period_before = periodBefore;

    try {
      setTotals(null);
      const [data, summary] = await Promise.all([
        loadReports(() => reportsAPI.list(params)),
        reportsAPI.totals(params).then(({ data }) => data).catch(() => null),
      ]);
      if (data) setReports(Array.isArray(data) ? data : []);
      if (summary) setTotals(summary);
    } catch (error) {
      console.error('Error loading reports:', error);
    }
  };

  const handleGenerate = async () => {
    const dateError = validateDateRange(fromDate, toDate);
    if (dateError) {
      setFormErrors({ [dateError.field]: t('validation.date_range_invalid') });
      return;
    }
    
    if (!fromDate || !toDate) {
      setFormErrors({ dateRange: t('reports.error.date_required') });
      return;
    }
    
    setFormErrors({});
    
    try {
      await generateReport(() => reportsAPI.generate(fromDate, toDate));
      setShowModal(false);
      setFromDate('');
      setToDate('');
      loadReportsData();
    } catch (error: any) {
      console.error('Error generating report:', error);
    }
  };

  const resetFilters = () => {
    setBaseCurrencyFilter('');
    setPeriodAfter('');
    setPeriodBefore('');
  };

  const filteredReports = useMemo(() => {
    return reports;
  }, [reports]);

  const formatReportAmount = useCallback((amount: string | number | null, currency: string) =>
    amount === null ? '—' : formatAmount(amount, currency), []);

  const metricCards = useMemo(
    () => [
      {
        key: 'reports',
        title: t('reports.metric_total_reports'),
        value: formatNumberValue(summaryStats.totalReports),
        hint: t('reports.metric_total_reports_hint'),
        accent: 'from-blue-500/25 to-blue-500/0',
      },
      {
        key: 'income',
        title: t('reports.metric_total_income'),
        value: formatReportAmount(summaryStats.totalIncome, summaryStats.primaryCurrency),
        hint: t('reports.metric_total_income_hint'),
        accent: 'from-emerald-500/25 to-emerald-500/0',
      },
      {
        key: 'expense',
        title: t('reports.metric_total_expense'),
        value: formatReportAmount(summaryStats.totalExpense, summaryStats.primaryCurrency),
        hint: t('reports.metric_total_expense_hint'),
        accent: 'from-rose-500/25 to-rose-500/0',
      },
      {
        key: 'averageNet',
        title: t('reports.metric_average_net'),
        value: formatReportAmount(summaryStats.averageNet, summaryStats.primaryCurrency),
        hint: t('reports.metric_average_net_hint'),
        accent: 'from-purple-500/25 to-purple-500/0',
        extra: t('reports.metric_positive_rate', { value: Math.round(summaryStats.positiveRate) }),
      },
    ],
    [formatNumberValue, summaryStats, t]
  );

  const quickActions = useMemo(
    () => [
      {
        title: t('reports.quick_action.generate'),
        description: t('reports.quick_action.generate_hint'),
        accent: 'from-blue-600 to-indigo-600',
        icon: 'document',
        onClick: () => setShowModal(true),
        disabled: false,
      },
      {
        title: t('reports.quick_action.analytics'),
        description: t('reports.quick_action.analytics_hint'),
        accent: 'from-purple-500 to-pink-500',
        icon: 'analytics',
        onClick: () => router.push('/analytics'),
        disabled: false,
      },
      {
        title: t('reports.quick_action.auto_reports'),
        description: t('reports.quick_action.auto_reports_hint'),
        accent: 'from-emerald-500 to-teal-500',
        icon: 'refresh',
        onClick: () => router.push('/profile'),
        disabled: false,
      },
      {
        title: t('reports.quick_action.open_best'),
        description: summaryStats.best
          ? t('reports.quick_action.open_best_hint', { title: summaryStats.best.report.title })
          : t('reports.quick_action.open_best_empty'),
        accent: 'from-amber-500 to-orange-500',
        icon: 'star',
        onClick: () => {
          if (summaryStats.best) {
            router.push(`/reports/${summaryStats.best.report.id}`);
          } else {
            setShowModal(true);
          }
        },
        disabled: !summaryStats.best,
      },
    ],
    [router, summaryStats.best, t]
  );

  const hasReports = filteredReports.length > 0;
  const isFiltered = reports.length > 0 && !hasReports;
  const totalReportsLabel = formatNumberValue(summaryStats.totalReports);
  const bestReport = summaryStats.best;
  const worstReport = summaryStats.worst;
  const bestNetFormatted = bestReport ? formatAmount(bestReport.net, bestReport.currency) : '';
  const worstNetFormatted = worstReport ? formatAmount(worstReport.net, worstReport.currency) : '';
  const positiveRateRounded = Math.round(summaryStats.positiveRate);

  if (loading && reports.length === 0) {
    return (
      <div className="container mx-auto px-4 py-10 max-w-7xl space-y-10">
        <div className="h-64 rounded-3xl bg-gradient-to-r from-blue-500 via-indigo-500 to-purple-500 opacity-80 animate-pulse" />
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-32 rounded-2xl bg-white shadow-lg border border-gray-100 animate-pulse" />
          ))}
        </div>
        <div className="grid grid-cols-1 gap-8 xl:grid-cols-3">
          <div className="space-y-6 xl:col-span-2">
            <div className="h-48 rounded-2xl bg-white shadow-lg border border-gray-100 animate-pulse" />
            <div className="h-80 rounded-2xl bg-white shadow-lg border border-gray-100 animate-pulse" />
          </div>
          <div className="space-y-6">
            <div className="h-56 rounded-2xl bg-white shadow-lg border border-gray-100 animate-pulse" />
            <div className="h-56 rounded-2xl bg-white shadow-lg border border-gray-100 animate-pulse" />
            <div className="h-56 rounded-2xl bg-white shadow-lg border border-gray-100 animate-pulse" />
          </div>
        </div>
      </div>
    );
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
                {t('reports.hero_badge')}
              </span>
              <h1 className="mt-6 text-4xl font-bold leading-tight lg:text-5xl">
                {t('reports.hero_title', { count: totalReportsLabel })}
              </h1>
              <p className="mt-4 max-w-2xl text-lg text-white/80">
                {t('reports.hero_subtitle')}
              </p>
              <div className="mt-8 flex flex-wrap gap-4">
                <button
                  onClick={() => setShowModal(true)}
                  className="rounded-xl bg-white px-6 py-3 font-semibold text-blue-700 shadow-lg transition-all duration-200 hover:shadow-xl"
                >
                  {t('reports.hero_primary_cta')}
                </button>
                <button
                  onClick={() => router.push('/analytics')}
                  className="rounded-xl border border-white/40 bg-white/10 px-6 py-3 font-semibold text-white transition-all duration-200 hover:bg-white/20"
                >
                  {t('reports.hero_secondary_cta')}
                </button>
              </div>
            </div>
            <div className="w-full max-w-sm space-y-4 rounded-2xl border border-white/20 bg-white/10 p-6 backdrop-blur-sm">
              {[
                {
                  label: t('reports.metric_total_income'),
                  value: formatReportAmount(summaryStats.totalIncome, summaryStats.primaryCurrency),
                  hint: t('reports.metric_total_income_hint'),
                },
                {
                  label: t('reports.metric_total_expense'),
                  value: formatReportAmount(summaryStats.totalExpense, summaryStats.primaryCurrency),
                  hint: t('reports.metric_total_expense_hint'),
                },
                {
                  label: t('reports.metric_net_total'),
                  value: formatReportAmount(summaryStats.netTotal, summaryStats.primaryCurrency),
                  hint: t('reports.metric_net_total_hint'),
                },
              ].map((item) => (
                <div key={item.label} className="border-b border-white/15 pb-4 last:border-none last:pb-0 amount-container">
                  <p className="text-sm text-white/70">{item.label}</p>
                  <div className="mt-2 min-w-0">
                    <p className="text-xl font-bold">{item.value}</p>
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
                    <p className="text-3xl font-semibold text-gray-900">{metric.value}</p>
                  </div>
                  {metric.extra && (
                    <p className="text-sm font-semibold text-gray-600">{metric.extra}</p>
                  )}
                  <p className="text-sm text-gray-500">{metric.hint}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Main Content */}
        <section className="grid grid-cols-1 gap-8 xl:grid-cols-3">
          <div className="space-y-8 xl:col-span-2">
            {/* Quick Actions */}
            <div className="rounded-2xl border border-gray-100 bg-white shadow-lg">
              <div className="flex flex-col gap-6 border-b border-gray-100 px-6 py-6 md:flex-row md:items-center md:justify-between">
                <div>
                  <h2 className="text-2xl font-semibold text-gray-900">{t('reports.quick_actions_title')}</h2>
                  <p className="mt-2 max-w-2xl text-sm text-gray-500">{t('reports.quick_actions_subtitle')}</p>
                </div>
          <button
            onClick={() => setShowModal(true)}
                  className="rounded-xl bg-blue-600 px-5 py-3 font-semibold text-white shadow transition-all duration-200 hover:bg-blue-700"
          >
                  {t('reports.generate_report')}
          </button>
              </div>
              <div className="grid grid-cols-1 gap-6 p-6 md:grid-cols-2">
                {quickActions.map((action) => (
                  <button
                    key={action.title}
                    onClick={action.onClick}
                    disabled={action.disabled}
                    className={`group flex gap-4 rounded-2xl border border-gray-100 bg-gradient-to-br from-white to-gray-50 p-5 text-left transition-all duration-200 hover:border-blue-200 hover:shadow-lg ${
                      action.disabled ? 'cursor-not-allowed opacity-60 hover:border-gray-200' : ''
                    }`}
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

        <FilterBar
          filters={{
            select: [
              {
                name: 'currency',
                label: t('common.currency'),
                options: [
                  { value: '', label: t('common.all') },
                  { value: 'USD', label: 'USD' },
                  { value: 'EUR', label: 'EUR' },
                  { value: 'SAR', label: 'SAR' },
                  { value: 'AED', label: 'AED' },
                  { value: 'EGP', label: 'EGP' },
                  { value: 'IQD', label: 'IQD' },
                ],
                value: baseCurrencyFilter,
                onChange: setBaseCurrencyFilter,
              },
            ],
            dateRange: {
              startDate: periodAfter,
              endDate: periodBefore,
              onStartDateChange: setPeriodAfter,
              onEndDateChange: setPeriodBefore,
            },
          }}
          onReset={resetFilters}
        />

            <div className="rounded-2xl border border-gray-100 bg-white shadow-lg">
              <div className="flex flex-col gap-4 border-b border-gray-100 px-6 py-6 md:flex-row md:items-end md:justify-between">
                <div>
                  <h2 className="text-2xl font-semibold text-gray-900">{t('reports.library_title')}</h2>
                  <p className="mt-2 text-sm text-gray-500">{t('reports.library_subtitle')}</p>
                </div>
                <div className="text-sm text-gray-500">
                  {t('reports.library_count', { count: formatNumberValue(filteredReports.length) })}
                </div>
              </div>
              {hasReports ? (
                <div className="grid grid-cols-1 gap-6 p-6 md:grid-cols-2 xl:grid-cols-3">
                  {filteredReports.map((report: any) => (
                    <ReportCard key={report.id} report={report} />
                  ))}
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center gap-4 px-6 py-16 text-center">
                  <Icon name="document" className="h-16 w-16 text-gray-300" />
                  <p className="text-lg font-semibold text-gray-600">
                    {isFiltered ? t('reports.library_empty_filtered_title') : t('reports.library_empty_title')}
                  </p>
                  <p className="max-w-md text-sm text-gray-500">
                    {isFiltered ? t('reports.library_empty_filtered_subtitle') : t('reports.library_empty_subtitle')}
            </p>
                  {!hasReports && reports.length === 0 && (
              <button
                onClick={() => setShowModal(true)}
                      className="rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-lg transition-all duration-200 hover:-translate-y-0.5 hover:shadow-xl"
              >
                      {t('reports.generate_first_button')}
              </button>
            )}
          </div>
              )}
            </div>
          </div>

          {/* Insight Sidebar */}
          <div className="space-y-8">
            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">{t('reports.currency_mix_title')}</h2>
                <p className="mt-2 text-sm text-gray-500">{t('reports.currency_mix_subtitle')}</p>
              </div>
              {summaryStats.currencyDistribution.length > 0 ? (
                <div className="mt-6 space-y-4">
                  {summaryStats.currencyDistribution.map((item) => (
                    <div key={item.currency} className="space-y-2">
                      <div className="flex items-center justify-between text-sm font-medium text-gray-700">
                        <span>{item.currency}</span>
                        <span>
                          {formatNumberValue(item.count)} · {Math.round(item.percentage)}%
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-gray-200">
                        <div
                          className="h-2 rounded-full bg-blue-500"
                          style={{ width: `${Math.min(item.percentage, 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-6 text-sm text-gray-500">{t('reports.currency_mix_empty')}</p>
              )}
            </div>

            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">{t('reports.performance_title')}</h2>
                <p className="mt-2 text-sm text-gray-500">{t('reports.performance_subtitle')}</p>
              </div>
              {bestReport || worstReport ? (
                <div className="mt-6 space-y-6">
                  {bestReport && (
                    <div className="rounded-xl border border-emerald-100 bg-emerald-50 px-4 py-3">
                      <p className="text-sm font-semibold text-emerald-700 uppercase tracking-wide">
                        {t('reports.performance_best_title')}
                      </p>
                      <p className="mt-1 text-base font-semibold text-gray-900">{bestReport.report.title}</p>
                      <p className="text-sm text-gray-600">{formatDateRange(bestReport.report.period_start, bestReport.report.period_end)}</p>
                      <p className="mt-2 text-lg font-bold text-emerald-700">{bestNetFormatted}</p>
                    </div>
                  )}
                  {worstReport && (
                    <div className="rounded-xl border border-rose-100 bg-rose-50 px-4 py-3">
                      <p className="text-sm font-semibold text-rose-700 uppercase tracking-wide">
                        {t('reports.performance_worst_title')}
                      </p>
                      <p className="mt-1 text-base font-semibold text-gray-900">{worstReport.report.title}</p>
                      <p className="text-sm text-gray-600">{formatDateRange(worstReport.report.period_start, worstReport.report.period_end)}</p>
                      <p className="mt-2 text-lg font-bold text-rose-700">{worstNetFormatted}</p>
                    </div>
            )}
          </div>
        ) : (
                <p className="mt-6 text-sm text-gray-500">{t('reports.performance_empty')}</p>
              )}
            </div>

            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">{t('reports.recent_activity_title')}</h2>
                <p className="mt-2 text-sm text-gray-500">{t('reports.recent_activity_subtitle', { value: positiveRateRounded })}</p>
              </div>
              {summaryStats.recentReports.length > 0 ? (
                <div className="mt-6 space-y-4">
                  {summaryStats.recentReports.map((report: any) => {
                    const income = Number(report.total_income ?? 0);
                    const expense = Number(report.total_expense ?? 0);
                    const netValue = Number(report.net_balance ?? income - expense);
                    const currency = report.base_currency || report.currency || summaryStats.primaryCurrency;

                    return (
                      <div key={report.id} className="flex items-start justify-between gap-4 rounded-xl border border-gray-100 bg-gray-50 px-4 py-3">
                        <div>
                          <p className="text-sm font-semibold text-gray-900">{report.title}{report.legacy_snapshot && (
                            <span className="ms-2 text-xs text-amber-700">
                              {language === 'ar' ? 'لقطة قديمة' : 'Legacy snapshot'}
                            </span>
                          )}</p>
                          <p className="text-xs text-gray-500">{formatDateRange(report.period_start, report.period_end)}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-sm font-semibold text-gray-900">
                            {formatAmount(netValue, currency)}
                          </p>
                          <p className="text-xs text-gray-500">
                            {formatDateTime(report.generated_at)}
                          </p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <p className="mt-6 text-sm text-gray-500">{t('reports.recent_activity_empty')}</p>
              )}
            </div>
          </div>
        </section>

        <Modal
          isOpen={showModal}
          onClose={() => {
            setShowModal(false);
            setFromDate('');
            setToDate('');
            setFormErrors({});
          }}
          title={t('reports.generate_report')}
          size="md"
        >
          <div className="space-y-6">
                <div>
              <label className="block mb-2 text-sm font-semibold text-gray-700">
                {t('reports.from_date')} <span className="text-red-500">*</span>
              </label>
                  <input
                    type="date"
                    value={fromDate}
                    onChange={(e) => {
                      setFromDate(e.target.value);
                      if (formErrors.dateRange) setFormErrors({ ...formErrors, dateRange: '' });
                    }}
                className={`w-full border-2 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 transition-all bg-white text-gray-900 ${
                  formErrors.dateRange ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 focus:ring-blue-500 focus:border-blue-500'
                    }`}
                    required
                  />
                </div>
                <div>
              <label className="block mb-2 text-sm font-semibold text-gray-700">
                {t('reports.to_date')} <span className="text-red-500">*</span>
              </label>
                  <input
                    type="date"
                    value={toDate}
                    onChange={(e) => {
                      setToDate(e.target.value);
                      if (formErrors.dateRange) setFormErrors({ ...formErrors, dateRange: '' });
                    }}
                className={`w-full border-2 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 transition-all bg-white text-gray-900 ${
                  formErrors.dateRange ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 focus:ring-blue-500 focus:border-blue-500'
                    }`}
                    required
                  />
                  {formErrors.dateRange && (
                <p className="text-red-600 text-sm mt-1.5 flex items-center gap-1">
                  <Icon name="warning" className="h-4 w-4" /> {formErrors.dateRange}
                </p>
                  )}
                </div>
            <div className="flex gap-4 pt-4 border-t border-gray-200">
                  <button
                    onClick={handleGenerate}
                    disabled={generating}
                className="flex-1 px-6 py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200"
                  >
                {generating ? (
                  <span className="flex items-center justify-center gap-2">
                    <Icon name="refresh" className="h-5 w-5 animate-spin" />
                    {t('reports.generating')}
                  </span>
                ) : (
                  t('reports.generate_button')
                )}
                  </button>
                  <button
                    onClick={() => {
                      setShowModal(false);
                      setFromDate('');
                      setToDate('');
                      setFormErrors({});
                    }}
                className="flex-1 px-6 py-3 bg-gray-200 text-gray-700 font-semibold rounded-xl hover:bg-gray-300 transition-all duration-200"
                  >
                    {t('common.cancel')}
                  </button>
                </div>
              </div>
        </Modal>
      </div>
    </ErrorBoundary>
  );
}
