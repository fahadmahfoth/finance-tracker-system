import { formatCurrency } from '@/lib/currencies';
import AmountDisplay from './AmountDisplay';
import { memo } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';

interface GoalCardProps {
  goal: {
    id: number;
    title: string;
    description?: string;
    progress_percentage?: number;
    current_amount: number | string;
    target_amount: number | string;
    status: string;
    category: string;
    currency?: string;
  };
}

function GoalCard({ goal }: GoalCardProps) {
  const { t } = useLanguage();
  const progress = goal.progress_percentage || 0;
  const current = typeof goal.current_amount === 'string' ? parseFloat(goal.current_amount) : goal.current_amount;
  const target = typeof goal.target_amount === 'string' ? parseFloat(goal.target_amount) : goal.target_amount;
  const currency = goal.currency || 'USD';
  const statusKey = `goals.status.${(goal.status || '').toLowerCase()}`;
  const statusLabel = (() => {
    const translated = t(statusKey);
    return translated === statusKey ? goal.status : translated;
  })();
  const categoryKey = `goals.category.${(goal.category || '').toLowerCase()}`;
  const categoryLabel = (() => {
    const translated = t(categoryKey);
    return translated === categoryKey ? goal.category?.replace('_', ' ') : translated;
  })();
  
  return (
    <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow hover:shadow-lg transition-all cursor-pointer transform hover:scale-[1.02]">
      <div className="flex justify-between items-start mb-2">
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white">{goal.title}</h3>
        <span className={`px-2 py-1 text-xs rounded ${
          goal.status === 'achieved' ? 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-200' :
          goal.status === 'failed' ? 'bg-red-100 dark:bg-red-900 text-red-800 dark:text-red-200' :
          'bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200'
        }`}>
          {statusLabel}
        </span>
      </div>
      {goal.description && (
        <p className="text-gray-600 dark:text-gray-400 mb-4 text-sm">{goal.description}</p>
      )}
      <div className="mb-4">
        <div className="flex justify-between mb-2 text-sm">
          <span className="text-gray-600 dark:text-gray-400">{t('goals.progress')}</span>
          <span className="font-semibold text-gray-900 dark:text-white">{progress.toFixed(1)}%</span>
        </div>
        <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
          <div
            className={`h-2 rounded-full transition-all ${
              progress >= 100 ? 'bg-green-600 dark:bg-green-500' :
              progress >= 75 ? 'bg-blue-600 dark:bg-blue-500' :
              progress >= 50 ? 'bg-yellow-500 dark:bg-yellow-400' :
              'bg-red-500 dark:bg-red-400'
            }`}
            style={{ width: `${Math.min(progress, 100)}%` }}
          />
        </div>
      </div>
      <div className="flex justify-between text-sm amount-container">
        <div className="min-w-0 flex-1">
          <span className="text-gray-600 dark:text-gray-400">{t('goals.current_label')}: </span>
          <AmountDisplay
            amount={current}
            currency={currency}
            size="sm"
            threshold={currency === 'IQD' ? 1000 : 1000000}
            className="font-semibold text-gray-900 dark:text-white"
          />
        </div>
        <div className="min-w-0 flex-1 text-right">
          <span className="text-gray-600 dark:text-gray-400">{t('goals.target_label')}: </span>
          <AmountDisplay
            amount={target}
            currency={currency}
            size="sm"
            threshold={currency === 'IQD' ? 1000 : 1000000}
            className="font-semibold text-gray-900 dark:text-white"
          />
        </div>
      </div>
      <div className="mt-2 text-xs text-gray-500 dark:text-gray-400">
        {t('goals.category_label')}: {categoryLabel}
      </div>
    </div>
  );
}

export default memo(GoalCard);

