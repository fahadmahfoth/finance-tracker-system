'use client';

import { formatAmount } from '@/lib/format';
import AmountDisplay from './AmountDisplay';

interface SubscriptionSummaryCardProps {
  summary: {
    total_subscriptions?: number;
    active_subscriptions?: number;
    paused_subscriptions?: number;
    cancelled_subscriptions?: number;
    total_monthly_amount?: number;
    total_upcoming_amount?: number;
    due_count?: number;
    base_currency?: string;
  };
}

export default function SubscriptionSummaryCard({ summary }: SubscriptionSummaryCardProps) {
  return (
    <div className="rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
        ملخص الاشتراكات
      </h2>
      <div className="grid grid-cols-2 gap-4">
        <div>
          <p className="text-sm text-gray-600 dark:text-gray-400">إجمالي الاشتراكات</p>
          <p className="text-2xl font-bold text-gray-900 dark:text-white">
            {summary.total_subscriptions || 0}
          </p>
        </div>
        <div>
          <p className="text-sm text-gray-600 dark:text-gray-400">الاشتراكات النشطة</p>
          <p className="text-2xl font-bold text-green-600 dark:text-green-400">
            {summary.active_subscriptions || 0}
          </p>
        </div>
        <div className="amount-container">
          <p className="text-sm text-gray-600 dark:text-gray-400">إجمالي الشهري</p>
          <div className="min-w-0">
            <AmountDisplay
              amount={summary.total_monthly_amount || 0}
              currency={summary.base_currency || 'USD'}
              size="lg"
              threshold={(summary.base_currency || 'USD') === 'IQD' ? 1000 : 1000000}
              className="text-gray-900 dark:text-white"
            />
          </div>
        </div>
        <div className="amount-container">
          <p className="text-sm text-gray-600 dark:text-gray-400">المستحقة قريباً</p>
          <div className="min-w-0">
            <AmountDisplay
              amount={summary.total_upcoming_amount || 0}
              currency={summary.base_currency || 'USD'}
              size="lg"
              threshold={(summary.base_currency || 'USD') === 'IQD' ? 1000 : 1000000}
              className="text-orange-600 dark:text-orange-400"
            />
            {summary.due_count !== undefined && summary.due_count > 0 && (
              <span className="ml-2 text-sm">({summary.due_count} مستحقة)</span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

