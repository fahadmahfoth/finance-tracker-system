'use client';

import { useEffect, useMemo, useState } from 'react';
import { aiAPI } from '@/lib/api';
import { useApi } from '@/hooks/useApi';
import { useLanguage } from '@/contexts/LanguageContext';
import { Icon } from '@/components/Icon';

interface Recommendation {
  id: number;
  title: string;
  message: string;
  recommendation_type: string;
  priority: 'low' | 'medium' | 'high' | 'urgent';
  confidence_score: number;
  suggested_actions: Array<{ action: string; impact: string }>;
  created_at: string;
}

const PRIORITY_ORDER = ['urgent', 'high', 'medium', 'low'] as const;

export default function RecommendationsPage() {
  const { t } = useLanguage();
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [filterType, setFilterType] = useState<'all' | 'budget' | 'saving' | 'goal'>('all');
  const [filterPriority, setFilterPriority] = useState<'all' | Recommendation['priority']>('all');
  const { execute: loadRecommendations, loading } = useApi({ showErrorToast: true });

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadData = async () => {
    try {
      const data = await loadRecommendations(() => aiAPI.getRecommendations());
      if (data) setRecommendations(data);
    } catch (error) {
      console.error('Error loading recommendations:', error);
    }
  };

  const handleMarkRead = async (id: number, applied?: boolean, feedback?: string) => {
    try {
      await aiAPI.markRecommendationRead(id, { applied, feedback });
      setRecommendations((prev) => prev.filter((rec) => rec.id !== id));
    } catch (error) {
      console.error('Error marking recommendation:', error);
    }
  };

  const stats = useMemo(() => {
    const urgent = recommendations.filter((r) => r.priority === 'urgent');
    return {
      total: recommendations.length,
      urgentCount: urgent.length,
      high: recommendations.filter((r) => r.priority === 'high').length,
      byType: {
        budget: recommendations.filter((r) => r.recommendation_type === 'budget').length,
        saving: recommendations.filter((r) => r.recommendation_type === 'saving').length,
        goal: recommendations.filter((r) => r.recommendation_type === 'goal').length,
      },
      urgentPreview: urgent.slice(0, 3),
    };
  }, [recommendations]);

  const filteredRecommendations = useMemo(() => {
    return recommendations
      .filter((rec) => (filterType === 'all' ? true : rec.recommendation_type === filterType))
      .filter((rec) => (filterPriority === 'all' ? true : rec.priority === filterPriority))
      .sort((a, b) => PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority));
  }, [recommendations, filterType, filterPriority]);

  const filterChips = [
    { value: 'all', label: t('ai.recommendations.all_types') },
    { value: 'budget', label: t('ai.recommendations.type_budget') },
    { value: 'saving', label: t('ai.recommendations.type_saving') },
    { value: 'goal', label: t('ai.recommendations.type_goal') },
  ];

  const priorityChips = [
    { value: 'all', label: t('ai.recommendations.all_priorities') },
    { value: 'urgent', label: t('ai.recommendations.priority_urgent') },
    { value: 'high', label: t('ai.recommendations.priority_high') },
    { value: 'medium', label: t('ai.recommendations.priority_medium') },
    { value: 'low', label: t('ai.recommendations.priority_low') },
  ];

  return (
    <div className="min-h-[calc(100vh-6rem)] bg-gradient-to-b from-white via-slate-50 to-slate-100 py-10 dark:from-slate-950 dark:via-slate-900 dark:to-slate-950">
      <div className="mx-auto max-w-6xl space-y-8 px-4 sm:px-6">
        <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-indigo-900 via-slate-900 to-black p-8 text-white shadow-2xl">
          <div className="absolute inset-0 opacity-50" style={{ backgroundImage: 'radial-gradient(circle at 10% 20%, rgba(59,130,246,0.35), transparent 35%), radial-gradient(circle at 80% 0%, rgba(14,165,233,0.3), transparent 40%)' }} />
          <div className="relative z-10 flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
            <div>
              <p className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold tracking-widest text-sky-200">
                AI • {t('ai.recommendations.title')}
              </p>
              <h1 className="mt-4 text-4xl font-black">{t('ai.recommendations.title')}</h1>
              <p className="mt-3 max-w-2xl text-sm text-white/70">{t('ai.recommendations.subtitle')}</p>
            </div>
            <div className="flex flex-wrap gap-3 text-sm">
              <div className="rounded-2xl border border-white/20 bg-white/5 px-4 py-3 text-center">
                <p className="text-xs uppercase tracking-[0.35em] text-white/70">{t('ai.recommendations.total')}</p>
                <p className="text-2xl font-black">{stats.total}</p>
              </div>
              <div className="rounded-2xl border border-white/20 bg-white/5 px-4 py-3 text-center">
                <p className="text-xs uppercase tracking-[0.35em] text-white/70">{t('ai.recommendations.urgent')}</p>
                <p className="text-2xl font-black text-rose-200">{stats.urgentCount}</p>
              </div>
            </div>
          </div>
          <div className="relative z-10 mt-8 grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
              <p className="text-xs uppercase tracking-[0.35em] text-white/70">{t('ai.recommendations.priority_high')}</p>
              <p className="mt-2 text-2xl font-semibold">{stats.high}</p>
            </div>
            <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
              <p className="text-xs uppercase tracking-[0.35em] text-white/70">{t('ai.recommendations.type_budget')}</p>
              <p className="mt-2 text-2xl font-semibold">{stats.byType.budget}</p>
            </div>
            <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
              <p className="text-xs uppercase tracking-[0.35em] text-white/70">{t('ai.recommendations.type_saving')}</p>
              <p className="mt-2 text-2xl font-semibold">{stats.byType.saving}</p>
            </div>
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,0.8fr)]">
          <div className="space-y-5 rounded-3xl border border-slate-200/80 bg-white/80 p-6 shadow-lg shadow-slate-900/5 backdrop-blur dark:border-slate-800 dark:bg-slate-900/80">
            <p className="text-xs font-semibold uppercase tracking-[0.35em] text-slate-400">{t('ai.recommendations.filter_type')}</p>
            <div className="flex flex-wrap gap-2">
              {filterChips.map((chip) => (
                <button
                  key={chip.value}
                  onClick={() => setFilterType(chip.value as typeof filterType)}
                  className={`rounded-full px-4 py-2 text-xs font-semibold transition ${
                    filterType === chip.value
                      ? 'bg-slate-900 text-white shadow-sm'
                      : 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {chip.label}
                </button>
              ))}
            </div>

            <p className="text-xs font-semibold uppercase tracking-[0.35em] text-slate-400">{t('ai.recommendations.filter_priority')}</p>
            <div className="flex flex-wrap gap-2">
              {priorityChips.map((chip) => (
                <button
                  key={chip.value}
                  onClick={() => setFilterPriority(chip.value as typeof filterPriority)}
                  className={`rounded-full px-4 py-2 text-xs font-semibold transition ${
                    filterPriority === chip.value
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {chip.label}
                </button>
              ))}
            </div>

            <div className="mt-6 space-y-4">
              {loading && recommendations.length === 0 && (
                <div className="rounded-2xl border border-dashed border-slate-200/80 bg-white/60 p-8 text-center text-slate-500 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-300">
                  {t('dashboard.loading') || 'Loading...'}
                </div>
              )}

              {!loading && filteredRecommendations.length === 0 && (
                <div className="rounded-2xl border border-dashed border-slate-200/80 bg-white/60 p-10 text-center text-slate-500 shadow-inner dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-300">
                  <p className="text-lg font-semibold">{t('ai.recommendations.no_recommendations')}</p>
                </div>
              )}

              {filteredRecommendations.map((rec) => (
                <div
                  key={rec.id}
                  className="rounded-3xl border border-slate-100/80 bg-white/90 p-6 shadow-lg shadow-slate-900/5 transition hover:-translate-y-1 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900/80"
                >
                  <div className="flex flex-col gap-3 sm:flex-row sm:justify-between">
                    <div className="flex items-start gap-3">
                      <Icon name={rec.recommendation_type === 'budget' ? 'money' : rec.recommendation_type === 'saving' ? 'savings' : rec.recommendation_type === 'goal' ? 'goals' : 'idea'} className="h-6 w-6" />
                      <div>
                        <h3 className="text-xl font-semibold text-slate-900 dark:text-white">{rec.title}</h3>
                        <p className="text-xs uppercase tracking-[0.35em] text-slate-400">{new Date(rec.created_at).toLocaleDateString()}</p>
                      </div>
                    </div>
                    <span
                      className={`w-fit rounded-full px-3 py-1 text-xs font-semibold ${
                        rec.priority === 'urgent'
                          ? 'bg-rose-100 text-rose-700 dark:bg-rose-400/20 dark:text-rose-200'
                          : rec.priority === 'high'
                          ? 'bg-amber-100 text-amber-700 dark:bg-amber-400/20 dark:text-amber-200'
                          : rec.priority === 'medium'
                          ? 'bg-indigo-100 text-indigo-700 dark:bg-indigo-400/20 dark:text-indigo-200'
                          : 'bg-slate-100 text-slate-700 dark:bg-slate-400/20 dark:text-slate-200'
                      }`}
                    >
                      {t(`ai.recommendations.priority_${rec.priority}`)} • {(Number(rec.confidence_score) * 100).toFixed(0)}%
                    </span>
                  </div>

                  <p className="mt-4 text-sm text-slate-600 dark:text-slate-300">{rec.message}</p>

                  {rec.suggested_actions?.length > 0 && (
                    <div className="mt-4 rounded-2xl bg-slate-50/70 p-4 text-sm text-slate-600 dark:bg-slate-800/50 dark:text-slate-300">
                      <p className="text-xs font-semibold uppercase tracking-[0.35em] text-slate-400">
                        {t('ai.recommendations.suggested_actions')}
                      </p>
                      <ul className="mt-2 space-y-1">
                        {rec.suggested_actions.map((action, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <span className="text-xs text-slate-400">•</span>
                            <span>
                              {action.action}{' '}
                              <span className="text-xs text-slate-400">({action.impact})</span>
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="mt-6 flex flex-wrap justify-between gap-3 border-t border-slate-100/70 pt-4 dark:border-slate-800/70">
                    <span className="text-xs text-slate-400 uppercase tracking-[0.4em]">
                      {rec.recommendation_type}
                    </span>
                    <div className="flex flex-wrap gap-2 text-xs font-semibold">
                      <button
                        onClick={() => handleMarkRead(rec.id, true, 'applied')}
                        className="rounded-full bg-emerald-500/90 px-4 py-2 text-white transition hover:bg-emerald-500"
                      >
                        {t('ai.recommendations.applied')}
                      </button>
                      <button
                        onClick={() => handleMarkRead(rec.id, false, 'helpful')}
                        className="rounded-full bg-slate-900 px-4 py-2 text-white transition hover:bg-slate-800 dark:bg-white dark:text-slate-900"
                      >
                        {t('ai.recommendations.helpful')}
                      </button>
                      <button
                        onClick={() => handleMarkRead(rec.id, false, 'not_helpful')}
                        className="rounded-full border border-slate-200 px-4 py-2 text-slate-600 transition hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                      >
                        {t('ai.recommendations.not_helpful')}
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <aside className="space-y-6 rounded-3xl border border-slate-200/80 bg-white/80 p-6 shadow-lg shadow-slate-900/5 dark:border-slate-800 dark:bg-slate-900/80">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.35em] text-slate-400">{t('ai.recommendations.urgent')}</p>
              {stats.urgentPreview.length === 0 ? (
                <div className="mt-3 rounded-2xl border border-dashed border-slate-200/70 p-6 text-center text-sm text-slate-500 dark:border-slate-700 dark:text-slate-300">
                  {t('ai.recommendations.no_recommendations')}
                </div>
              ) : (
                <div className="mt-4 space-y-3">
                  {stats.urgentPreview.map((rec) => (
                    <div key={rec.id} className="rounded-2xl border border-rose-100/80 bg-rose-50/80 p-4 text-sm text-rose-700 dark:border-rose-400/30 dark:bg-rose-400/10 dark:text-rose-100">
                      <p className="font-semibold">{rec.title}</p>
                      <p className="mt-1 text-xs text-rose-500 dark:text-rose-200">{rec.message}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-2xl bg-slate-900/90 p-5 text-white shadow-xl">
              <p className="text-xs uppercase tracking-[0.35em] text-white/60">{t('ai.recommendations.ai_insights')}</p>
              <ul className="mt-4 space-y-2 text-sm text-white/80">
                <li>• {stats.byType.budget} {t('ai.recommendations.type_budget')}</li>
                <li>• {stats.byType.saving} {t('ai.recommendations.type_saving')}</li>
                <li>• {stats.byType.goal} {t('ai.recommendations.type_goal')}</li>
              </ul>
            </div>
          </aside>
        </div>
      </div>
    </div>
  );
}
