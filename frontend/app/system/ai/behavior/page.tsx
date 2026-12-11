'use client';

import { useEffect, useMemo, useState } from 'react';
import { aiAPI } from '@/lib/api';
import { useApi } from '@/hooks/useApi';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePreferences } from '@/contexts/PreferencesContext';
import { formatAmount } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const COLORS = ['#22d3ee', '#34d399', '#fbbf24', '#fb7185', '#c084fc'];

export default function BehaviorProfilePage() {
  const { t } = useLanguage();
  const { preferences } = usePreferences();
  const [profile, setProfile] = useState<any>(null);
  const [refreshing, setRefreshing] = useState(false);
  const { execute: loadProfile, loading } = useApi({ showErrorToast: true });

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadData = async () => {
    try {
      const data = await loadProfile(() => aiAPI.getBehavior());
      if (data) setProfile(data);
    } catch (error) {
      console.error('Error loading behavior profile:', error);
    }
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadData();
    setRefreshing(false);
  };

  const isLoadingState = loading && !profile;
  const isEmptyState = !loading && !profile;

  const healthScore = profile?.financial_health_score || 50;
  const riskLevel = profile?.risk_level || 'medium';

  const expenseCategoriesData = (profile?.top_expense_categories || []).map((cat: any) => ({
    name: cat.category,
    value: cat.percentage,
    amount: cat.amount,
  }));

  const incomeSourcesData = (profile?.top_income_sources || []).map((src: any) => ({
    name: src.source,
    value: src.percentage,
    amount: src.amount,
  }));

  const metricCards = useMemo(
    () => [
      {
        label: t('ai.behavior.avg_income'),
        value: formatAmount(profile?.avg_monthly_income || 0, preferences.currency || 'USD'),
        accent: 'from-emerald-400 via-emerald-500 to-teal-500',
      },
      {
        label: t('ai.behavior.avg_expense'),
        value: formatAmount(profile?.avg_monthly_expense || 0, preferences.currency || 'USD'),
        accent: 'from-sky-400 via-indigo-500 to-blue-600',
      },
      {
        label: t('ai.behavior.saving_rate'),
        value: `${Number(profile?.saving_rate || 0).toFixed(1)}%`,
        accent: 'from-amber-400 via-orange-500 to-rose-500',
      },
    ],
    [profile, preferences.currency, t]
  );

  const metadata = profile
    ? [
        { label: t('ai.behavior.data_points'), value: profile.data_points_count || 0 },
        { label: t('ai.behavior.last_updated'), value: profile.last_updated ? new Date(profile.last_updated).toLocaleDateString() : '--' },
        { label: t('ai.behavior.model_version'), value: profile.model_version || '1.0' },
      ]
    : [];

  const timelineInsights = [
    {
      label: t('ai.behavior.activity_frequency'),
      value: profile?.activity_frequency || 'monthly',
      accent: 'bg-blue-500/15 text-blue-500',
    },
    {
      label: t('ai.behavior.goal_completion'),
      value: `${Number(profile?.goal_completion_rate || 0).toFixed(1)}%`,
      accent: 'bg-emerald-500/15 text-emerald-500',
    },
    {
      label: t('ai.behavior.budget_adherence'),
      value: `${Number(profile?.budget_adherence_rate || 0).toFixed(1)}%`,
      accent: 'bg-fuchsia-500/15 text-fuchsia-500',
    },
  ];

  return (
    <div className="min-h-[calc(100vh-6rem)] bg-slate-50/80 py-10 dark:bg-slate-950">
      <div className="mx-auto max-w-6xl space-y-8 px-4 sm:px-6">
        <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-slate-900 via-indigo-900 to-slate-900 p-8 text-white shadow-2xl">
          <div
            className="absolute inset-0 opacity-60"
            style={{
              backgroundImage:
                'radial-gradient(circle at 20% 20%, rgba(56,189,248,0.35), transparent 45%), radial-gradient(circle at 80% 0%, rgba(129,140,248,0.25), transparent 40%)',
            }}
          />
          <div className="relative z-10 flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
            <div>
              <p className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold tracking-wide text-sky-100">
                AI • {t('ai.behavior.health_score')}
              </p>
              <h1 className="mt-4 text-4xl font-black">{t('ai.behavior.title')}</h1>
              <p className="mt-3 max-w-2xl text-sm text-white/70">{t('ai.behavior.subtitle')}</p>
            </div>
            <button
              onClick={handleRefresh}
              disabled={refreshing || isLoadingState}
              className="inline-flex items-center gap-2 rounded-2xl border border-white/20 bg-white/10 px-6 py-3 text-sm font-semibold backdrop-blur transition hover:bg-white/20 disabled:opacity-60"
            >
              <span className="inline-flex h-2 w-2 animate-pulse rounded-full bg-emerald-300" />
              {refreshing ? t('ai.behavior.refreshing') : t('ai.behavior.refresh')}
            </button>
          </div>
          <div className="relative z-10 mt-8 grid gap-4 sm:grid-cols-3">
            {metricCards.map((card, idx) => (
              <div key={card.label} className={`rounded-2xl bg-gradient-to-r ${card.accent} p-4 text-sm shadow-lg shadow-black/30 amount-container`}>
                <p className="text-xs uppercase tracking-[0.3em] text-white/80">{card.label}</p>
                <div className="mt-3 min-w-0">
                  {idx < 2 ? (
                    <AmountDisplay
                      amount={idx === 0 ? profile?.avg_monthly_income || 0 : profile?.avg_monthly_expense || 0}
                      currency={preferences.currency || 'USD'}
                      size="lg"
                      threshold={(preferences.currency || 'USD') === 'IQD' ? 1000 : 1000000}
                      className="text-white"
                    />
                  ) : (
                    <p className="text-2xl font-black text-white">{card.value}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {isLoadingState && (
          <div className="rounded-3xl border border-dashed border-slate-200/70 bg-white/60 p-6 text-center text-slate-600 shadow-inner dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-300">
            <p className="text-sm font-medium">{t('dashboard.loading') || 'Loading...'}</p>
          </div>
        )}

        {isEmptyState && (
          <div className="rounded-3xl border border-dashed border-slate-200/70 bg-white/80 p-10 text-center text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-300">
            <p className="text-lg font-semibold">{t('ai.behavior.no_data')}</p>
            <p className="mt-2 text-sm">{t('ai.behavior.refresh')}</p>
          </div>
        )}

        {profile && (
          <>
            <div className="grid gap-6 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
              <div className="rounded-3xl bg-white p-6 shadow-xl shadow-slate-900/5 dark:bg-slate-900/80">
                <div className="flex flex-col gap-8 md:flex-row md:items-center">
                  <div className="relative h-44 w-44">
                    <div className="absolute inset-0 rounded-[50%] bg-gradient-to-tr from-emerald-200/40 via-transparent to-blue-200/30 blur-3xl" />
                    <svg className="relative z-10 h-full w-full -rotate-90">
                      <circle cx="88" cy="88" r="78" stroke="currentColor" strokeWidth="12" fill="none" className="text-slate-200 dark:text-slate-800" />
                      <circle
                        cx="88"
                        cy="88"
                        r="78"
                        stroke="currentColor"
                        strokeWidth="12"
                        fill="none"
                        strokeLinecap="round"
                        strokeDasharray={`${(healthScore / 100) * 490} 490`}
                        className={`${
                          healthScore >= 75
                            ? 'text-emerald-400'
                            : healthScore >= 50
                            ? 'text-amber-300'
                            : 'text-rose-400'
                        } transition-all duration-500`}
                      />
                    </svg>
                    <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                      <span className="text-xs uppercase tracking-[0.4em] text-slate-400">{t('ai.behavior.health_score')}</span>
                      <span className="text-4xl font-black text-slate-900 dark:text-white">{healthScore}</span>
                    </div>
                  </div>
                  <div className="space-y-4 text-slate-600 dark:text-slate-300">
                    <p className="inline-flex items-center gap-2 rounded-full bg-slate-100 px-4 py-2 text-xs font-semibold text-slate-600 dark:bg-slate-800/70 dark:text-slate-200">
                      <span className="h-2 w-2 rounded-full bg-emerald-400" />
                      {t(`ai.behavior.risk.${riskLevel}`)}
                    </p>
                    <p className="text-base leading-relaxed text-slate-500 dark:text-slate-300">{t('ai.behavior.health_description')}</p>
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div className="rounded-2xl border border-slate-200/60 p-4 dark:border-slate-800">
                        <p className="text-xs uppercase tracking-[0.3em] text-slate-400">{t('ai.behavior.goal_completion')}</p>
                        <p className="mt-2 text-2xl font-semibold text-slate-900 dark:text-white">
                          {Number(profile.goal_completion_rate || 0).toFixed(1)}%
                        </p>
                      </div>
                      <div className="rounded-2xl border border-slate-200/60 p-4 dark:border-slate-800">
                        <p className="text-xs uppercase tracking-[0.3em] text-slate-400">{t('ai.behavior.budget_adherence')}</p>
                        <p className="mt-2 text-2xl font-semibold text-slate-900 dark:text-white">
                          {Number(profile.budget_adherence_rate || 0).toFixed(1)}%
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="rounded-3xl border border-slate-200/80 bg-white/90 p-6 shadow-lg shadow-slate-900/5 dark:border-slate-800 dark:bg-slate-900/80">
                <p className="text-xs font-semibold uppercase tracking-[0.4em] text-slate-400">{t('ai.behavior.metadata')}</p>
                <div className="mt-4 space-y-4">
                  {metadata.map((item) => (
                    <div key={item.label} className="flex items-center justify-between text-sm">
                      <span className="text-slate-500 dark:text-slate-400">{item.label}</span>
                      <span className="font-semibold text-slate-900 dark:text-white">{item.value}</span>
                    </div>
                  ))}
                </div>
                <div className="mt-6 grid gap-3">
                  {timelineInsights.map((insight) => (
                    <div key={insight.label} className="flex items-center gap-3 rounded-2xl border border-slate-100/60 bg-white/70 px-4 py-3 text-sm font-medium text-slate-600 shadow-sm dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-200">
                      <span className={`rounded-full px-3 py-1 text-xs font-semibold ${insight.accent}`}>{insight.label}</span>
                      <span className="text-base font-semibold text-slate-900 dark:text-white">{insight.value}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              {expenseCategoriesData.length > 0 && (
                <div className="rounded-3xl border border-slate-200/80 bg-white/90 p-6 shadow-lg shadow-slate-900/5 dark:border-slate-800 dark:bg-slate-900/80">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-xs uppercase tracking-[0.4em] text-slate-400">{t('ai.behavior.top_expenses')}</p>
                      <h3 className="text-lg font-semibold text-slate-900 dark:text-white">{t('ai.behavior.top_expenses')}</h3>
                    </div>
                  </div>
                  <div className="mt-4 h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={expenseCategoriesData}
                          cx="50%"
                          cy="50%"
                          labelLine={false}
                          label={({ name, percent }) => `${name} ${((Number(percent ?? 0) * 100)).toFixed(0)}%`}
                          outerRadius={90}
                          dataKey="value"
                        >
                          {expenseCategoriesData.map((entry: any, index: number) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip contentStyle={{ backgroundColor: '#0f172acc', borderRadius: '0.75rem', border: 'none' }} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}

              {incomeSourcesData.length > 0 && (
                <div className="rounded-3xl border border-slate-200/80 bg-white/90 p-6 shadow-lg shadow-slate-900/5 dark:border-slate-800 dark:bg-slate-900/80">
                  <p className="text-xs uppercase tracking-[0.4em] text-slate-400">{t('ai.behavior.top_income')}</p>
                  <div className="mt-4 h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={incomeSourcesData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.2} />
                        <XAxis dataKey="name" stroke="#94a3b8" />
                        <YAxis stroke="#94a3b8" />
                        <Tooltip contentStyle={{ backgroundColor: '#0f172acc', borderRadius: '0.75rem', border: 'none' }} />
                        <Bar dataKey="value" fill="#4f46e5" radius={[8, 8, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
