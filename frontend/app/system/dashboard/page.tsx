'use client';

import { useEffect, useState, useMemo } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { analyticsAPI, goalsAPI, insightsAPI, aiAPI } from '@/lib/api';
import GoalCard from '@/components/GoalCard';
import { formatAmount } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import Loading, { SkeletonCard } from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePreferences } from '@/contexts/PreferencesContext';
import { Icon } from '@/components/Icon';

export default function DashboardPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [summary, setSummary] = useState<any>(null);
  const [goals, setGoals] = useState<any[]>([]);
  const [insights, setInsights] = useState<any[]>([]);
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [displayName, setDisplayName] = useState<string>('');
  
  const { execute: loadSummary, loading: loadingSummary } = useApi({ showErrorToast: true });
  const { execute: loadGoals, loading: loadingGoals } = useApi({ showErrorToast: true });
  const { execute: loadInsights, loading: loadingInsights } = useApi({ showErrorToast: true });
  const { execute: loadRecommendations, loading: loadingRecommendations } = useApi({ showErrorToast: false });
  const { preferences } = usePreferences();

  const loading = loadingSummary || loadingGoals || loadingInsights;

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const storedName = localStorage.getItem('user_display_name');
      if (storedName) {
        setDisplayName(storedName);
      }
    }
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [summaryData, goalsData, insightsData, recommendationsData] = await Promise.all([
        loadSummary(() => analyticsAPI.summary()),
        loadGoals(() => goalsAPI.progress()),
        loadInsights(() => insightsAPI.active()),
        loadRecommendations(() => aiAPI.getRecommendations()).catch(() => null), // Don't fail if AI is not available
      ]);
      
      if (summaryData) {
        // useApi hook returns response.data directly, so summaryData is already the API response
        // Debug: Log the raw API response
        if (typeof window !== 'undefined') {
          console.log('📥 System Dashboard - Raw API Response:', {
            summaryDataKeys: summaryData ? Object.keys(summaryData) : [],
            hasAllTime: !!summaryData?.all_time,
            allTime: summaryData?.all_time,
            allTimeTotalIncome: summaryData?.all_time?.total_income,
            allTimeTotalExpense: summaryData?.all_time?.total_expense,
            allTimeNetIncome: summaryData?.all_time?.net_income,
            metrics: summaryData?.metrics,
          });
          
          if (!summaryData?.all_time) {
            console.error('❌ System Dashboard: all_time is missing from API response!');
          } else {
            console.log('✅ System Dashboard: all_time exists:', {
              total_income: summaryData.all_time.total_income,
              total_expense: summaryData.all_time.total_expense,
              net_income: summaryData.all_time.net_income,
            });
          }
        }
        
        setSummary(summaryData);
      }
      const nameFromSummary =
        summaryData?.user?.full_name || summaryData?.user?.username;
      if (nameFromSummary) {
        setDisplayName(nameFromSummary);
        if (typeof window !== 'undefined') {
          localStorage.setItem('user_display_name', nameFromSummary);
        }
      }
      if (goalsData) setGoals(goalsData.goals || []);
      if (insightsData) setInsights(insightsData.insights || []);
      if (recommendationsData) setRecommendations(recommendationsData.slice(0, 5)); // Top 5 recommendations
    } catch (error) {
      console.error('Error loading dashboard data:', error);
      // Error toast is already shown by useApi hook
    }
  };

  const baseCurrency = useMemo(() => {
    return summary?.base_currency || preferences.currency || 'USD';
  }, [preferences.currency, summary]);

  const metrics = summary?.metrics ?? {};
  
  // CRITICAL: Always use all_time for current balance (what user actually has)
  // Dashboard should show ALL-TIME totals, not just current month
  const allTimeData = summary?.all_time;
  
  // Check if all_time exists and has valid data
  const hasAllTimeData = allTimeData && 
    typeof allTimeData === 'object' &&
    (allTimeData.total_income !== undefined || 
     allTimeData.total_expense !== undefined || 
     allTimeData.net_income !== undefined);
  
  // Helper function to safely get numeric value
  const getNumericValue = (value: any): number => {
    if (value === undefined || value === null) return 0;
    const num = Number(value);
    return isNaN(num) ? 0 : num;
  };
  
  // FORCE use all_time for current balance display
  // This ensures we show what user actually has (all transactions), not just current month
  const totalIncome = hasAllTimeData && allTimeData.total_income !== undefined
    ? getNumericValue(allTimeData.total_income)  // Use all-time income
    : (metrics?.total_income !== undefined ? getNumericValue(metrics.total_income) : 0);
  
  const totalExpense = hasAllTimeData && allTimeData.total_expense !== undefined
    ? getNumericValue(allTimeData.total_expense)  // Use all-time expense
    : (metrics?.total_expense !== undefined ? getNumericValue(metrics.total_expense) : 0);
  
  // Use all_time.net_income if available (more accurate), otherwise calculate from totals
  const netIncome = hasAllTimeData && allTimeData.net_income !== undefined
    ? getNumericValue(allTimeData.net_income)  // Use all-time net income directly
    : (totalIncome - totalExpense);  // Fallback: calculate from totals
  const savingRate = Number(metrics.saving_rate ?? 0);
  const incomeGrowth = Number(metrics.income_growth ?? 0);

  const forecast = summary?.forecast ?? {};
  const projectedCashflow = forecast.projected_cashflow == null ? null : Number(forecast.projected_cashflow);
  const projectedCashflowEstimated = projectedCashflow !== null;
  const forecastLabel = projectedCashflow === null ? t('analytics.predictive_confidence.insufficient_data') : t('dashboard.next_30_days');

  const cashflowTrend = Array.isArray(summary?.cashflow?.trend)
    ? summary.cashflow.trend.slice(-12)
    : [];
  const maxTrendValue = cashflowTrend.length
    ? Math.max(...cashflowTrend.map((point: any) => {
        const val = Number(point?.net ?? point?.value ?? 0);
        return isNaN(val) ? 0 : Math.abs(val);
      })) || 1
    : 1;

  const achievedGoals = goals.filter(
    (goal: any) => (goal.status ?? '').toLowerCase() === 'achieved'
  );
  const overallGoalCompletion = goals.length
    ? Math.min(
        100,
        goals.reduce(
          (acc, goal) => acc + Number(goal.progress_percentage ?? 0),
          0
        ) / goals.length
      )
    : 0;

  const healthScore = summary?.financial_health?.score;
  const healthStatusKey =
    healthScore == null ? 'analytics.predictive_confidence.insufficient_data'
    : healthScore >= 75 ? 'dashboard.health_status.strong'
    : healthScore >= 50 ? 'dashboard.health_status.steady'
    : 'dashboard.health_status.attention';

  const recentActivities = Array.isArray(summary?.recent_activity)
    ? summary.recent_activity.slice(0, 4)
    : [];
  const riskAlerts = insights.filter(
    (insight: any) => (insight.severity ?? '').toLowerCase() === 'danger'
  );

  const quickActions = useMemo(
    () => [
      {
        title: t('dashboard.add_income_action'),
        description: t('dashboard.add_income_hint'),
        href: '/income',
        accent: 'from-emerald-500 to-teal-500',
        icon: 'add-income',
      },
      {
        title: t('dashboard.add_expense_action'),
        description: t('dashboard.add_expense_hint'),
        href: '/expenses',
        accent: 'from-rose-500 to-orange-500',
        icon: 'add-expense',
      },
      {
        title: t('dashboard.create_invoice_action'),
        description: t('dashboard.create_invoice_hint'),
        href: '/invoices',
        accent: 'from-purple-500 to-indigo-500',
        icon: 'invoices',
      },
      {
        title: t('dashboard.view_reports_action'),
        description: t('dashboard.view_reports_hint'),
        href: '/reports',
        accent: 'from-blue-500 to-cyan-500',
        icon: 'reports',
      },
    ],
    [t]
  );

  const handleQuickAction = (href: string) => {
    router.push(href);
  };

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-8">{t('dashboard.title')}</h1>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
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
        {/* Welcome Section - OVERVIEW OF YOUR FINANCIAL HEALTH */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-slate-900 via-blue-900 to-indigo-900 p-8 text-white shadow-2xl">
          <div className="absolute inset-0 opacity-60" style={{ backgroundImage: 'radial-gradient(circle at top left, rgba(59,130,246,0.35), transparent 45%), radial-gradient(circle at bottom right, rgba(165,180,252,0.35), transparent 40%)' }} />
          <div className="relative z-10">
            <div className="flex items-center justify-between">
              <div>
                <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-blue-100 mb-4">
                  {t('dashboard.overview')}
                </div>
                <h1 className="text-4xl font-black leading-tight lg:text-5xl mb-2">
                  {t('dashboard.welcome_back', {
                    name: displayName || summary?.user?.full_name || summary?.user?.username || t('dashboard.welcome_fallback'),
                  })}
                </h1>
                <p className="text-sm text-blue-100 lg:text-base">
                  {t('dashboard.recorded_net_flow')}
                </p>
              </div>
              <div className="hidden md:flex items-center gap-6">
                <div className="text-center">
                  <p className="text-xs font-medium uppercase tracking-wider text-blue-200 mb-2">
                    {t('dashboard.saving_rate')}
                  </p>
                  <p className="text-4xl font-bold">{metrics.saving_rate == null ? '—' : `${savingRate.toFixed(1)}%`}</p>
                  <div className="mt-2 h-2 w-24 mx-auto overflow-hidden rounded-full bg-white/20">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-emerald-400 to-cyan-300"
                      style={{ width: `${Math.min(100, Math.max(0, savingRate))}%` }}
                    />
                  </div>
                </div>
                <div className="text-center">
                  <p className="text-xs font-medium uppercase tracking-wider text-blue-200 mb-2">
                    {t('dashboard.health_score')}
                  </p>
                  <p className="text-4xl font-bold">{healthScore == null ? '—' : `${healthScore}/100`}</p>
                  <p className="mt-2 text-xs text-blue-100">
                    {t(healthStatusKey)}
                  </p>
                </div>
              </div>
            </div>
            <div className="mt-6 grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="rounded-2xl bg-white/10 p-4 backdrop-blur text-center">
                <p className="text-xs font-medium uppercase tracking-wider text-blue-200 mb-2">
                  نمو الدخل
                </p>
                <p className={`text-2xl font-bold ${incomeGrowth >= 0 ? 'text-emerald-300' : 'text-rose-300'}`}>
                  {incomeGrowth >= 0 ? '▲' : '▼'} {metrics.income_growth == null ? '—' : `${Math.abs(incomeGrowth).toFixed(1)}%`}
                </p>
                <p className="mt-1 text-xs text-blue-100">
                  {t('dashboard.period', { period: summary?.period || forecastLabel })}
                </p>
              </div>
              <div className="rounded-2xl bg-white/10 p-4 backdrop-blur text-center">
                <p className="text-xs font-medium uppercase tracking-wider text-blue-200 mb-2">
                  التدفق المتوقع{projectedCashflowEstimated ? ' ≈' : ''}
                </p>
                <div className="min-w-0">
                  <AmountDisplay
                    amount={projectedCashflow}
                    currency={baseCurrency}
                    size="sm"
                    threshold={baseCurrency === 'IQD' ? 1000 : 1000000}
                    className="text-white font-bold"
                  />
                </div>
                <p className="mt-1 text-xs text-blue-100">
                  {forecastLabel}{projectedCashflowEstimated ? ' · تقديري' : ''}
                </p>
              </div>
              <div className="rounded-2xl bg-white/10 p-4 backdrop-blur text-center">
                <p className="text-xs font-medium uppercase tracking-wider text-blue-200 mb-2">
                  الأهداف النشطة
                </p>
                <p className="text-2xl font-bold text-white">{goals.length}</p>
                <p className="mt-1 text-xs text-blue-100">
                  {achievedGoals.length} مكتملة
                </p>
              </div>
              <div className="rounded-2xl bg-white/10 p-4 backdrop-blur text-center">
                <p className="text-xs font-medium uppercase tracking-wider text-blue-200 mb-2">
                  التنبيهات
                </p>
                <p className="text-2xl font-bold text-white">{riskAlerts.length}</p>
                <p className="mt-1 text-xs text-blue-100">
                  {riskAlerts.length > 0 ? 'تحتاج متابعة' : 'كل شيء مستقر'}
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Current Balance Card - النقد الحالي */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-emerald-600 via-teal-600 to-cyan-600 p-8 text-white shadow-2xl">
          <div className="absolute inset-0 opacity-20" style={{ backgroundImage: 'radial-gradient(circle at top right, rgba(255,255,255,0.3), transparent 50%)' }} />
          <div className="relative z-10">
            <div className="flex items-center justify-between mb-6">
              <div>
                <div className="inline-flex items-center gap-2 rounded-full bg-white/20 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-white mb-3">
                  <Icon name="money" className="h-4 w-4" /> {t('dashboard.recorded_net_flow')}
                </div>
                <h2 className="text-2xl font-bold text-white mb-2">
                  {t('dashboard.recorded_net_flow')}
                </h2>
                <p className="text-sm text-white/80">
                  {t('dashboard.recorded_net_flow_description')}
                </p>
              </div>
            </div>
            <div className="grid gap-6 md:grid-cols-3">
              <div className="bg-white/10 backdrop-blur rounded-2xl p-6 border border-white/20">
                <p className="text-xs font-medium uppercase tracking-wider text-white/80 mb-2">
                  {t('dashboard.all_time_income')}
                </p>
                <div className="min-w-0">
                  <AmountDisplay
                    amount={totalIncome}
                    currency={baseCurrency}
                    size="xl"
                    threshold={baseCurrency === 'IQD' ? 1000 : 1000000}
                    className="text-white font-bold"
                  />
                </div>
              </div>
              <div className="bg-white/10 backdrop-blur rounded-2xl p-6 border border-white/20">
                <p className="text-xs font-medium uppercase tracking-wider text-white/80 mb-2">
                  {t('dashboard.all_time_expense')}
                </p>
                <div className="min-w-0">
                  <AmountDisplay
                    amount={totalExpense}
                    currency={baseCurrency}
                    size="xl"
                    threshold={baseCurrency === 'IQD' ? 1000 : 1000000}
                    className="text-white font-bold"
                  />
                </div>
              </div>
              <div className="bg-white/20 backdrop-blur rounded-2xl p-6 border-2 border-white/30">
                <p className="text-xs font-medium uppercase tracking-wider text-white/90 mb-2">
                  {t('dashboard.recorded_net_flow')}
                </p>
                <div className="min-w-0">
                  <AmountDisplay
                    amount={netIncome}
                    currency={baseCurrency}
                    size="xl"
                    threshold={baseCurrency === 'IQD' ? 10000000 : 10000000}
                    className="text-white font-black text-4xl"
                  />
                </div>
                <p className="mt-3 flex items-center gap-1 text-xs text-white/70">
                  <Icon name={netIncome >= 0 ? 'success' : 'warning'} className="h-3.5 w-3.5" />
                  {netIncome >= 0 ? t('dashboard.positive_net_flow') : t('dashboard.negative_net_flow')}
                </p>
              </div>
            </div>
          </div>
        </section>

        <div className="grid gap-6 xl:grid-cols-[minmax(0,2.2fr)_minmax(0,1fr)]">
          <section className="space-y-6">
            <div className="grid gap-6 md:grid-cols-2">
              <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-semibold text-gray-900">
                    {t('dashboard.goal_overview')}
                  </h2>
                  <Link
                    href="/goals"
                    className="text-sm font-semibold text-blue-600 transition hover:text-blue-700"
                  >
                    {t('dashboard.view_all')}
                  </Link>
                </div>
                <p className="mt-1 text-sm text-gray-500">{t('dashboard.goal_completion')}</p>
                <div className="mt-6 flex items-center gap-6">
                  <div className="relative flex h-24 w-24 items-center justify-center">
                    <svg className="h-full w-full -rotate-90" viewBox="0 0 36 36">
                      <path
                        className="text-gray-200"
                        strokeDasharray="100, 100"
                        strokeLinecap="round"
                        strokeWidth="4"
                        stroke="currentColor"
                        fill="none"
                        d="M18 2.0845
                          a 15.9155 15.9155 0 0 1 0 31.831
                          a 15.9155 15.9155 0 0 1 0 -31.831"
                      />
                      <path
                        className="text-blue-500"
                        strokeDasharray={`${overallGoalCompletion}, 100`}
                        strokeLinecap="round"
                        strokeWidth="4"
                        stroke="currentColor"
                        fill="none"
                        d="M18 2.0845
                          a 15.9155 15.9155 0 0 1 0 31.831
                          a 15.9155 15.9155 0 0 1 0 -31.831"
                      />
                    </svg>
                    <div className="absolute inset-0 flex flex-col items-center justify-center">
                      <span className="text-xl font-bold text-gray-900">{overallGoalCompletion.toFixed(0)}%</span>
                      <span className="text-[10px] uppercase text-gray-500">{t('dashboard.overall_progress')}</span>
                    </div>
                  </div>
                  <div className="flex flex-1 flex-col gap-3">
                    <div>
                      <p className="text-sm font-semibold text-gray-700">
                        {t('dashboard.achieved_goals')}
                      </p>
                      <p className="text-sm text-gray-500">
                        {achievedGoals.length} / {goals.length || 0}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-gray-700">
                        {t('dashboard.active_goals')}
                      </p>
                      <p className="text-sm text-gray-500">
                        {goals.length - achievedGoals.length}
                      </p>
                    </div>
                  </div>
                </div>
                {goals.length === 0 ? (
                  <div className="mt-6 rounded-2xl border border-dashed border-gray-200 p-4 text-center text-sm text-gray-500">
                    {t('dashboard.no_goals')}
                  </div>
                ) : (
                  <div className="mt-6 grid gap-4 sm:grid-cols-2">
                    {goals.slice(0, 2).map((goal: any) => (
                      <GoalCard key={goal.id} goal={goal} />
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
                <div className="flex items-baseline justify-between mb-6">
                  <div>
                    <h2 className="text-lg font-semibold text-gray-900">
                      {t('dashboard.financial_health')}
                    </h2>
                    <p className="text-sm text-gray-500">
                      {t('dashboard.health_score')} {healthScore == null ? '—' : `${healthScore}/100`}
                    </p>
                  </div>
                  <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-600">
                    {t(healthStatusKey)}
                  </span>
                </div>
                <div className="mt-6">
                  <p className="text-xs font-semibold uppercase tracking-widest text-gray-400 mb-4">
                    {t('dashboard.cashflow_pulse')}
                  </p>
                  <div className="flex h-32 items-end gap-2">
                    {cashflowTrend.length === 0 ? (
                      <div className="flex h-full w-full items-center justify-center rounded-xl border border-dashed border-gray-200 text-xs text-gray-400">
                        {t('dashboard.no_cashflow')}
                      </div>
                    ) : (
                      cashflowTrend.map((point: any, index: number) => {
                        const value = Number(point?.net ?? point?.value ?? 0);
                        const safeValue = isNaN(value) ? 0 : value;
                        const safeMaxTrendValue = isNaN(maxTrendValue) || maxTrendValue === 0 ? 1 : maxTrendValue;
                        const calculatedHeight = (Math.abs(safeValue) / safeMaxTrendValue) * 80;
                        const height = isNaN(calculatedHeight) ? 12 : Math.max(12, calculatedHeight);
                        const isPositive = safeValue >= 0;
                        return (
                          <div key={index} className="flex flex-1 flex-col items-center gap-1">
                            <div
                              className={`w-full rounded-t-xl transition-all hover:opacity-80 ${isPositive ? 'bg-emerald-500' : 'bg-rose-500'}`}
                              style={{ height: `${height}px` }}
                              title={`${point?.label ?? ''}: ${formatAmount(safeValue, baseCurrency)}`}
                            />
                            <span className="text-[10px] text-gray-400">
                              {point?.label ?? ''}
                            </span>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
                <div className="mt-6 pt-6 border-t border-gray-200">
                  <div className="grid grid-cols-3 gap-4 text-center">
                    <div>
                      <p className="text-xs text-gray-500 mb-1">متوسط الشهري</p>
                      <p className="text-sm font-semibold text-gray-900">
                        {formatAmount(Number(metrics.average_expense ?? 0), baseCurrency)}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500 mb-1">معدل الادخار</p>
                      <p className="text-sm font-semibold text-emerald-600">
                        {metrics.saving_rate == null ? '—' : `${savingRate.toFixed(1)}%`}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500 mb-1">نمو الدخل</p>
                      <p className={`text-sm font-semibold ${incomeGrowth >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                        {incomeGrowth >= 0 ? '+' : ''}{incomeGrowth.toFixed(1)}%
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold text-gray-900">
                  {t('dashboard.quick_actions')}
                </h2>
              </div>
              <div className="mt-6 grid gap-4 sm:grid-cols-2">
                {quickActions.map((action) => (
                  <button
                    key={action.href}
                    onClick={() => handleQuickAction(action.href)}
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
          </section>

          <aside className="space-y-6">
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold text-gray-900">
                  {t('dashboard.forecast')}
                </h2>
                <Link
                  href="/analytics"
                  className="text-xs font-semibold text-blue-600 transition hover:text-blue-700"
                >
                  {t('dashboard.view_details')}
                </Link>
              </div>
              <p className="mt-1 text-sm text-gray-500">{forecastLabel}{projectedCashflowEstimated ? ' · تقديري' : ''}</p>
              <div className="mt-6 rounded-2xl bg-gradient-to-br from-blue-50 to-emerald-50 p-5">
                <p className="text-xs font-semibold uppercase tracking-widest text-blue-500">
                  {t('dashboard.projected_cashflow')}
                </p>
                <div className="mt-3 min-w-0">
                  <AmountDisplay
                    amount={projectedCashflow}
                    currency={baseCurrency}
                    size="xl"
                    threshold={baseCurrency === 'IQD' ? 1000 : 1000000}
                    className="text-gray-900"
                  />
                </div>
                <p className="mt-2 text-xs text-gray-600">
                  {t('dashboard.next_30_days')}
                </p>
              </div>
            </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h2 className="text-lg font-semibold text-gray-900">
                {t('dashboard.recent_activity')}
              </h2>
              <div className="mt-4 space-y-3">
                {recentActivities.length === 0 ? (
                  <p className="text-sm text-gray-500">{t('dashboard.no_activity')}</p>
                ) : (
                  recentActivities.map((activity: any, index: number) => (
                    <div key={index} className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4">
                      <p className="text-sm font-semibold text-gray-800">
                        {activity?.title ?? t('dashboard.activity_generic')}
                      </p>
                      <p className="mt-1 text-xs text-gray-500">
                        {activity?.description ?? activity?.message ?? ''}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold text-gray-900">
                  {t('dashboard.risk_alerts')}
                </h2>
              </div>
              <div className="mt-4 space-y-3">
                {riskAlerts.length === 0 ? (
                  <p className="text-sm text-gray-500">{t('dashboard.no_alerts')}</p>
                ) : (
                  riskAlerts.map((alert: any, index: number) => (
                    <div key={index} className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-rose-700">
                      <p className="text-sm font-semibold">{alert.title ?? t('dashboard.alert_high')}</p>
                      <p className="mt-1 text-xs text-rose-600">{alert.message}</p>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* AI Recommendations Widget */}
            {recommendations.length > 0 && (
              <div className="rounded-3xl bg-gradient-to-br from-blue-50 to-indigo-50 p-6 shadow-lg ring-1 ring-gray-100">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-lg font-semibold text-gray-900">
                    {t('dashboard.ai_recommendations')}
                  </h2>
                  {recommendations.filter((r: any) => r.priority === 'urgent').length > 0 && (
                    <span className="flex h-3 w-3">
                      <span className="animate-ping absolute inline-flex h-3 w-3 rounded-full bg-red-400 opacity-75"></span>
                      <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500"></span>
                    </span>
                  )}
                </div>
                <div className="space-y-3">
                  {recommendations.slice(0, 3).map((rec: any) => (
                    <div
                      key={rec.id}
                      className={`rounded-2xl border p-4 ${
                        rec.priority === 'urgent' 
                          ? 'border-red-300 bg-red-50 dark:bg-red-900/20' 
                          : rec.priority === 'high'
                          ? 'border-orange-300 bg-orange-50 dark:bg-orange-900/20'
                          : 'border-blue-200 bg-white dark:bg-gray-800'
                      }`}
                    >
                      <div className="flex items-start gap-2">
                        <Icon name={rec.priority === 'urgent' ? 'danger' : rec.priority === 'high' ? 'warning' : 'idea'} className="h-5 w-5" />
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-semibold text-gray-900 dark:text-white truncate">
                            {rec.title}
                          </p>
                          <p className="mt-1 text-xs text-gray-600 dark:text-gray-400 line-clamp-2">
                            {rec.message}
                          </p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
                <Link
                  href="/system/ai/recommendations"
                  className="mt-4 block text-center text-sm font-semibold text-blue-600 hover:text-blue-700 transition-colors"
                >
                  {t('dashboard.view_all_recommendations')} →
                </Link>
              </div>
            )}
          </aside>
        </div>
      </div>
    </ErrorBoundary>
  );
}

