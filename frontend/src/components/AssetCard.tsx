'use client';

import { formatAmount } from '@/lib/format';
import AmountDisplay from './AmountDisplay';
import { memo } from 'react';

interface AssetCardProps {
  asset: {
    id: number;
    name: string;
    description?: string;
    asset_type_name?: string;
    purchase_price: number | string;
    current_value: number | string;
    currency: string;
    status: string;
    purchase_date: string;
    net_value?: number;
    appreciation_rate?: number;
    total_return?: number;
  };
  onClick?: () => void;
}

function AssetCard({ asset, onClick }: AssetCardProps) {
  const purchasePrice = typeof asset.purchase_price === 'string' ? parseFloat(asset.purchase_price) : asset.purchase_price;
  const currentValue = typeof asset.current_value === 'string' ? parseFloat(asset.current_value) : asset.current_value;
  const netValue = asset.net_value || currentValue;
  const appreciationRate = asset.appreciation_rate || 0;
  const totalReturn = asset.total_return || 0;
  const currency = asset.currency || 'USD';

  const statusColors = {
    active: 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-200',
    sold: 'bg-gray-100 dark:bg-gray-900 text-gray-800 dark:text-gray-200',
    disposed: 'bg-red-100 dark:bg-red-900 text-red-800 dark:text-red-200',
    lost: 'bg-orange-100 dark:bg-orange-900 text-orange-800 dark:text-orange-200',
  };

  return (
    <div
      className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow hover:shadow-lg transition-all cursor-pointer transform hover:scale-[1.02]"
      onClick={onClick}
    >
      <div className="flex justify-between items-start mb-2">
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white">{asset.name}</h3>
        <span className={`px-2 py-1 text-xs rounded ${statusColors[asset.status as keyof typeof statusColors] || statusColors.active}`}>
          {asset.status === 'active' ? 'نشط' : asset.status === 'sold' ? 'مباع' : asset.status === 'disposed' ? 'مستبعد' : 'مفقود'}
        </span>
      </div>
      
      {asset.description && (
        <p className="text-gray-600 dark:text-gray-400 mb-4 text-sm">{asset.description}</p>
      )}
      
      {asset.asset_type_name && (
        <p className="text-gray-500 dark:text-gray-500 mb-2 text-xs">
          النوع: {asset.asset_type_name}
        </p>
      )}

      <div className="space-y-2 mb-4">
        <div className="flex justify-between items-center amount-container">
          <span className="text-sm text-gray-600 dark:text-gray-400">القيمة الحالية:</span>
          <div className="min-w-0 flex-1 text-right">
            <AmountDisplay
              amount={currentValue}
              currency={currency}
              size="md"
              threshold={currency === 'IQD' ? 1000 : 1000000}
              className="text-blue-600 dark:text-blue-400"
            />
          </div>
        </div>
        
        <div className="flex justify-between items-center amount-container">
          <span className="text-sm text-gray-600 dark:text-gray-400">سعر الشراء:</span>
          <div className="min-w-0 flex-1 text-right">
            <AmountDisplay
              amount={purchasePrice}
              currency={currency}
              size="sm"
              threshold={currency === 'IQD' ? 1000 : 1000000}
              className="text-gray-700 dark:text-gray-300"
            />
          </div>
        </div>

        {netValue !== currentValue && (
          <div className="flex justify-between items-center amount-container">
            <span className="text-sm text-gray-600 dark:text-gray-400">القيمة الصافية:</span>
            <div className="min-w-0 flex-1 text-right">
              <AmountDisplay
                amount={netValue}
                currency={currency}
                size="sm"
                threshold={currency === 'IQD' ? 1000 : 1000000}
                className="text-green-600 dark:text-green-400"
              />
            </div>
          </div>
        )}

        {appreciationRate !== 0 && (
          <div className="flex justify-between items-center">
            <span className="text-sm text-gray-600 dark:text-gray-400">معدل التقدير:</span>
            <span className={`text-sm font-medium ${appreciationRate >= 0 ? 'text-green-600' : 'text-red-600'}`}>
              {appreciationRate >= 0 ? '+' : ''}{appreciationRate.toFixed(2)}%
            </span>
          </div>
        )}

        {totalReturn !== 0 && (
          <div className="flex justify-between items-center amount-container">
            <span className="text-sm text-gray-600 dark:text-gray-400">إجمالي العائد:</span>
            <div className="min-w-0 flex-1 text-right">
              <AmountDisplay
                amount={totalReturn}
                currency={currency}
                size="sm"
                threshold={currency === 'IQD' ? 1000 : 1000000}
                className={totalReturn >= 0 ? 'text-green-600' : 'text-red-600'}
              />
            </div>
          </div>
        )}
      </div>

      <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
        <p className="text-xs text-gray-500 dark:text-gray-500">
          تاريخ الشراء: {new Date(asset.purchase_date).toLocaleDateString('ar-SA')}
        </p>
      </div>
    </div>
  );
}

export default memo(AssetCard);

