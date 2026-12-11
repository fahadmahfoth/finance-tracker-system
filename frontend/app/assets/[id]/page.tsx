'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { assetsAPI, assetValueHistoryAPI, assetMaintenanceAPI, assetInsuranceAPI } from '@/lib/api';
import Loading from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { Icon } from '@/components/Icon';

export default function AssetDetailPage() {
  const router = useRouter();
  const params = useParams();
  const assetId = parseInt(params.id as string);
  
  const [asset, setAsset] = useState<any>(null);
  const [valueHistory, setValueHistory] = useState<any[]>([]);
  const [maintenances, setMaintenances] = useState<any[]>([]);
  const [insurances, setInsurances] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'overview' | 'history' | 'maintenance' | 'insurance'>('overview');

  const { execute: loadAsset } = useApi({ showErrorToast: true });
  const { execute: loadValueHistory } = useApi({ showErrorToast: true });
  const { execute: loadMaintenances } = useApi({ showErrorToast: true });
  const { execute: loadInsurances } = useApi({ showErrorToast: true });

  useEffect(() => {
    if (assetId) {
      loadData();
    }
  }, [assetId]);

  const loadData = async () => {
    try {
      const [assetData, historyData, maintenanceData, insuranceData] = await Promise.all([
        loadAsset(() => assetsAPI.get(assetId)),
        loadValueHistory(() => assetValueHistoryAPI.list({ asset: assetId })),
        loadMaintenances(() => assetMaintenanceAPI.list({ asset: assetId })),
        loadInsurances(() => assetInsuranceAPI.list({ asset: assetId })),
      ]);

      if (assetData) setAsset(assetData);
      if (historyData) setValueHistory(historyData.results || historyData || []);
      if (maintenanceData) setMaintenances(maintenanceData.results || maintenanceData || []);
      if (insuranceData) setInsurances(insuranceData.results || insuranceData || []);
    } catch (error) {
      console.error('Error loading asset details:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <Loading />;
  }

  if (!asset) {
    return (
      <div className="container mx-auto px-4 py-8">
        <p className="text-gray-500">الأصل غير موجود</p>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <button
        onClick={() => router.back()}
        className="mb-4 text-blue-600 hover:text-blue-700"
      >
        ← العودة
      </button>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-4">{asset.name}</h1>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
          <div className="amount-container">
            <p className="text-sm text-gray-600 dark:text-gray-400">القيمة الحالية</p>
            <div className="min-w-0">
              <AmountDisplay
                amount={asset.current_value}
                currency={asset.currency}
                size="lg"
                threshold={asset.currency === 'IQD' ? 1000 : 1000000}
                className="text-blue-600 dark:text-blue-400"
              />
            </div>
          </div>
          <div className="amount-container">
            <p className="text-sm text-gray-600 dark:text-gray-400">سعر الشراء</p>
            <div className="min-w-0">
              <AmountDisplay
                amount={asset.purchase_price}
                currency={asset.currency}
                size="lg"
                threshold={asset.currency === 'IQD' ? 1000 : 1000000}
                className="text-gray-700 dark:text-gray-300"
              />
            </div>
          </div>
          {asset.net_value !== asset.current_value && (
            <div className="amount-container">
              <p className="text-sm text-gray-600 dark:text-gray-400">القيمة الصافية</p>
              <div className="min-w-0">
                <AmountDisplay
                  amount={asset.net_value}
                  currency={asset.currency}
                  size="lg"
                  threshold={asset.currency === 'IQD' ? 1000 : 1000000}
                  className="text-green-600 dark:text-green-400"
                />
              </div>
            </div>
          )}
          {asset.appreciation_rate !== 0 && (
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">معدل التقدير</p>
              <p className={`text-2xl font-bold ${asset.appreciation_rate >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {asset.appreciation_rate >= 0 ? '+' : ''}{asset.appreciation_rate.toFixed(2)}%
              </p>
            </div>
          )}
        </div>
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow">
        <div className="border-b border-gray-200 dark:border-gray-700">
          <nav className="flex -mb-px">
            {[
              { id: 'overview', label: 'نظرة عامة' },
              { id: 'history', label: 'سجل القيم' },
              { id: 'maintenance', label: 'الصيانة' },
              { id: 'insurance', label: 'التأمين' },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`px-4 py-3 text-sm font-medium border-b-2 ${
                  activeTab === tab.id
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="p-6">
          {activeTab === 'overview' && (
            <div className="space-y-4">
              {asset.description && (
                <div>
                  <h3 className="font-semibold mb-2">الوصف</h3>
                  <p className="text-gray-600 dark:text-gray-400">{asset.description}</p>
                </div>
              )}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">النوع</p>
                  <p className="font-medium">{asset.asset_type_name || 'غير محدد'}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">الحالة</p>
                  <p className="font-medium">{asset.status}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">تاريخ الشراء</p>
                  <p className="font-medium">{formatDate(asset.purchase_date)}</p>
                </div>
                {asset.location && (
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">الموقع</p>
                    <p className="font-medium">{asset.location}</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {activeTab === 'history' && (
            <div>
              {valueHistory.length === 0 ? (
                <p className="text-gray-500">لا يوجد سجل قيم</p>
              ) : (
                <div className="space-y-4">
                  {valueHistory.map((history) => (
                    <div key={history.id} className="border-b border-gray-200 dark:border-gray-700 pb-4">
                      <div className="flex justify-between items-center amount-container">
                        <div>
                          <div className="min-w-0">
                            <AmountDisplay
                              amount={history.value}
                              currency={history.currency}
                              size="sm"
                              threshold={history.currency === 'IQD' ? 1000 : 1000000}
                              className="font-medium"
                            />
                          </div>
                          <p className="text-sm text-gray-500">{formatDate(history.value_date)}</p>
                        </div>
                        <p className="text-sm text-gray-600">{history.change_reason}</p>
                      </div>
                      {history.notes && (
                        <p className="text-sm text-gray-500 mt-2">{history.notes}</p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {activeTab === 'maintenance' && (
            <div>
              {maintenances.length === 0 ? (
                <p className="text-gray-500">لا توجد سجلات صيانة</p>
              ) : (
                <div className="space-y-4">
                  {maintenances.map((maintenance) => (
                    <div key={maintenance.id} className="border-b border-gray-200 dark:border-gray-700 pb-4">
                      <div className="flex justify-between items-center amount-container">
                        <div>
                          <p className="font-medium">{maintenance.maintenance_type}</p>
                          <p className="text-sm text-gray-500">{formatDate(maintenance.maintenance_date)}</p>
                        </div>
                        <div className="min-w-0 flex-1 text-right">
                          <AmountDisplay
                            amount={maintenance.cost}
                            currency={maintenance.currency}
                            size="sm"
                            threshold={maintenance.currency === 'IQD' ? 1000 : 1000000}
                            className="font-medium"
                          />
                        </div>
                      </div>
                      {maintenance.description && (
                        <p className="text-sm text-gray-500 mt-2">{maintenance.description}</p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {activeTab === 'insurance' && (
            <div>
              {insurances.length === 0 ? (
                <p className="text-gray-500">لا توجد بوليصة تأمين</p>
              ) : (
                <div className="space-y-4">
                  {insurances.map((insurance) => (
                    <div key={insurance.id} className="border-b border-gray-200 dark:border-gray-700 pb-4">
                      <div className="flex justify-between items-center amount-container">
                        <div>
                          <p className="font-medium">{insurance.insurance_provider}</p>
                          <p className="text-sm text-gray-500">ينتهي: {formatDate(insurance.expiry_date)}</p>
                        </div>
                        <div className="min-w-0 flex-1 text-right">
                          <AmountDisplay
                            amount={insurance.coverage_amount}
                            currency={insurance.currency || 'USD'}
                            size="sm"
                            threshold={(insurance.currency || 'USD') === 'IQD' ? 1000 : 1000000}
                            className="font-medium"
                          />
                        </div>
                      </div>
                      {insurance.is_expiring_soon && (
                        <p className="text-sm text-orange-600 mt-2 inline-flex items-center gap-1"><Icon name="warning" className="h-4 w-4" /> ينتهي قريباً</p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

