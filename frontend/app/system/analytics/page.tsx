'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { analyticsAPI } from '@/lib/api';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts';
import ChartCard from '@/components/ChartCard';
import { formatAmount, formatNumber as formatNumberUtil } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePreferences } from '@/contexts/PreferencesContext';
import { SkeletonPage } from '@/components/Loading';
import { Icon } from '@/components/Icon';

export default function AnalyticsPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const { preferences } = usePreferences();
  const [summary, setSummary] = useState<any | null>(null);
  const [insights, setInsights] = useState<any[]>([]);
  const [predictive, setPredictive] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const predictiveRef = useRef<HTMLDivElement | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    try {
      const [summaryRes, insightsRes, predictiveRes] = await Promise.all([
        analyticsAPI.summary(),
        analyticsAPI.insights(),
        analyticsAPI.predictive(4),
      ]);

      setSummary(summaryRes?.data ?? null);
      setInsights(insightsRes?.data?.insights ?? []);
      setPredictive(predictiveRes?.data ?? null);
    } catch (error) {
      console.error('Error loading analytics:', error);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const formatCount = useCallback(
    (value: number | string | null | undefined) =>
      formatNumberUtil(value ?? 0, { minimumFractionDigits: 0, maximumFractionDigits: 0 }),
    []
  );

  const formatPercent = useCallback((value: number | null | undefined) => {
    if (value == null) return '—';
    const numeric = value;
    // Preserve the sign in both directions: +5.0% and -5.0% (the old code
    // dropped the minus, so -5% rendered as "5.0%").
    const sign = numeric > 0 ? '+' : numeric < 0 ? '-' : '';
    const formatted = formatNumberUtil(Math.abs(numeric), {
      minimumFractionDigits: 1,
      maximumFractionDigits: 1,
    });
    return `${sign}${formatted}%`;
  }, []);

  const handleForecastScroll = useCallback(() => {
    predictiveRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, []);

  const metrics = summary?.metrics ?? {};
  const goalProgressSummary = summary?.goal_progress_summary ?? [];
  const averageGoalProgress =
    goalProgressSummary.length > 0
      ? goalProgressSummary.reduce((acc: number, goal: any) => acc + (goal.progress_percentage ?? 0), 0) /
        goalProgressSummary.length
      : 0;

  const trendData = summary?.trend_charts?.cashflow_trend ?? [];
  const comparison = summary?.comparison ?? null;
  const savingRate = metrics.saving_rate;
  const netIncome = metrics.net_income ?? 0;
  const averageExpense = metrics.average_expense ?? 0;
  const activeGoals = goalProgressSummary.length;
  const displayCurrency = summary?.base_currency || preferences.currency || 'USD';
  const heroNet = formatAmount(comparison?.current?.net ?? netIncome, displayCurrency);

  const metricCards = useMemo(
    () => [
      {
        key: 'savingRate',
        title: t('analytics.metric_saving_rate'),
        value: formatPercent(savingRate),
        hint: t('analytics.metric_saving_rate_hint'),
        accent: 'from-emerald-500/30 to-emerald-500/0',
      },
      {
        key: 'netIncome',
        title: t('analytics.metric_net_income'),
        value: formatAmount(netIncome, displayCurrency),
        hint: t('analytics.metric_net_income_hint'),
        accent: 'from-blue-500/30 to-blue-500/0',
      },
      {
        key: 'averageExpense',
        title: t('analytics.metric_average_expense'),
        value: formatAmount(averageExpense, displayCurrency),
        hint: t('analytics.metric_average_expense_hint'),
        accent: 'from-rose-500/30 to-rose-500/0',
      },
      {
        key: 'goals',
        title: t('analytics.metric_active_goals'),
        value: formatCount(activeGoals),
        hint: t('analytics.metric_active_goals_hint', { progress: formatPercent(averageGoalProgress) }),
        accent: 'from-purple-500/30 to-purple-500/0',
      },
    ],
    [activeGoals, averageExpense, averageGoalProgress, displayCurrency, formatCount, formatPercent, netIncome, savingRate, t]
  );

  const quickActions = useMemo(
    () => [
      {
        title: t('analytics.quick_action_reports'),
        description: t('analytics.quick_action_reports_hint'),
        accent: 'from-blue-600 to-indigo-600',
        icon: 'document',
        onClick: () => router.push('/reports'),
        disabled: false,
      },
      {
        title: t('analytics.quick_action_budget'),
        description: t('analytics.quick_action_budget_hint'),
        accent: 'from-emerald-500 to-teal-500',
        icon: 'budget',
        onClick: () => router.push('/budget'),
        disabled: false,
      },
      {
        title: t('analytics.quick_action_expenses'),
        description: t('analytics.quick_action_expenses_hint'),
        accent: 'from-rose-500 to-orange-500',
        icon: 'idea',
        onClick: () => router.push('/expenses'),
        disabled: false,
      },
      {
        title: t('analytics.quick_action_forecast'),
        description: t('analytics.quick_action_forecast_hint'),
        accent: 'from-purple-500 to-pink-500',
        icon: 'sparkles',
        onClick: handleForecastScroll,
        disabled: !predictive,
      },
    ],
    [handleForecastScroll, predictive, router, t]
  );

  const renderInsightMessage = useCallback(
    (insight: any) => {
      switch (insight?.type) {
        case 'expense_increase':
          return t('analytics.insight.expense_increase', {
            value: formatPercent(insight.increase ?? 0),
          });
        case 'goal_proximity':
          return t('analytics.insight.goal_proximity', {
            title: insight.goal_title,
            progress: formatPercent(insight.progress ?? 0),
          });
        case 'negative_net_income':
          return t('analytics.insight.negative_net_income');
        default:
          return insight?.message || t('analytics.insight.generic');
      }
    },
    [formatPercent, t]
  );

  if (loading) {
    return <SkeletonPage />;
  }

  if (!summary) {
    return (
      <div className="container mx-auto px-4 py-10 max-w-3xl">
        <div className="rounded-3xl border border-gray-200 bg-white p-10 text-center shadow-lg">
          <h1 className="text-3xl font-bold text-gray-900 mb-3">{t('analytics.empty_state_title')}</h1>
          <p className="text-gray-600 mb-6">{t('analytics.empty_state_subtitle')}</p>
          <button
            onClick={loadAnalytics}
            className="rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white shadow hover:bg-blue-700 transition-colors"
          >
            {t('analytics.empty_state_retry')}
          </button>
        </div>
      </div>
    );
  }

  const insightSeverityStyles: Record<string, string> = {
    success: 'bg-emerald-50 border border-emerald-100 text-emerald-700',
    warning: 'bg-amber-50 border border-amber-100 text-amber-700',
    danger: 'bg-rose-50 border border-rose-100 text-rose-700',
    info: 'bg-blue-50 border border-blue-100 text-blue-700',
  };

  const insightPillStyles: Record<string, string> = {
    success: 'bg-emerald-100 text-emerald-700',
    warning: 'bg-amber-100 text-amber-700',
    danger: 'bg-rose-100 text-rose-700',
    info: 'bg-blue-100 text-blue-700',
  };

  const insightsAvailable = insights.length > 0;
  const incomePred = predictive?.income_predictions;
  const expensePred = predictive?.expense_predictions;
  const goalPredictions = predictive?.goal_predictions ?? [];
  const predictionsAvailable = incomePred || expensePred || goalPredictions.length > 0;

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
                {t('analytics.hero_badge')}
              </span>
              <h1 className="mt-6 text-4xl font-bold leading-tight lg:text-5xl">
                {t('analytics.hero_title', { net: heroNet })}
              </h1>
              <p className="mt-4 max-w-2xl text-lg text-white/80">{t('analytics.hero_subtitle')}</p>
              <div className="mt-8 flex flex-wrap gap-4">
                <button
                  onClick={() => router.push('/reports')}
                  className="rounded-xl bg-white px-6 py-3 font-semibold text-blue-700 shadow-lg transition-all duration-200 hover:shadow-xl"
                >
                  {t('analytics.hero_primary_cta')}
                </button>
                <button
                  onClick={() => router.push('/goals')}
                  className="rounded-xl border border-white/40 bg-white/10 px-6 py-3 font-semibold text-white transition-all duration-200 hover:bg-white/20"
                >
                  {t('analytics.hero_secondary_cta')}
                </button>
              </div>
            </div>
            <div className="w-full max-w-sm space-y-4 rounded-2xl border border-white/20 bg-white/10 p-6 backdrop-blur-sm">
              {[
                {
                  label: t('analytics.metric_net_income'),
                  value: formatAmount(netIncome, displayCurrency),
                  hint: t('analytics.metric_net_income_hint'),
                },
                {
                  label: t('analytics.metric_average_expense'),
                  value: formatAmount(averageExpense, displayCurrency),
                  hint: t('analytics.metric_average_expense_hint'),
                },
                {
                  label: t('analytics.metric_saving_rate'),
                  value: formatPercent(savingRate),
                  hint: t('analytics.metric_saving_rate_summary'),
                },
              ].map((item, idx) => (
                <div key={item.label} className="border-b border-white/15 pb-4 last:border-none last:pb-0 amount-container">
                  <p className="text-sm text-white/70">{item.label}</p>
                  <div className="mt-2 min-w-0">
                    {idx === 0 || idx === 1 ? (
                      <AmountDisplay
                        amount={idx === 0 ? netIncome : averageExpense}
                        currency={displayCurrency}
                        size="lg"
                        threshold={displayCurrency === 'IQD' ? 1000 : 1000000}
                        className="text-white"
                      />
                    ) : (
                      <p className="text-2xl font-semibold">{item.value}</p>
                    )}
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
                    {metric.key === 'netIncome' || metric.key === 'averageExpense' ? (
                      <AmountDisplay
                        amount={metric.key === 'netIncome' ? netIncome : averageExpense}
                        currency={displayCurrency}
                        size="xl"
                        threshold={displayCurrency === 'IQD' ? 1000 : 1000000}
                        className="text-gray-900"
                      />
                    ) : (
                  <p className="text-3xl font-semibold text-gray-900">{metric.value}</p>
                    )}
                  </div>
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
                  <h2 className="text-2xl font-semibold text-gray-900">{t('analytics.quick_actions_title')}</h2>
                  <p className="mt-2 max-w-2xl text-sm text-gray-500">{t('analytics.quick_actions_subtitle')}</p>
                </div>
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

            <ChartCard title={t('analytics.cashflow_trend')}>
              <ResponsiveContainer width="100%" height={320}>
                <LineChart data={trendData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="date" stroke="#6b7280" tick={{ fontSize: 12 }} />
                  <YAxis stroke="#6b7280" tick={{ fontSize: 12 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#ffffff',
                      border: '1px solid #e5e7eb',
                      borderRadius: '8px',
                      color: '#111827',
                    }}
                  />
            <Legend />
                  <Line type="monotone" dataKey="income" stroke="#22c55e" strokeWidth={2} name={t('analytics.income')} />
                  <Line type="monotone" dataKey="expense" stroke="#ef4444" strokeWidth={2} name={t('analytics.expense')} />
                  <Line type="monotone" dataKey="net" stroke="#3b82f6" strokeWidth={2} name={t('analytics.net')} />
          </LineChart>
        </ResponsiveContainer>
      </ChartCard>

            {goalProgressSummary.length > 0 && (
              <ChartCard title={t('analytics.goal_progress')}>
                <ResponsiveContainer width="100%" height={320}>
                  <BarChart data={goalProgressSummary}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="title" stroke="#6b7280" tick={{ fontSize: 12 }} />
                    <YAxis stroke="#6b7280" tick={{ fontSize: 12 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#ffffff',
                        border: '1px solid #e5e7eb',
                        borderRadius: '8px',
                        color: '#111827',
                      }}
                    />
              <Legend />
                    <Bar
                      dataKey="progress_percentage"
                      fill="#3b82f6"
                      name={t('analytics.goal_progress_label')}
                      radius={[12, 12, 0, 0]}
                    />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      )}

            {comparison && (
              <ChartCard title={t('analytics.month_comparison')}>
                <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                  <div className="rounded-xl border border-blue-100 bg-gradient-to-br from-blue-50 to-indigo-50 p-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">{t('analytics.current_month')}</h3>
                    <div className="space-y-3">
                      <div className="flex items-center justify-between amount-container">
                        <span className="text-gray-600">{t('analytics.income_label')}</span>
                        <div className="min-w-0 flex-1 text-right">
                          <AmountDisplay
                            amount={comparison.current.income}
                            currency={displayCurrency}
                            size="sm"
                            threshold={displayCurrency === 'IQD' ? 1000 : 1000000}
                            className="font-semibold text-green-600"
                          />
                        </div>
                      </div>
                      <div className="flex items-center justify-between amount-container">
                        <span className="text-gray-600">{t('analytics.expense_label')}</span>
                        <div className="min-w-0 flex-1 text-right">
                          <AmountDisplay
                            amount={comparison.current.expense}
                            currency={displayCurrency}
                            size="sm"
                            threshold={displayCurrency === 'IQD' ? 1000 : 1000000}
                            className="font-semibold text-red-600"
                          />
                        </div>
                      </div>
                      <div className="flex items-center justify-between amount-container border-t border-blue-200 pt-3">
                        <span className="font-semibold text-gray-900">{t('analytics.net_label')}</span>
                        <div className="min-w-0 flex-1 text-right">
                          <AmountDisplay
                            amount={comparison.current.net}
                            currency={displayCurrency}
                            size="md"
                            threshold={displayCurrency === 'IQD' ? 1000 : 1000000}
                            className={`font-bold ${comparison.current.net >= 0 ? 'text-green-600' : 'text-red-600'}`}
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="rounded-xl border border-gray-200 bg-gradient-to-br from-gray-50 to-gray-100 p-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">{t('analytics.previous_month')}</h3>
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="text-gray-600">{t('analytics.income_label')}</span>
                        <span className="font-semibold text-green-600">
                          {formatAmount(comparison.previous.income, displayCurrency)}
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-gray-600">{t('analytics.expense_label')}</span>
                        <span className="font-semibold text-red-600">
                          {formatAmount(comparison.previous.expense, displayCurrency)}
                        </span>
                      </div>
                      <div className="flex items-center justify-between border-t border-gray-300 pt-3">
                        <span className="font-semibold text-gray-900">{t('analytics.net_label')}</span>
                        <span className={`font-bold text-lg ${comparison.previous.net >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                          {formatAmount(comparison.previous.net, displayCurrency)}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
                <div className="mt-6 rounded-xl border border-gray-200 bg-gray-50 p-4">
                  <h3 className="font-semibold text-gray-900 mb-3">{t('analytics.changes')}</h3>
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                    <div>
                      <span className="text-sm text-gray-600">{t('analytics.income_change')}</span>
                      <p className={`font-semibold text-lg ${comparison.changes.income_percentage >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                        {formatPercent(comparison.changes.income_percentage)}
                      </p>
                    </div>
            <div>
                      <span className="text-sm text-gray-600">{t('analytics.expense_change')}</span>
                      <p className={`font-semibold text-lg ${comparison.changes.expense_percentage <= 0 ? 'text-green-600' : 'text-red-600'}`}>
                        {formatPercent(comparison.changes.expense_percentage)}
                      </p>
            </div>
            <div>
                      <span className="text-sm text-gray-600">{t('analytics.net_change')}</span>
                      <p className={`font-semibold text-lg ${comparison.changes.net_change >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                        {formatAmount(comparison.changes.net_change, displayCurrency)}
                      </p>
            </div>
          </div>
          </div>
        </ChartCard>
      )}
    </div>

          <div className="space-y-8">
            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
              <h2 className="text-xl font-semibold text-gray-900">{t('analytics.insights_title')}</h2>
              <p className="mt-2 text-sm text-gray-500">{t('analytics.insights_subtitle')}</p>
              <div className="mt-6 space-y-4">
                {insightsAvailable ? (
                  insights.map((insight) => {
                    const severity = insight.severity || 'info';
                    const badgeClass = insightPillStyles[severity] || insightPillStyles.info;
                    return (
                      <div
                        key={`${insight.type}-${insight.goal_id ?? ''}`}
                        className={`rounded-xl px-4 py-3 ${insightSeverityStyles[severity] || insightSeverityStyles.info}`}
                      >
                        <div className="flex items-center justify-between gap-3">
                          <span className="text-sm font-semibold text-gray-900">
                            {renderInsightMessage(insight)}
                          </span>
                          <span className={`rounded-full px-3 py-1 text-xs font-semibold ${badgeClass}`}>
                            {t(`analytics.insight.severity.${severity}`)}
                          </span>
                        </div>
                      </div>
                    );
                  })
                ) : (
                  <p className="text-sm text-gray-500">{t('analytics.insights_empty')}</p>
                )}
              </div>
            </div>

            {predictionsAvailable && (
              <div ref={predictiveRef} className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <h2 className="text-xl font-semibold text-gray-900">{t('analytics.predictive_title')}</h2>
                    <p className="mt-2 text-sm text-gray-500">{t('analytics.predictive_subtitle')}</p>
                  </div>
                  <button
                    onClick={loadAnalytics}
                    className="rounded-lg border border-blue-100 bg-blue-50 px-3 py-1.5 text-sm font-semibold text-blue-600 hover:bg-blue-100 transition-colors"
                  >
                    {t('analytics.predictive_refresh')}
                  </button>
                </div>

                <div className="mt-6 space-y-6">
                  {incomePred && (
                    <div className="rounded-xl border border-emerald-100 bg-emerald-50/70 p-4">
                      <div className="flex items-center justify-between">
                        <h3 className="text-sm font-semibold text-emerald-700 uppercase tracking-wide">
                          {t('analytics.predictive_income_title')}
                        </h3>
                        <span className="text-sm font-semibold text-emerald-700">
                          {formatPercent(incomePred.growth_rate)}
                        </span>
                      </div>
                      <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-3">
                        <div>
                          <span className="text-xs text-emerald-700/80">{t('analytics.predictive_historical_average')}</span>
                          <p className="text-sm font-semibold text-emerald-900">
                            {(incomePred.historical_average == null ? '—' : formatAmount(incomePred.historical_average, displayCurrency))}
                          </p>
                        </div>
                        <div>
                          <span className="text-xs text-emerald-700/80">{t('analytics.predictive_recent_average')}</span>
                          <p className="text-sm font-semibold text-emerald-900">
                            {(incomePred.recent_average == null ? '—' : formatAmount(incomePred.recent_average, displayCurrency))}
                          </p>
                        </div>
                        <div>
                          <span className="text-xs text-emerald-700/80">{t('analytics.predictive_growth_rate')}</span>
                          <p className="text-sm font-semibold text-emerald-900">{formatPercent(incomePred.growth_rate)}</p>
                        </div>
                      </div>
                      <div className="mt-3 space-y-2">
                        {incomePred.predictions?.map((prediction: any) => (
                          <div
                            key={`income-${prediction.month}`}
                            className="flex items-center justify-between rounded-lg bg-white/70 px-3 py-2 text-sm text-emerald-900"
                          >
                            <span>{t('analytics.predictive_month_label', { month: prediction.month })}</span>
                            <span className="font-semibold">
                              {(prediction.predicted_income == null ? '—' : formatAmount(prediction.predicted_income, displayCurrency))} · {t(`analytics.predictive_confidence.${prediction.confidence ?? 'medium'}`)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {expensePred && (
                    <div className="rounded-xl border border-rose-100 bg-rose-50/70 p-4">
                      <div className="flex items-center justify-between">
                        <h3 className="text-sm font-semibold text-rose-700 uppercase tracking-wide">
                          {t('analytics.predictive_expense_title')}
                        </h3>
                        <span className="text-sm font-semibold text-rose-700">
                          {formatPercent(expensePred.growth_rate)}
                        </span>
                      </div>
                      <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-3">
                        <div>
                          <span className="text-xs text-rose-700/80">{t('analytics.predictive_historical_average')}</span>
                          <p className="text-sm font-semibold text-rose-900">
                            {(expensePred.historical_average == null ? '—' : formatAmount(expensePred.historical_average, displayCurrency))}
                          </p>
                        </div>
                        <div>
                          <span className="text-xs text-rose-700/80">{t('analytics.predictive_recent_average')}</span>
                          <p className="text-sm font-semibold text-rose-900">
                            {(expensePred.recent_average == null ? '—' : formatAmount(expensePred.recent_average, displayCurrency))}
                          </p>
                        </div>
                        <div>
                          <span className="text-xs text-rose-700/80">{t('analytics.predictive_growth_rate')}</span>
                          <p className="text-sm font-semibold text-rose-900">{formatPercent(expensePred.growth_rate)}</p>
                        </div>
                      </div>
                      <div className="mt-3 space-y-2">
                        {expensePred.predictions?.map((prediction: any) => (
                          <div
                            key={`expense-${prediction.month}`}
                            className="flex items-center justify-between rounded-lg bg-white/70 px-3 py-2 text-sm text-rose-900"
                          >
                            <span>{t('analytics.predictive_month_label', { month: prediction.month })}</span>
                            <span className="font-semibold">
                              {(prediction.predicted_expense == null ? '—' : formatAmount(prediction.predicted_expense, displayCurrency))} · {t(`analytics.predictive_confidence.${prediction.confidence ?? 'medium'}`)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {goalPredictions.length > 0 && (
                    <div className="rounded-xl border border-purple-100 bg-purple-50/70 p-4">
                      <h3 className="text-sm font-semibold text-purple-700 uppercase tracking-wide mb-3">
                        {t('analytics.predictive_goals_title')}
                      </h3>
                      <div className="space-y-3">
                        {goalPredictions.map((prediction: any) => (
                          <div
                            key={prediction.goal_id}
                            className="rounded-lg bg-white/80 px-3 py-3 text-sm text-purple-900"
                          >
                            <div className="flex items-center justify-between">
                              <p className="font-semibold">{prediction.goal_title}</p>
                              <span
                                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                                  prediction.achievable ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'
                                }`}
                              >
                                {prediction.achievable
                                  ? t('analytics.predictive_goal_status_positive')
                                  : t('analytics.predictive_goal_status_negative')}
                              </span>
                            </div>
                            <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
                              <span className="text-xs text-purple-700/80">
                                {t('analytics.predictive_goal_required_daily', {
                                  amount: formatAmount(prediction.required_daily ?? 0, displayCurrency),
                                })}
                              </span>
                              <span className="text-xs text-purple-700/80">
                                {t('analytics.predictive_goal_historical_daily', {
                                  amount: formatAmount(prediction.historical_daily ?? 0, displayCurrency),
                                })}
                              </span>
                            </div>
                            <p className="mt-2 text-xs text-purple-600">
                              {t(`analytics.predictive_confidence.${prediction.confidence ?? 'medium'}`)}
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </section>
      </div>
    </ErrorBoundary>
  );
}
