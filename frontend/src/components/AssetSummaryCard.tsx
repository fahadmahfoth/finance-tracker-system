'use client';

import { formatAmount } from '@/lib/format';
import AmountDisplay from './AmountDisplay';
import { memo } from 'react';

interface AssetSummaryCardProps {
  summary: {
    total_assets?: number;
    active_assets?: number;
    total_value?: number;
    total_purchase_price?: number;
    total_net_value?: number;
    total_maintenance_cost?: number;
    total_depreciation?: number;
    total_appreciation?: number;
    assets_by_type?: Record<string, { count: number; total_value: number }>;
    base_currency?: string;
  };
}

function AssetSummaryCard({ summary }: AssetSummaryCardProps) {
  const currency = summary.base_currency || 'USD';
  const totalValue = summary.total_value || 0;
  const totalPurchasePrice = summary.total_purchase_price || 0;
  const totalNetValue = summary.total_net_value || 0;
  const totalAppreciation = summary.total_appreciation || 0;

  return (
    <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow">
      <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">ملخص الأصول</h3>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
        <div className="bg-blue-50 dark:bg-blue-900/20 p-4 rounded-lg">
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">إجمالي الأصول</p>
          <p className="text-2xl font-bold text-blue-600 dark:text-blue-400">
            {summary.total_assets || 0}
          </p>
          <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">
            نشط: {summary.active_assets || 0}
          </p>
        </div>

        <div className="bg-green-50 dark:bg-green-900/20 p-4 rounded-lg amount-container">
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">إجمالي القيمة</p>
          <div className="min-w-0">
            <AmountDisplay
              amount={totalValue}
              currency={currency}
              size="xl"
              threshold={currency === 'IQD' ? 1000 : 1000000}
              className="text-green-600 dark:text-green-400"
            />
          </div>
        </div>

        <div className="bg-purple-50 dark:bg-purple-900/20 p-4 rounded-lg amount-container">
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">القيمة الصافية</p>
          <div className="min-w-0">
            <AmountDisplay
              amount={totalNetValue}
              currency={currency}
              size="xl"
              threshold={currency === 'IQD' ? 1000 : 1000000}
              className="text-purple-600 dark:text-purple-400"
            />
          </div>
        </div>

        <div className={`p-4 rounded-lg amount-container ${totalAppreciation >= 0 ? 'bg-green-50 dark:bg-green-900/20' : 'bg-red-50 dark:bg-red-900/20'}`}>
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">إجمالي التقدير</p>
          <div className="min-w-0">
            <AmountDisplay
              amount={totalAppreciation}
              currency={currency}
              size="xl"
              threshold={currency === 'IQD' ? 1000 : 1000000}
              className={totalAppreciation >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}
            />
          </div>
        </div>
      </div>

      {summary.assets_by_type && Object.keys(summary.assets_by_type).length > 0 && (
        <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
          <p className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">الأصول حسب النوع:</p>
          <div className="space-y-2">
            {Object.entries(summary.assets_by_type).map(([type, data]) => (
              <div key={type} className="flex justify-between items-center">
                <span className="text-sm text-gray-600 dark:text-gray-400">{type}</span>
                <div className="text-right">
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    {data.count} أصل
                  </span>
                  <span className="text-xs text-gray-500 dark:text-gray-500 ml-2">
                    (<AmountDisplay
                      amount={data.total_value}
                      currency={currency}
                      size="sm"
                      threshold={currency === 'IQD' ? 1000 : 1000000}
                      showTooltip={false}
                    />)
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default memo(AssetSummaryCard);

