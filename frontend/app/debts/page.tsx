'use client';

import { useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { debtsAPI, debtAnalysisAPI, debtPaymentsAPI } from '@/lib/api';
import DebtCard from '@/components/DebtCard';
import Loading, { SkeletonHero, SkeletonSummaryCard, SkeletonGrid } from '@/components/Loading';
import Modal from '@/components/Modal';
import DebtPaymentForm from '@/components/DebtPaymentForm';
import { useApi } from '@/hooks/useApi';
import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { usePreferences } from '@/contexts/PreferencesContext';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { CURRENCIES } from '@/lib/currencies';
import { useLanguage } from '@/contexts/LanguageContext';
import { Icon } from '@/components/Icon';

export default function DebtsPage() {
  const router = useRouter();
  const { preferences } = usePreferences();
  const { t } = useLanguage();
  const [debts, setDebts] = useState<any[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showAddDebtModal, setShowAddDebtModal] = useState(false);
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [selectedDebt, setSelectedDebt] = useState<any>(null);
  const [filters, setFilters] = useState({
    is_active: '',
    debt_type: '',
    search: '',
  });

  const { execute: loadDebts, loading: loadingDebts } = useApi({ showErrorToast: true });
  const { execute: loadSummary, loading: loadingSummary } = useApi({ showErrorToast: true });
  const { execute: createDebt } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم إضافة الدين بنجاح' });
  const { execute: updateDebt } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم تحديث الدين بنجاح' });
  const { execute: deleteDebt } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم حذف الدين بنجاح' });
  const { execute: createPayment } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم إضافة الدفعة بنجاح' });

  const currency = preferences?.currency || 'USD';

  const summaryStats = useMemo(() => {
    if (!summary) return null;
    
    const activeDebts = debts.filter(d => d.is_active);
    const completedDebts = debts.filter(d => !d.is_active);
    const recentDebts = [...debts]
      .sort((a, b) => new Date(b.created_at || b.start_date || 0).getTime() - new Date(a.created_at || a.start_date || 0).getTime())
      .slice(0, 6);

    return {
      totalDebt: summary.total_debt || 0,
      totalRemaining: summary.total_remaining || 0,
      totalPaid: summary.total_paid || 0,
      monthlyPayments: summary.total_monthly_payments || 0,
      activeCount: summary.active_debts_count || activeDebts.length,
      completedCount: summary.completed_debts_count || completedDebts.length,
      recentDebts,
      debtToIncomeRatio: summary.debt_to_income_ratio?.ratio || 0,
    };
  }, [summary, debts]);

  useEffect(() => {
    loadData();
  }, [filters]);

  const loadData = async () => {
    try {
      const params: any = {};
      if (filters.is_active !== '') {
        params.is_active = filters.is_active === 'true';
      }
      if (filters.debt_type) {
        params.debt_type = filters.debt_type;
      }
      if (filters.search) {
        params.search = filters.search;
      }

      const [debtsData, summaryData] = await Promise.all([
        loadDebts(() => debtsAPI.list(params)),
        loadSummary(() => debtAnalysisAPI.summary()).catch((err) => {
          console.warn('Failed to load debt summary:', err);
          return null;
        }),
      ]);

      if (debtsData) setDebts(debtsData.results || debtsData);
      if (summaryData) setSummary(summaryData);
    } catch (error) {
      console.error('Error loading debts:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAddDebt = async (data: any): Promise<void> => {
    try {
      await createDebt(() => debtsAPI.create(data));
      setShowAddDebtModal(false);
      setSelectedDebt(null);
      loadData();
    } catch (error) {
      console.error('Error creating debt:', error);
    }
  };

  const handleEditDebt = (id: number) => {
    const debt = debts.find(d => d.id === id);
    if (debt) {
      setSelectedDebt(debt);
      setShowAddDebtModal(true);
    }
  };

  const handleUpdateDebt = async (id: number, data: any) => {
    try {
      await updateDebt(() => debtsAPI.update(id, data));
      setShowAddDebtModal(false);
      setSelectedDebt(null);
      loadData();
    } catch (error) {
      console.error('Error updating debt:', error);
    }
  };

  const handleDeleteDebt = async (id: number) => {
    if (!confirm(t('debts.delete_confirm'))) return;
    
    try {
      await deleteDebt(() => debtsAPI.delete(id));
      loadData();
    } catch (error) {
      console.error('Error deleting debt:', error);
    }
  };

  const handleAddPayment = (debt: any) => {
    setSelectedDebt(debt);
    setShowPaymentModal(true);
  };

  const handleSubmitPayment = async (data: { amount: number; payment_date: string; notes?: string }) => {
    try {
      await createPayment(() => debtPaymentsAPI.create({
        debt: selectedDebt.id,
        ...data,
      }));
      setShowPaymentModal(false);
      setSelectedDebt(null);
      loadData();
    } catch (error) {
      console.error('Error creating payment:', error);
      throw error;
    }
  };

  if (loading || loadingDebts || loadingSummary) {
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
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-purple-900 via-indigo-900 to-blue-900 p-8 text-white shadow-2xl">
          <div className="absolute inset-0 opacity-50" style={{ backgroundImage: 'radial-gradient(circle at top left, rgba(168,85,247,0.35), transparent 35%), radial-gradient(circle at bottom right, rgba(99,102,241,0.35), transparent 45%)' }} />
          <div className="relative z-10 grid gap-8 lg:grid-cols-[2fr_1fr]">
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-purple-100">
                {t('debts.hero_badge')}
              </div>
              <div className="space-y-3">
                <h1 className="text-4xl font-black leading-tight text-white lg:text-5xl">
                  {t('debts.hero_title', { 
                    amount: formatAmount(summaryStats?.totalDebt || 0, summary?.base_currency || currency)
                  })}
                </h1>
                <p className="max-w-2xl text-sm text-purple-100 lg:text-base">
                  {t('debts.hero_subtitle')}
                </p>
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-purple-200">
                    {t('debts.metric_active_debts')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">
                    {summaryStats?.activeCount || 0}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur amount-container">
                  <p className="text-xs font-medium uppercase tracking-wider text-purple-200">
                    {t('debts.metric_remaining')}
                  </p>
                  <div className="mt-2 min-w-0">
                    <AmountDisplay
                      amount={summaryStats?.totalRemaining || 0}
                      currency={summary?.base_currency || currency}
                      size="xl"
                      threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                      className="text-white"
                    />
                  </div>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur amount-container">
                  <p className="text-xs font-medium uppercase tracking-wider text-purple-200">
                    {t('debts.metric_monthly_payments')}
                  </p>
                  <div className="mt-2 min-w-0">
                    <AmountDisplay
                      amount={summaryStats?.monthlyPayments || 0}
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
                    setSelectedDebt(null);
                    setShowAddDebtModal(true);
                  }}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white px-5 py-3 font-semibold text-slate-900 shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
                >
                  <Icon name="add" className="h-5 w-5" />
                  {t('debts.add_debt')}
                </button>
                <button
                  onClick={() => router.push('/debts/analysis')}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white/10 px-5 py-3 font-semibold text-white shadow-lg backdrop-blur transition hover:-translate-y-0.5 hover:bg-white/20"
                >
                  <Icon name="chart" className="h-5 w-5" />
                  {t('debts.analyze')}
                </button>
              </div>
            </div>
            <div className="grid gap-4">
              <div className="rounded-2xl bg-white/10 p-5 backdrop-blur">
                <p className="text-xs font-semibold uppercase tracking-wider text-purple-200">
                  {t('debts.metric_debt_to_income')}
                </p>
                <p className="mt-2 text-2xl font-bold text-white">
                  {summaryStats?.debtToIncomeRatio ? `${summaryStats.debtToIncomeRatio.toFixed(1)}%` : 'N/A'}
                </p>
                <p className="mt-2 text-xs text-purple-100">
                  {summaryStats?.debtToIncomeRatio && summaryStats.debtToIncomeRatio > 36 ? t('debts.debt_to_income_high') : t('debts.debt_to_income_healthy')}
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="grid gap-6 xl:grid-cols-[minmax(0,2.1fr)_minmax(0,1fr)]">
          <div className="space-y-6">
            {/* Filters */}
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {t('common.search')}
                  </label>
                  <input
                    type="text"
                    value={filters.search}
                    onChange={(e) => setFilters({ ...filters, search: e.target.value })}
                    placeholder={t('debts.search_placeholder')}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {t('debts.filter_status')}
                  </label>
                  <select
                    value={filters.is_active}
                    onChange={(e) => setFilters({ ...filters, is_active: e.target.value })}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  >
                    <option value="">{t('debts.filter_status_all')}</option>
                    <option value="true">{t('debts.filter_status_active')}</option>
                    <option value="false">{t('debts.filter_status_completed')}</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {t('debts.filter_type')}
                  </label>
                  <select
                    value={filters.debt_type}
                    onChange={(e) => setFilters({ ...filters, debt_type: e.target.value })}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  >
                    <option value="">{t('debts.filter_type_all')}</option>
                    <option value="personal_loan">{t('debts.filter_type_personal_loan')}</option>
                    <option value="mortgage">{t('debts.filter_type_mortgage')}</option>
                    <option value="car_loan">{t('debts.filter_type_car_loan')}</option>
                    <option value="business_loan">{t('debts.filter_type_business_loan')}</option>
                    <option value="other">{t('debts.filter_type_other')}</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Debts Grid */}
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between mb-6">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    قائمة الديون
                  </h2>
                  <p className="text-sm text-gray-500">
                    {t('debts.subtitle')}
                  </p>
                </div>
              </div>
              {debts.length === 0 ? (
                <div className="mt-8 rounded-2xl border border-dashed border-gray-200 bg-gray-50/80 p-8 text-center text-sm text-gray-500">
                  {t('debts.no_debts')}
                </div>
              ) : (
                <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
                  {debts.map((debt) => (
                    <div key={debt.id} className="rounded-2xl border border-gray-100 bg-gradient-to-br from-purple-50 to-indigo-50 p-5 shadow-lg">
                      <DebtCard
                        debt={debt}
                        onEdit={handleEditDebt}
                        onDelete={handleDeleteDebt}
                        onAddPayment={handleAddPayment}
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
                  <p className="text-sm text-gray-500">إدارة سريعة للديون</p>
                </div>
              </div>
              <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <button
                  onClick={() => {
                    setSelectedDebt(null);
                    setShowAddDebtModal(true);
                  }}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-purple-500 to-indigo-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="add" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">إضافة دين</p>
                    <p className="text-xs text-white/80">إضافة دين أو قرض جديد</p>
                  </div>
                </button>
                <button
                  onClick={() => router.push('/debts/analysis')}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="chart" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">تحليل الديون</p>
                    <p className="text-xs text-white/80">عرض تحليل شامل</p>
                  </div>
                </button>
                <button
                  onClick={() => router.push('/dashboard')}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="trend-up" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">لوحة التحكم</p>
                    <p className="text-xs text-white/80">عرض الإحصائيات</p>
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
                  ملخص الديون
                </h2>
                <div className="space-y-3">
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4 amount-container">
                    <p className="text-xs font-semibold text-gray-500 uppercase">إجمالي الديون</p>
                    <div className="mt-1 min-w-0">
                      <AmountDisplay
                        amount={summaryStats.totalDebt}
                        currency={summary?.base_currency || currency}
                        size="lg"
                        threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                        className="text-gray-900"
                      />
                    </div>
                  </div>
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4 amount-container">
                    <p className="text-xs font-semibold text-gray-500 uppercase">المبلغ المتبقي</p>
                    <div className="mt-1 min-w-0">
                      <AmountDisplay
                        amount={summaryStats.totalRemaining}
                        currency={summary?.base_currency || currency}
                        size="lg"
                        threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                        className="text-purple-600"
                      />
                    </div>
                  </div>
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4 amount-container">
                    <p className="text-xs font-semibold text-gray-500 uppercase">إجمالي المدفوع</p>
                    <div className="mt-1 min-w-0">
                      <AmountDisplay
                        amount={summaryStats.totalPaid}
                        currency={summary?.base_currency || currency}
                        size="lg"
                        threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                        className="text-emerald-600"
                      />
                    </div>
                  </div>
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4 amount-container">
                    <p className="text-xs font-semibold text-gray-500 uppercase">الدفعات الشهرية</p>
                    <div className="mt-1 min-w-0">
                      <AmountDisplay
                        amount={summaryStats.monthlyPayments}
                        currency={summary?.base_currency || currency}
                        size="lg"
                        threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                        className="text-blue-600"
                      />
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Recent Debts */}
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                {t('debts.recent_debts')}
              </h2>
              <div className="mt-4 space-y-3">
                {summaryStats?.recentDebts.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-4 text-sm text-gray-500">
                    {t('debts.no_debts')}
                  </p>
                ) : (
                  summaryStats?.recentDebts.map((debt: any) => (
                    <div key={debt.id} className="rounded-2xl border border-gray-100 bg-purple-50/80 p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="text-sm font-semibold text-gray-800">
                            {debt.name}
                          </p>
                          <p className="text-xs text-gray-500">
                            {debt.start_date ? formatDate(debt.start_date) : 'غير متوفر'}
                          </p>
                        </div>
                        <span className="text-sm font-semibold text-purple-600">
                          {formatAmount(debt.remaining_amount || debt.total_amount || 0, debt.currency || currency)}
                        </span>
                      </div>
                      {debt.notes && (
                        <p className="mt-2 text-xs text-gray-500 line-clamp-2">{debt.notes}</p>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          </aside>
        </section>

        {/* Add/Edit Debt Modal */}
        <Modal
          isOpen={showAddDebtModal}
          onClose={() => {
            setShowAddDebtModal(false);
            setSelectedDebt(null);
          }}
          title={selectedDebt ? 'تعديل الدين' : 'إضافة دين جديد'}
          size="md"
        >
          <DebtForm
            debt={selectedDebt}
            onSubmit={selectedDebt 
              ? (data: any) => handleUpdateDebt(selectedDebt.id, data)
              : handleAddDebt
            }
            onCancel={() => {
              setShowAddDebtModal(false);
              setSelectedDebt(null);
            }}
          />
        </Modal>

        {/* Add Payment Modal */}
        {showPaymentModal && selectedDebt && (
          <Modal
            isOpen={showPaymentModal}
            onClose={() => {
              setShowPaymentModal(false);
              setSelectedDebt(null);
            }}
            title="إضافة دفعة"
            size="md"
          >
            <DebtPaymentForm
              debt={selectedDebt}
              onSubmit={handleSubmitPayment}
              onCancel={() => {
                setShowPaymentModal(false);
                setSelectedDebt(null);
              }}
            />
          </Modal>
        )}
      </div>
    </ErrorBoundary>
  );
}

// Debt Form Component
function DebtForm({ debt, onSubmit, onCancel }: any) {
  const { preferences } = usePreferences();
  const [formData, setFormData] = useState({
    name: debt?.name || '',
    debt_type: debt?.debt_type || 'personal_loan',
    total_amount: debt?.total_amount || '',
    remaining_amount: debt?.remaining_amount || debt?.total_amount || '',
    monthly_payment: debt?.monthly_payment || '',
    due_date: debt?.due_date || '',
    start_date: debt?.start_date || new Date().toISOString().split('T')[0],
    end_date: debt?.end_date || '',
    currency: debt?.currency || preferences?.currency || 'USD',
    payment_schedule: debt?.payment_schedule || 'monthly',
    notes: debt?.notes || '',
    is_active: debt?.is_active !== undefined ? debt.is_active : true,
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsSubmitting(true);

    try {
      const data = {
        ...formData,
        total_amount: parseFloat(formData.total_amount),
        remaining_amount: parseFloat(formData.remaining_amount) || parseFloat(formData.total_amount),
        monthly_payment: formData.monthly_payment ? parseFloat(formData.monthly_payment) : null,
        due_date: formData.due_date || null,
        end_date: formData.end_date || null,
      };
      await onSubmit(data);
    } catch (err: any) {
      setError(err.response?.data?.error || err.message || 'حدث خطأ');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div>
        <label className="mb-2 block text-sm font-semibold text-gray-700">
          اسم الدين <span className="text-red-500">*</span>
        </label>
        <input
          type="text"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          required
          className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="mb-2 block text-sm font-semibold text-gray-700">
            نوع الدين <span className="text-red-500">*</span>
          </label>
          <select
            value={formData.debt_type}
            onChange={(e) => setFormData({ ...formData, debt_type: e.target.value })}
            required
            className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          >
            <option value="personal_loan">قرض شخصي</option>
            <option value="mortgage">رهن عقاري</option>
            <option value="car_loan">قرض سيارة</option>
            <option value="business_loan">قرض تجاري</option>
            <option value="other">أخرى</option>
          </select>
        </div>

        <div>
          <label className="mb-2 block text-sm font-semibold text-gray-700">
            العملة <span className="text-red-500">*</span>
          </label>
          <select
            value={formData.currency}
            onChange={(e) => setFormData({ ...formData, currency: e.target.value })}
            required
            className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          >
            {CURRENCIES.map((currency) => (
              <option key={currency.code} value={currency.code}>
                {currency.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="mb-2 block text-sm font-semibold text-gray-700">
            إجمالي الدين <span className="text-red-500">*</span>
          </label>
          <input
            type="number"
            step="0.01"
            min="0"
            value={formData.total_amount}
            onChange={(e) => {
              const val = e.target.value;
              setFormData({ 
                ...formData, 
                total_amount: val,
                remaining_amount: formData.remaining_amount || val
              });
            }}
            required
            className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          />
        </div>

        <div>
          <label className="mb-2 block text-sm font-semibold text-gray-700">
            المبلغ المتبقي
          </label>
          <input
            type="number"
            step="0.01"
            min="0"
            value={formData.remaining_amount}
            onChange={(e) => setFormData({ ...formData, remaining_amount: e.target.value })}
            className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="mb-2 block text-sm font-semibold text-gray-700">
            الدفعة الشهرية
          </label>
          <input
            type="number"
            step="0.01"
            min="0"
            value={formData.monthly_payment}
            onChange={(e) => setFormData({ ...formData, monthly_payment: e.target.value })}
            className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          />
        </div>

        <div>
          <label className="mb-2 block text-sm font-semibold text-gray-700">
            جدول السداد
          </label>
          <select
            value={formData.payment_schedule}
            onChange={(e) => setFormData({ ...formData, payment_schedule: e.target.value })}
            className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          >
            <option value="monthly">شهري</option>
            <option value="weekly">أسبوعي</option>
            <option value="biweekly">كل أسبوعين</option>
            <option value="quarterly">ربع سنوي</option>
            <option value="yearly">سنوي</option>
            <option value="custom">مخصص</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="mb-2 block text-sm font-semibold text-gray-700">
            تاريخ البداية <span className="text-red-500">*</span>
          </label>
          <input
            type="date"
            value={formData.start_date}
            onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
            required
            className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          />
        </div>

        <div>
          <label className="mb-2 block text-sm font-semibold text-gray-700">
            تاريخ الاستحقاق
          </label>
          <input
            type="date"
            value={formData.due_date}
            onChange={(e) => setFormData({ ...formData, due_date: e.target.value })}
            className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          />
        </div>
      </div>

      <div>
        <label className="mb-2 block text-sm font-semibold text-gray-700">ملاحظات</label>
        <textarea
          value={formData.notes}
          onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
          rows={3}
          className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
        />
      </div>

      <div className="flex items-center">
        <input
          type="checkbox"
          id="is_active"
          checked={formData.is_active}
          onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
          className="mr-2"
        />
        <label htmlFor="is_active" className="text-sm font-medium text-gray-700">
          نشط
        </label>
      </div>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-xl">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      <div className="flex gap-4 border-t border-gray-200 pt-4">
        <button
          type="submit"
          disabled={isSubmitting}
          className="flex-1 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl disabled:opacity-50"
        >
          {isSubmitting ? 'جاري الحفظ...' : 'حفظ'}
        </button>
        <button
          type="button"
          onClick={onCancel}
          disabled={isSubmitting}
          className="flex-1 rounded-xl bg-gray-200 px-6 py-3 font-semibold text-gray-700 transition hover:bg-gray-300"
        >
          إلغاء
        </button>
      </div>
    </form>
  );
}
