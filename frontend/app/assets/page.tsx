'use client';

import { useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { assetsAPI, assetTypesAPI } from '@/lib/api';
import AssetCard from '@/components/AssetCard';
import AssetForm from '@/components/AssetForm';
import Loading, { SkeletonHero, SkeletonSummaryCard, SkeletonGrid } from '@/components/Loading';
import Modal from '@/components/Modal';
import { useApi } from '@/hooks/useApi';
import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { usePreferences } from '@/contexts/PreferencesContext';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { Icon } from '@/components/Icon';

export default function AssetsPage() {
  const router = useRouter();
  const { preferences } = usePreferences();
  const { t } = useLanguage();
  const [assets, setAssets] = useState<any[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [assetTypes, setAssetTypes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddAssetModal, setShowAddAssetModal] = useState(false);
  const [selectedAsset, setSelectedAsset] = useState<any>(null);
  const [filters, setFilters] = useState({
    status: '',
    asset_type: '',
    search: '',
  });

  const { execute: loadAssets, loading: loadingAssets } = useApi({ showErrorToast: true });
  const { execute: loadSummary, loading: loadingSummary } = useApi({ showErrorToast: true });
  const { execute: createAsset } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم إنشاء الأصل بنجاح' });
  const { execute: updateAsset } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم تحديث الأصل بنجاح' });
  const { execute: deleteAsset } = useApi({ showErrorToast: true, showSuccessToast: true, successMessage: 'تم حذف الأصل بنجاح' });

  const currency = preferences?.currency || 'USD';

  const summaryStats = useMemo(() => {
    if (!summary) return null;
    
    const activeAssets = assets.filter(a => a.status === 'active');
    const recentAssets = [...assets]
      .sort((a, b) => new Date(b.created_at || b.purchase_date || 0).getTime() - new Date(a.created_at || a.purchase_date || 0).getTime())
      .slice(0, 6);

    return {
      totalValue: summary.total_value || 0,
      totalCount: summary.total_count || assets.length,
      activeCount: summary.active_count || activeAssets.length,
      byType: summary.by_type || {},
      recentAssets,
    };
  }, [summary, assets]);

  useEffect(() => {
    loadData();
    loadAssetTypes();
  }, [filters]);

  const loadData = async () => {
    try {
      const params: any = {};
      if (filters.status) {
        params.status = filters.status;
      }
      if (filters.asset_type) {
        params.asset_type = filters.asset_type;
      }
      if (filters.search) {
        params.search = filters.search;
      }

      const [assetsData, summaryData] = await Promise.all([
        loadAssets(() => assetsAPI.list(params)),
        loadSummary(() => assetsAPI.summary()),
      ]);

      if (assetsData) {
        setAssets(assetsData.results || assetsData || []);
      }
      if (summaryData) {
        setSummary(summaryData);
      }
    } catch (error) {
      console.error('Error loading assets:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadAssetTypes = async () => {
    try {
      const response = await assetTypesAPI.list();
      setAssetTypes(response.data.results || response.data || []);
    } catch (error) {
      console.error('Error loading asset types:', error);
    }
  };

  const handleSave = () => {
    setShowAddAssetModal(false);
    setSelectedAsset(null);
    loadData();
  };

  const handleCancel = () => {
    setShowAddAssetModal(false);
    setSelectedAsset(null);
  };

  const handleEdit = (id: number) => {
    const asset = assets.find(a => a.id === id);
    if (asset) {
      setSelectedAsset(asset);
      setShowAddAssetModal(true);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm(t('assets.delete_confirm'))) return;
    
    try {
      await deleteAsset(() => assetsAPI.delete(id));
      loadData();
    } catch (error) {
      console.error('Error deleting asset:', error);
    }
  };

  const handleView = (id: number) => {
    router.push(`/assets/${id}`);
  };

  if (loading || loadingAssets || loadingSummary) {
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
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-emerald-900 via-teal-900 to-cyan-900 p-8 text-white shadow-2xl">
          <div className="absolute inset-0 opacity-50" style={{ backgroundImage: 'radial-gradient(circle at top left, rgba(16,185,129,0.35), transparent 35%), radial-gradient(circle at bottom right, rgba(6,182,212,0.35), transparent 45%)' }} />
          <div className="relative z-10 grid gap-8 lg:grid-cols-[2fr_1fr]">
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1 text-xs font-semibold uppercase tracking-widest text-emerald-100">
                {t('assets.hero_badge')}
              </div>
              <div className="space-y-3">
                <h1 className="text-4xl font-black leading-tight text-white lg:text-5xl">
                  {t('assets.hero_title', { amount: formatAmount(summaryStats?.totalValue || 0, summary?.base_currency || currency) })}
                </h1>
                <p className="max-w-2xl text-sm text-emerald-100 lg:text-base">
                  {t('assets.hero_subtitle')}
                </p>
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-emerald-200">
                    {t('assets.metric_total')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">
                    {summaryStats?.totalCount || 0}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur">
                  <p className="text-xs font-medium uppercase tracking-wider text-emerald-200">
                    {t('assets.metric_active')}
                  </p>
                  <p className="mt-2 text-3xl font-bold">
                    {summaryStats?.activeCount || 0}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/10 p-4 backdrop-blur amount-container">
                  <p className="text-xs font-medium uppercase tracking-wider text-emerald-200">
                    {t('assets.metric_total_value')}
                  </p>
                  <div className="mt-2 min-w-0">
                    <AmountDisplay
                      amount={summaryStats?.totalValue || 0}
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
                    setSelectedAsset(null);
                    setShowAddAssetModal(true);
                  }}
                  className="inline-flex items-center gap-3 rounded-2xl bg-white px-5 py-3 font-semibold text-slate-900 shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl"
                >
                  <Icon name="add" className="h-5 w-5" />
                  {t('assets.add_asset')}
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
                <p className="text-xs font-semibold uppercase tracking-wider text-emerald-200">
                  {t('assets.metric_net_worth')}
                </p>
                <p className="mt-2 text-2xl font-bold text-white">
                  {summary?.net_worth ? formatAmount(summary.net_worth, summary?.base_currency || currency) : 'N/A'}
                </p>
                <p className="mt-2 text-xs text-emerald-100">
                  {t('assets.metric_net_worth_hint')}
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
                    placeholder={t('assets.search_placeholder')}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {t('assets.filter_status')}
                  </label>
                  <select
                    value={filters.status}
                    onChange={(e) => setFilters({ ...filters, status: e.target.value })}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  >
                    <option value="">{t('assets.filter_status_all')}</option>
                    <option value="active">{t('assets.status_active')}</option>
                    <option value="sold">{t('assets.status_sold')}</option>
                    <option value="disposed">{t('assets.status_disposed')}</option>
                    <option value="lost">{t('assets.status_lost')}</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {t('assets.filter_type')}
                  </label>
                  <select
                    value={filters.asset_type}
                    onChange={(e) => setFilters({ ...filters, asset_type: e.target.value })}
                    className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  >
                    <option value="">{t('assets.filter_type_all')}</option>
                    {assetTypes.map((type) => (
                      <option key={type.id} value={type.id}>
                        {type.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            {/* Assets Grid */}
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between mb-6">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    {t('assets.assets_list')}
                  </h2>
                  <p className="text-sm text-gray-500">
                    {t('assets.assets_list_subtitle')}
                  </p>
                </div>
              </div>
              {assets.length === 0 ? (
                <div className="mt-8 rounded-2xl border border-dashed border-gray-200 bg-gray-50/80 p-8 text-center text-sm text-gray-500">
                  {t('assets.no_assets')}
                </div>
              ) : (
                <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
                  {assets.map((asset) => (
                    <div key={asset.id} className="relative rounded-2xl border border-gray-100 bg-gradient-to-br from-emerald-50 to-teal-50 p-5 shadow-lg">
                      <AssetCard
                        asset={asset}
                        onClick={() => handleView(asset.id)}
                      />
                      <div className="absolute top-2 right-2 flex gap-2">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleEdit(asset.id);
                          }}
                          className="px-3 py-1 bg-blue-500 text-white text-xs rounded-lg hover:bg-blue-600 transition"
                        >
                          تعديل
                        </button>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDelete(asset.id);
                          }}
                          className="px-3 py-1 bg-red-500 text-white text-xs rounded-lg hover:bg-red-600 transition"
                        >
                          حذف
                        </button>
                      </div>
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
                  <p className="text-sm text-gray-500">إدارة سريعة للأصول</p>
                </div>
              </div>
              <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <button
                  onClick={() => {
                    setSelectedAsset(null);
                    setShowAddAssetModal(true);
                  }}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="add" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">إضافة أصل</p>
                    <p className="text-xs text-white/80">إضافة أصل جديد</p>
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
                  onClick={() => router.push('/debts')}
                  className="group relative overflow-hidden rounded-2xl bg-gradient-to-br from-purple-500 to-indigo-500 p-4 text-left text-white shadow-lg transition hover:scale-[1.01]"
                >
                  <div className="relative z-10 space-y-2">
                    <Icon name="debts" className="h-6 w-6" />
                    <p className="text-sm font-semibold leading-tight">الديون</p>
                    <p className="text-xs text-white/80">عرض الديون</p>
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
                  ملخص الأصول
                </h2>
                <div className="space-y-3">
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4 amount-container">
                    <p className="text-xs font-semibold text-gray-500 uppercase">إجمالي القيمة</p>
                    <div className="mt-1 min-w-0">
                      <AmountDisplay
                        amount={summaryStats.totalValue}
                        currency={summary?.base_currency || currency}
                        size="lg"
                        threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                        className="text-gray-900"
                      />
                    </div>
                  </div>
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4">
                    <p className="text-xs font-semibold text-gray-500 uppercase">إجمالي الأصول</p>
                    <p className="mt-1 text-xl font-bold text-emerald-600">
                      {summaryStats.totalCount}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4">
                    <p className="text-xs font-semibold text-gray-500 uppercase">الأصول النشطة</p>
                    <p className="mt-1 text-xl font-bold text-teal-600">
                      {summaryStats.activeCount}
                    </p>
                  </div>
                  {summary?.net_worth && (
                    <div className="rounded-2xl border border-gray-100 bg-gray-50/80 p-4 amount-container">
                      <p className="text-xs font-semibold text-gray-500 uppercase">القيمة الصافية</p>
                      <div className="mt-1 min-w-0">
                        <AmountDisplay
                          amount={summary.net_worth}
                          currency={summary?.base_currency || currency}
                          size="lg"
                          threshold={(summary?.base_currency || currency) === 'IQD' ? 1000 : 1000000}
                          className="text-cyan-600"
                        />
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Recent Assets */}
            <div className="rounded-3xl bg-white p-6 shadow-lg ring-1 ring-gray-100">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                الأصول الأخيرة
              </h2>
              <div className="mt-4 space-y-3">
                {summaryStats?.recentAssets.length === 0 ? (
                  <p className="rounded-2xl border border-dashed border-gray-200 p-4 text-sm text-gray-500">
                    لا توجد أصول حديثة
                  </p>
                ) : (
                  summaryStats?.recentAssets.map((asset: any) => (
                    <div key={asset.id} className="rounded-2xl border border-gray-100 bg-emerald-50/80 p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="text-sm font-semibold text-gray-800">
                            {asset.name}
                          </p>
                          <p className="text-xs text-gray-500">
                            {asset.purchase_date ? formatDate(asset.purchase_date) : 'غير متوفر'}
                          </p>
                        </div>
                        <span className="text-sm font-semibold text-emerald-600">
                          {formatAmount(asset.current_value || asset.purchase_price || 0, asset.currency || currency)}
                        </span>
                      </div>
                      {asset.description && (
                        <p className="mt-2 text-xs text-gray-500 line-clamp-2">{asset.description}</p>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          </aside>
        </section>

        {/* Add/Edit Asset Modal */}
        <Modal
          isOpen={showAddAssetModal}
          onClose={handleCancel}
          title={selectedAsset ? 'تعديل أصل' : 'إضافة أصل جديد'}
          size="md"
        >
          <AssetForm
            asset={selectedAsset}
            onSave={handleSave}
            onCancel={handleCancel}
          />
        </Modal>
      </div>
    </ErrorBoundary>
  );
}
