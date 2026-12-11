'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { debtAnalysisAPI } from '@/lib/api';
import DebtSummaryCard from '@/components/DebtSummaryCard';
import DebtCard from '@/components/DebtCard';
import Loading, { SkeletonHero, SkeletonSummaryCard, SkeletonGrid } from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { formatAmount } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { usePreferences } from '@/contexts/PreferencesContext';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { Icon } from '@/components/Icon';

export default function DebtAnalysisPage() {
  const router = useRouter();
  const { preferences } = usePreferences();
  const { t } = useLanguage();
  const [summary, setSummary] = useState<any>(null);
  const [debtToIncomeRatio, setDebtToIncomeRatio] = useState<any>(null);
  const [payoffStrategy, setPayoffStrategy] = useState<any>(null);
  const [priorityDebts, setPriorityDebts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'summary' | 'ratio' | 'strategy' | 'priority'>('summary');

  const { execute: loadSummary } = useApi({ showErrorToast: true });
  const { execute: loadRatio } = useApi({ showErrorToast: true });
  const { execute: loadStrategy } = useApi({ showErrorToast: true });
  const { execute: loadPriority } = useApi({ showErrorToast: true });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [summaryData, ratioData, strategyData, priorityData] = await Promise.all([
        loadSummary(() => debtAnalysisAPI.summary()).catch((err) => {
          console.warn('Failed to load debt summary:', err);
          return null;
        }),
        loadRatio(() => debtAnalysisAPI.debtToIncomeRatio()).catch((err) => {
          console.warn('Failed to load debt-to-income ratio:', err);
          return null;
        }),
        loadStrategy(() => debtAnalysisAPI.payoffStrategy()).catch((err) => {
          console.warn('Failed to load payoff strategy:', err);
          return null;
        }),
        loadPriority(() => debtAnalysisAPI.priority()).catch((err) => {
          console.warn('Failed to load priority debts:', err);
          return null;
        }),
      ]);

      if (summaryData) setSummary(summaryData);
      if (ratioData) setDebtToIncomeRatio(ratioData);
      if (strategyData) setPayoffStrategy(strategyData);
      if (priorityData?.debts) setPriorityDebts(priorityData.debts);
    } catch (error) {
      console.error('Error loading analysis:', error);
    } finally {
      setLoading(false);
    }
  };

  const currency = preferences?.currency || summary?.base_currency || 'USD';

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-10 space-y-10">
        <SkeletonHero />
        <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
          <div className="flex flex-wrap gap-2 border-b border-gray-200">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-12 bg-gray-200 rounded-lg w-32"></div>
            ))}
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <SkeletonSummaryCard key={i} />
          ))}
        </div>
        <SkeletonGrid cols={3} />
      </div>
    );
  }

  return (
    <ErrorBoundary>
      <div className="mx-auto max-w-7xl px-4 py-10 space-y-10">
        {/* Hero Section */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-purple-900 via-indigo-900 to-blue-900 p-8 text-white shadow-2xl">
          <div className="absolute inset-0 opacity-50" style={{ backgroundImage: 'radial-gradient(circle at top left, rgba(168,85,247,0.35), transparent 35%), radial-gradient(circle at bottom right, rgba(99,102,241,0.35), transparent 45%)' }} />
          <div className="relative z-10">
            <button
              onClick={() => router.push('/debts')}
              className="mb-6 inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-2 text-sm font-semibold text-purple-100 backdrop-blur transition hover:bg-white/20"
            >
              <span>←</span>
              {t('debt_analysis.back_to_debts')}
            </button>
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-purple-100">
                {t('debt_analysis.hero_badge')}
              </div>
              <div className="space-y-3">
                <h1 className="text-4xl font-black leading-tight text-white lg:text-5xl">
                  {t('debt_analysis.title')}
                </h1>
                <p className="max-w-2xl text-sm text-purple-100 lg:text-base">
                  {t('debt_analysis.subtitle')}
                </p>
              </div>
              {summary && (
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                    <p className="text-xs font-medium uppercase tracking-wider text-purple-200">
                      {t('debt_analysis.metric_debt_to_income')}
                    </p>
                    <p className="mt-2 text-3xl font-bold">
                      {summary.debt_to_income_ratio?.ratio ? `${summary.debt_to_income_ratio.ratio.toFixed(1)}%` : 'N/A'}
                    </p>
                  </div>
                  <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                    <p className="text-xs font-medium uppercase tracking-wider text-purple-200">
                      {t('debt_analysis.metric_completion')}
                    </p>
                    <p className="mt-2 text-3xl font-bold">
                      {summary.completion_percentage?.toFixed(1) || 0}%
                    </p>
                  </div>
                  <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                    <p className="text-xs font-medium uppercase tracking-wider text-purple-200">
                      {t('debt_analysis.metric_active_debts')}
                    </p>
                    <p className="mt-2 text-3xl font-bold">
                      {summary.active_debts_count || 0}
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>

        {/* Tabs */}
        <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
          <div className="flex flex-wrap gap-2 border-b border-gray-200">
            {[
              { id: 'summary', label: t('debt_analysis.tab_summary'), icon: 'chart' },
              { id: 'ratio', label: t('debt_analysis.tab_ratio'), icon: 'trend-up' },
              { id: 'strategy', label: t('debt_analysis.tab_strategy'), icon: 'goals' },
              { id: 'priority', label: t('debt_analysis.tab_priority'), icon: 'sparkles' },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`inline-flex items-center gap-2 px-6 py-3 font-semibold text-sm border-b-2 transition-colors ${
                  activeTab === tab.id
                    ? 'border-purple-600 text-purple-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <Icon name={tab.icon} className="h-4 w-4" />
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {/* Summary Tab */}
        {activeTab === 'summary' && summary && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-4">
              <DebtSummaryCard
                title="إجمالي الديون"
                value={summary.total_debt || 0}
                currency={summary.base_currency || currency}
              />
              <DebtSummaryCard
                title="المبلغ المتبقي"
                value={summary.total_remaining || 0}
                currency={summary.base_currency || currency}
              />
              <DebtSummaryCard
                title="إجمالي المدفوع"
                value={summary.total_paid || 0}
                currency={summary.base_currency || currency}
              />
              <DebtSummaryCard
                title="الدفعات الشهرية"
                value={summary.total_monthly_payments || 0}
                currency={summary.base_currency || currency}
              />
            </div>

            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h3 className="text-lg font-semibold text-gray-900 mb-6">إحصائيات مفصلة</h3>
              <div className="grid grid-cols-2 gap-6 md:grid-cols-4">
                <div className="rounded-2xl border border-gray-100 bg-gradient-to-br from-blue-50 to-indigo-50 p-5">
                  <p className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2">الديون النشطة</p>
                  <p className="text-3xl font-bold text-gray-900">
                    {summary.active_debts_count || 0}
                  </p>
                </div>
                <div className="rounded-2xl border border-gray-100 bg-gradient-to-br from-emerald-50 to-teal-50 p-5">
                  <p className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2">الديون المكتملة</p>
                  <p className="text-3xl font-bold text-emerald-600">
                    {summary.completed_debts_count || 0}
                  </p>
                </div>
                <div className="rounded-2xl border border-gray-100 bg-gradient-to-br from-rose-50 to-red-50 p-5">
                  <p className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2">الديون المتأخرة</p>
                  <p className="text-3xl font-bold text-red-600">
                    {summary.overdue_count || 0}
                  </p>
                </div>
                <div className="rounded-2xl border border-gray-100 bg-gradient-to-br from-purple-50 to-indigo-50 p-5">
                  <p className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2">نسبة الإتمام</p>
                  <p className="text-3xl font-bold text-purple-600">
                    {summary.completion_percentage?.toFixed(1) || 0}%
                  </p>
                </div>
              </div>
            </div>

            {summary.debt_to_income_ratio && (
              <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
                <h3 className="text-lg font-semibold text-gray-900 mb-6">
                  نسبة الدين إلى الدخل
                </h3>
                <div className="space-y-4">
                  <div className="flex justify-between items-center p-6 rounded-2xl bg-gradient-to-br from-purple-50 to-indigo-50">
                    <span className="text-lg font-semibold text-gray-700">النسبة</span>
                    <span className="text-4xl font-bold text-purple-600">
                      {summary.debt_to_income_ratio.ratio?.toFixed(1) || 0}%
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-gray-600">الحالة</span>
                    <span className={`px-4 py-2 rounded-xl text-sm font-semibold ${
                      summary.debt_to_income_ratio.status === 'healthy'
                        ? 'bg-emerald-100 text-emerald-800'
                        : summary.debt_to_income_ratio.status === 'warning'
                        ? 'bg-amber-100 text-amber-800'
                        : 'bg-red-100 text-red-800'
                    }`}>
                      <span className="inline-flex items-center gap-1">
                        <Icon
                          name={summary.debt_to_income_ratio.status === 'healthy' ? 'success' :
                                summary.debt_to_income_ratio.status === 'warning' ? 'warning' : 'danger'}
                          className="h-4 w-4"
                        />
                        {summary.debt_to_income_ratio.status === 'healthy' ? 'جيدة' :
                         summary.debt_to_income_ratio.status === 'warning' ? 'تحذير' : 'حرجة'}
                      </span>
                    </span>
                  </div>
                  {summary.debt_to_income_ratio.recommendation && (
                    <div className="mt-4 p-4 rounded-2xl bg-blue-50 border border-blue-200">
                      <p className="text-sm font-medium text-blue-900 inline-flex items-center gap-1">
                        <Icon name="idea" className="h-4 w-4 shrink-0" />
                        توصية: {summary.debt_to_income_ratio.recommendation}
                      </p>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Debt to Income Ratio Tab */}
        {activeTab === 'ratio' && debtToIncomeRatio && (
          <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
            <h3 className="text-lg font-semibold text-gray-900 mb-6">
              نسبة الدين إلى الدخل
            </h3>
            <div className="space-y-6">
              <div className="flex justify-between items-center p-8 rounded-2xl bg-gradient-to-br from-purple-50 to-indigo-50">
                <span className="text-xl font-semibold text-gray-700">النسبة الإجمالية</span>
                <span className="text-5xl font-black text-purple-600">
                  {debtToIncomeRatio.ratio?.toFixed(1) || 0}%
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="rounded-2xl border border-gray-100 bg-gradient-to-br from-blue-50 to-indigo-50 p-6 amount-container">
                  <p className="text-sm font-semibold text-gray-600 mb-2">الدفعات الشهرية</p>
                  <div className="min-w-0">
                    <AmountDisplay
                      amount={debtToIncomeRatio.total_monthly_debt_payments || 0}
                      currency={currency}
                      size="xl"
                      threshold={currency === 'IQD' ? 1000 : 1000000}
                      className="text-gray-900"
                    />
                  </div>
                </div>
                <div className="rounded-2xl border border-gray-100 bg-gradient-to-br from-emerald-50 to-teal-50 p-6 amount-container">
                  <p className="text-sm font-semibold text-gray-600 mb-2">الدخل الشهري</p>
                  <div className="min-w-0">
                    <AmountDisplay
                      amount={debtToIncomeRatio.monthly_income || 0}
                      currency={currency}
                      size="xl"
                      threshold={currency === 'IQD' ? 1000 : 1000000}
                      className="text-gray-900"
                    />
                  </div>
                </div>
              </div>
              <div className={`p-6 rounded-2xl border-2 ${
                debtToIncomeRatio.status === 'healthy'
                  ? 'bg-emerald-50 border-emerald-200'
                  : debtToIncomeRatio.status === 'warning'
                  ? 'bg-amber-50 border-amber-200'
                  : 'bg-red-50 border-red-200'
              }`}>
                <p className="font-semibold text-gray-900 mb-3 text-lg">الحالة والتوصية:</p>
                <p className="text-sm text-gray-700 leading-relaxed">
                  {debtToIncomeRatio.recommendation || 'لا توجد توصية متاحة'}
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Payoff Strategy Tab */}
        {activeTab === 'strategy' && payoffStrategy && (
          <div className="space-y-6">
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                استراتيجية سداد الديون المقترحة
              </h3>
              <p className="text-gray-600 mb-8 leading-relaxed">
                {payoffStrategy.message}
              </p>

              {payoffStrategy.steps && payoffStrategy.steps.length > 0 ? (
                <div className="space-y-4">
                  {payoffStrategy.steps.map((step: any, index: number) => (
                    <div
                      key={index}
                      className={`p-6 rounded-2xl border-2 ${
                        step.priority === 'high'
                          ? 'bg-red-50 border-red-200'
                          : step.priority === 'medium'
                          ? 'bg-amber-50 border-amber-200'
                          : 'bg-blue-50 border-blue-200'
                      }`}
                    >
                      <div className="flex items-start gap-4">
                        <span className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-purple-600 to-indigo-600 text-white rounded-xl flex items-center justify-center font-bold text-lg shadow-lg">
                          {step.step || index + 1}
                        </span>
                        <div className="flex-1">
                          <h4 className="text-lg font-semibold text-gray-900 mb-3">
                            {step.action}
                          </h4>
                          {step.debts && step.debts.length > 0 && (
                            <div className="mb-3">
                              <p className="text-sm font-semibold text-gray-700 mb-2">الديون المعنية:</p>
                              <ul className="list-disc list-inside text-sm text-gray-600 space-y-1">
                                {step.debts.map((debt: any, idx: number) => (
                                  <li key={idx}>
                                    {debt.name} -{' '}
                                    <AmountDisplay
                                      amount={debt.remaining}
                                      currency={currency}
                                      size="sm"
                                      threshold={currency === 'IQD' ? 1000 : 1000000}
                                      className="text-gray-700"
                                    />
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                          {step.total_minimum && (
                            <div className="mb-3 p-3 rounded-xl bg-white/80">
                              <p className="text-sm font-semibold text-gray-700">
                                إجمالي الحد الأدنى:{' '}
                                <span className="text-purple-600">
                                  <AmountDisplay
                                    amount={step.total_minimum}
                                    currency={currency}
                                    size="sm"
                                    threshold={currency === 'IQD' ? 1000 : 1000000}
                                    className="text-purple-600"
                                  />
                                </span>
                              </p>
                            </div>
                          )}
                          {step.recommended_order && step.recommended_order.length > 0 && (
                            <div className="mt-4 p-4 rounded-xl bg-white/80">
                              <p className="text-sm font-semibold text-gray-700 mb-2">
                                الترتيب المقترح:
                              </p>
                              <ol className="list-decimal list-inside text-sm text-gray-600 space-y-1">
                                {step.recommended_order.map((debt: any, idx: number) => (
                                  <li key={idx}>
                                    {debt.name} -{' '}
                                    <AmountDisplay
                                      amount={debt.remaining}
                                      currency={currency}
                                      size="sm"
                                      threshold={currency === 'IQD' ? 1000 : 1000000}
                                      className="text-gray-700"
                                    />
                                  </li>
                                ))}
                              </ol>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="rounded-2xl border border-dashed border-gray-200 bg-gray-50/80 p-8 text-center">
                  <p className="text-gray-500">لا توجد خطوات مقترحة</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Priority Debts Tab */}
        {activeTab === 'priority' && (
          <div className="space-y-6">
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                أولويات السداد
              </h3>
              <p className="text-gray-600">
                الديون مرتبة حسب الأولوية (المتأخرة أولاً، ثم الأعلى دفعة شهرية)
              </p>
            </div>

            {priorityDebts.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-gray-200 bg-gray-50/80 p-8 text-center">
                <p className="text-gray-500">لا توجد ديون نشطة</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
                {priorityDebts.map((debt, index) => (
                  <div key={debt.id} className="relative">
                    <div className="absolute -top-3 -right-3 w-10 h-10 bg-gradient-to-br from-purple-600 to-indigo-600 text-white rounded-full flex items-center justify-center font-bold text-sm shadow-lg z-10">
                      {index + 1}
                    </div>
                    <div className="rounded-2xl border border-gray-100 bg-gradient-to-br from-purple-50 to-indigo-50 p-5 shadow-lg">
                      <DebtCard debt={debt} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </ErrorBoundary>
  );
}
