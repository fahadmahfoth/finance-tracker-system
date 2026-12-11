'use client';

import { useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { recurringInvoicesAPI, expensesAPI } from '@/lib/api';
import RecurringInvoiceCard from '@/components/RecurringInvoiceCard';
import Loading, { SkeletonGrid, SkeletonHero, SkeletonSummaryCard } from '@/components/Loading';
import Modal from '@/components/Modal';
import RecurringInvoiceForm from '@/components/RecurringInvoiceForm';
import { useApi } from '@/hooks/useApi';
import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { usePreferences } from '@/contexts/PreferencesContext';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { Icon } from '@/components/Icon';

export default function SubscriptionsPage() {
  const router = useRouter();
  const { preferences } = usePreferences();
  const { t } = useLanguage();
  const [subscriptions, setSubscriptions] = useState<any[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [categories, setCategories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingSubscription, setEditingSubscription] = useState<any>(null);
  const [filters, setFilters] = useState({
    is_active: '',
    status: '',
    recurrence_type: '',
    search: '',
  });

  const { execute: loadSubscriptions, loading: loadingSubscriptions } = useApi({ showErrorToast: true });
  const { execute: loadSummary, loading: loadingSummary } = useApi({ showErrorToast: true });
  const { execute: createSubscription } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم إضافة الاشتراك بنجاح' });
  const { execute: updateSubscription } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم تحديث الاشتراك بنجاح' });
  const { execute: deleteSubscription } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم حذف الاشتراك بنجاح' });
  const { execute: generateInvoice } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم إنشاء الفاتورة بنجاح' });
  const { execute: pauseSubscription } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم إيقاف الاشتراك بنجاح' });
  const { execute: resumeSubscription } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم استئناف الاشتراك بنجاح' });
  const { execute: cancelSubscription } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم إلغاء الاشتراك بنجاح' });

  const currency = preferences?.currency || 'USD';

  const summaryStats = useMemo(() => {
    if (!summary) return null;
    
    const activeSubscriptions = subscriptions.filter(s => s.is_active && s.status === 'active');
    const recentSubscriptions = [...subscriptions]
      .sort((a, b) => new Date(b.created_at || b.start_date || 0).getTime() - new Date(a.created_at || a.start_date || 0).getTime())
      .slice(0, 6);

    return {
      totalMonthly: summary.total_monthly || 0,
      totalYearly: summary.total_yearly || 0,
      activeCount: summary.active_count || activeSubscriptions.length,
      totalCount: summary.total_count || subscriptions.length,
      upcomingPayments: summary.upcoming_payments || [],
      recentSubscriptions,
    };
  }, [summary, subscriptions]);

  useEffect(() => {
    loadData();
    loadCategories();
  }, [filters]);

  const loadData = async () => {
    try {
      const params: any = {};
      if (filters.is_active !== '') {
        params.is_active = filters.is_active === 'true';
      }
      if (filters.status) {
        params.status = filters.status;
      }
      if (filters.recurrence_type) {
        params.recurrence_type = filters.recurrence_type;
      }
      if (filters.search) {
        params.search = filters.search;
      }

      const [subscriptionsData, summaryData] = await Promise.all([
        loadSubscriptions(() => recurringInvoicesAPI.list(params)),
        loadSummary(() => recurringInvoicesAPI.summary()).catch((err) => {
          console.warn('Failed to load subscription summary:', err);
          return null;
        }),
      ]);

      if (subscriptionsData) setSubscriptions(subscriptionsData.results || subscriptionsData);
      if (summaryData) setSummary(summaryData);
    } catch (error) {
      console.error('Error loading subscriptions:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadCategories = async () => {
    try {
      const response = await expensesAPI.categories.list();
      setCategories(response.data.results || response.data || []);
    } catch (error) {
      console.error('Error loading categories:', error);
    }
  };

  const handleCreateSubscription = async (data: any) => {
    try {
      await createSubscription(() => recurringInvoicesAPI.create(data));
      setShowAddModal(false);
      setEditingSubscription(null);
      loadData();
    } catch (error) {
      console.error('Error creating subscription:', error);
      throw error;
    }
  };

  const handleUpdateSubscription = async (id: number, data: any) => {
    try {
      await updateSubscription(() => recurringInvoicesAPI.update(id, data));
      setShowAddModal(false);
      setEditingSubscription(null);
      loadData();
    } catch (error) {
      console.error('Error updating subscription:', error);
      throw error;
    }
  };

  const handleDeleteSubscription = async (id: number) => {
    if (!confirm(t('subscriptions.delete_confirm'))) return;
    
    try {
      await deleteSubscription(() => recurringInvoicesAPI.delete(id));
      loadData();
    } catch (error) {
      console.error('Error deleting subscription:', error);
    }
  };

  const handleGenerateInvoice = async (id: number) => {
    try {
      await generateInvoice(() => recurringInvoicesAPI.generateInvoice(id));
      loadData();
    } catch (error) {
      console.error('Error generating invoice:', error);
    }
  };

  const handlePause = async (id: number) => {
    try {
      await pauseSubscription(() => recurringInvoicesAPI.pause(id));
      loadData();
    } catch (error) {
      console.error('Error pausing subscription:', error);
    }
  };

  const handleResume = async (id: number) => {
    try {
      await resumeSubscription(() => recurringInvoicesAPI.resume(id));
      loadData();
    } catch (error) {
      console.error('Error resuming subscription:', error);
    }
  };

  const handleCancel = async (id: number) => {
    if (!confirm(t('subscriptions.cancel_confirm'))) return;
    
    try {
      await cancelSubscription(() => recurringInvoicesAPI.cancel(id));
      loadData();
    } catch (error) {
      console.error('Error cancelling subscription:', error);
    }
  };

  const handleEditSubscription = (id: number) => {
    const subscription = subscriptions.find(s => s.id === id);
    setEditingSubscription(subscription);
    setShowAddModal(true);
  };

  const handleSubmit = async (data: any) => {
    if (editingSubscription) {
      await handleUpdateSubscription(editingSubscription.id, data);
    } else {
      await handleCreateSubscription(data);
    }
  };

  if (loading || loadingSubscriptions || loadingSummary) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-10 space-y-10">
        <SkeletonHero />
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
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-cyan-900 via-blue-900 to-indigo-900 p-8 text-white shadow-2xl">
          <div className="absolute inset-0 opacity-50" style={{ backgroundImage: 'radial-gradient(circle at top left, rgba(6,182,212,0.35), transparent 35%), radial-gradient(circle at bottom right, rgba(99,102,241,0.35), transparent 45%)' }} />
          <div className="relative z-10 grid gap-8 lg:grid-cols-[2fr_1fr]">
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-cyan-100">
                {t('subscriptions.hero_badge')}
              </div>
              <div className="space-y-3">
                <h1 className="text-4xl font-black leading-tight text-white lg:text-5xl">
                  {t('subscriptions.hero_title', { amount: formatAmount(summaryStats?.totalMonthly || 0, summary?.base_currency || currency) })}
                </h1>
                <p className="max-w-2xl text-sm text-cyan-100 lg:text-base">
                  {t('subscriptions.hero_subtitle')}
                </p>
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-cyan-200">
                    {t('subscriptions.metric_active')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">
                    {summaryStats?.activeCount || 0}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur amount-container">
                  <p className="text-xs font-medium uppercase tracking-wider text-cyan-200">
                    {t('subscriptions.metric_monthly')}
                  </p>
                  <div className="mt-2 min-w-0">
                    <AmountDisplay
                      amount={summaryStats?.totalMonthly || 0}
                      currency={summary?.base_currency || currency}
                      size="xl"
                      threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                      className="text-white"
                    />
                  </div>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur amount-container">
                  <p className="text-xs font-medium uppercase tracking-wider text-cyan-200">
                    {t('subscriptions.metric_yearly')}
                  </p>
                  <div className="mt-2 min-w-0">
                    <AmountDisplay
                      amount={summaryStats?.totalYearly || 0}
                      currency={summary?.base_currency || currency}
                      size="xl"
                      threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                      className="text-white"
                    />
                  </div>
                </div>
              </div>
              <div className="flex flex-wrap gap-3">
                <button
                  onClick={() => {
                    setEditingSubscription(null);
                    setShowAddModal(true);
                  }}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white px-5 py-3 font-semibold text-slate-900 shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
                >
                  <Icon name="add" className="h-5 w-5" />
                  {t('subscriptions.add_subscription')}
                </button>
                <button
                  onClick={() => router.push('/dashboard')}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white/10 px-5 py-3 font-semibold text-white shadow-lg backdrop-blur transition hover:-translate-y-0.5 hover:bg-white/20"
                >
                  <Icon name="chart" className="h-5 w-5" />
                  {t('nav.dashboard')}
                </button>
              </div>
            </div>
            <div className="grid gap-4">
              <div className="rounded-2xl bg-white/10 p-5 backdrop-blur">
                <p className="text-xs font-semibold uppercase tracking-wider text-cyan-200">
                  {t('subscriptions.metric_total')}
                </p>
                <p className="mt-2 text-2xl font-bold text-white">
                  {summaryStats?.totalCount || 0}
                </p>
                <p className="mt-2 text-xs text-cyan-100">
                  {t('subscriptions.metric_active_count', { count: summaryStats?.activeCount || 0 })}
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="grid gap-6 xl:grid-cols-[minmax(0,2.1fr)_minmax(0,1fr)]">
          <div className="space-y-6">
            {/* Filters */}
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="grid gap-4 sm:grid-cols-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {t('common.search')}
                  </label>
                  <input
                    type="text"
                    value={filters.search}
                    onChange={(e) => setFilters({ ...filters, search: e.target.value })}
                    placeholder={t('subscriptions.search_placeholder')}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {t('subscriptions.filter_status')}
                  </label>
                  <select
                    value={filters.status}
                    onChange={(e) => setFilters({ ...filters, status: e.target.value })}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500"
                  >
                    <option value="">{t('subscriptions.filter_status_all')}</option>
                    <option value="active">{t('subscriptions.status_active')}</option>
                    <option value="paused">{t('subscriptions.status_paused')}</option>
                    <option value="cancelled">{t('subscriptions.status_cancelled')}</option>
                    <option value="completed">{t('subscriptions.status_completed')}</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {t('subscriptions.filter_frequency')}
                  </label>
                  <select
                    value={filters.recurrence_type}
                    onChange={(e) => setFilters({ ...filters, recurrence_type: e.target.value })}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500"
                  >
                    <option value="">{t('subscriptions.filter_frequency_all')}</option>
                    <option value="weekly">{t('subscriptions.filter_frequency_weekly')}</option>
                    <option value="biweekly">{t('subscriptions.filter_frequency_weekly')}</option>
                    <option value="monthly">{t('subscriptions.filter_frequency_monthly')}</option>
                    <option value="quarterly">{t('subscriptions.filter_frequency_quarterly')}</option>
                    <option value="yearly">{t('subscriptions.filter_frequency_yearly')}</option>
                    <option value="custom">{t('subscriptions.filter_frequency_custom')}</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    النشاط
                  </label>
                  <select
                    value={filters.is_active}
                    onChange={(e) => setFilters({ ...filters, is_active: e.target.value })}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500"
                  >
                    <option value="">الكل</option>
                    <option value="true">نشط</option>
                    <option value="false">غير نشط</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Subscriptions Grid */}
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between mb-6">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    {t('subscriptions.title')}
                  </h2>
                  <p className="text-sm text-gray-500">
                    {t('subscriptions.subtitle')}
                  </p>
                </div>
              </div>
              {subscriptions.length === 0 ? (
                <div className="mt-8 rounded-2xl border border-dashed border-gray-200 bg-gray-50/80 p-8 text-center text-sm text-gray-500">
                  {t('subscriptions.no_subscriptions')}
                </div>
              ) : (
                <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
                  {subscriptions.map((subscription) => (
                    <div key={subscription.id} className="rounded-2xl border border-gray-100 bg-gradient-to-br from-cyan-50 to-blue-50 p-5 shadow-lg">
                      <RecurringInvoiceCard
                        subscription={subscription}
                        onEdit={handleEditSubscription}
                        onDelete={handleDeleteSubscription}
                        onGenerateInvoice={handleGenerateInvoice}
                        onPause={handlePause}
                        onResume={handleResume}
                        onCancel={handleCancel}
                      />
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Quick Actions */}
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between mb-6">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    إجراءات سريعة
                  </h2>
                  <p className="text-sm text-gray-500">إدارة سريعة للاشتراكات</p>
                </div>
              </div>
              <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <button
                  onClick={() => {
                    setEditingSubscription(null);
                    setShowAddModal(true);
                  }}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-cyan-500 to-blue-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="add" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">إضافة اشتراك</p>
                    <p className="text-xs text-white/80">إضافة اشتراك جديد</p>
                  </div>
                </button>
                <button
                  onClick={() => router.push('/dashboard')}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="chart" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">لوحة التحكم</p>
                    <p className="text-xs text-white/80">عرض الإحصائيات</p>
                  </div>
                </button>
                <button
                  onClick={() => router.push('/expenses')}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="invoices" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">المصاريف</p>
                    <p className="text-xs text-white/80">عرض المصاريف</p>
                  </div>
                </button>
                <button
                  onClick={() => router.push('/reports')}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-amber-500 to-orange-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="document" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">التقارير</p>
                    <p className="text-xs text-white/80">عرض التقارير</p>
                  </div>
                </button>
              </div>
            </div>
          </div>

          <aside className="space-y-6">
            {/* Summary Cards */}
            {summaryStats && (
              <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">
                  ملخص الاشتراكات
                </h2>
                <div className="space-y-3">
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4 amount-container">
                    <p className="text-xs font-semibold text-gray-500 uppercase">إجمالي الشهري</p>
                    <div className="mt-1 min-w-0">
                      <AmountDisplay
                        amount={summaryStats.totalMonthly}
                        currency={summary?.base_currency || currency}
                        size="lg"
                        threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                        className="text-gray-900"
                      />
                    </div>
                  </div>
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4 amount-container">
                    <p className="text-xs font-semibold text-gray-500 uppercase">إجمالي السنوي</p>
                    <div className="mt-1 min-w-0">
                      <AmountDisplay
                        amount={summaryStats.totalYearly}
                        currency={summary?.base_currency || currency}
                        size="lg"
                        threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                        className="text-cyan-600"
                      />
                    </div>
                  </div>
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4">
                    <p className="text-xs font-semibold text-gray-500 uppercase">الاشتراكات النشطة</p>
                    <p className="mt-1 text-xl font-bold text-blue-600">
                      {summaryStats.activeCount}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4">
                    <p className="text-xs font-semibold text-gray-500 uppercase">إجمالي الاشتراكات</p>
                    <p className="mt-1 text-xl font-bold text-indigo-600">
                      {summaryStats.totalCount}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Recent Subscriptions */}
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                الاشتراكات الأخيرة
              </h2>
              <div className="mt-4 space-y-3">
                {summaryStats?.recentSubscriptions.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-4 text-sm text-gray-500">
                    لا توجد اشتراكات حديثة
                  </p>
                ) : (
                  summaryStats?.recentSubscriptions.map((subscription: any) => (
                    <div key={subscription.id} className="rounded-2xl border border-gray-100 bg-cyan-50/80 p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="text-sm font-semibold text-gray-800">
                            {subscription.name}
                          </p>
                          <p className="text-xs text-gray-500">
                            {subscription.next_due_date ? formatDate(subscription.next_due_date) : 'غير متوفر'}
                          </p>
                        </div>
                        <span className="text-sm font-semibold text-cyan-600">
                          {formatAmount(subscription.amount || 0, subscription.currency || currency)}
                        </span>
                      </div>
                      {subscription.description && (
                        <p className="mt-2 text-xs text-gray-500 line-clamp-2">{subscription.description}</p>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          </aside>
        </section>

        {/* Add/Edit Modal */}
        {showAddModal && (
          <Modal
            isOpen={showAddModal}
            onClose={() => {
              setShowAddModal(false);
              setEditingSubscription(null);
            }}
            title={editingSubscription ? 'تعديل اشتراك' : 'إضافة اشتراك جديد'}
            size="md"
          >
            <RecurringInvoiceForm
              subscription={editingSubscription}
              categories={categories}
              onSubmit={handleSubmit}
              onCancel={() => {
                setShowAddModal(false);
                setEditingSubscription(null);
              }}
            />
          </Modal>
        )}
      </div>
    </ErrorBoundary>
  );
}
