'use client';

import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import Link from 'next/link';

interface UpcomingSubscriptionsListProps {
  subscriptions: any[];
  currency?: string;
}

export default function UpcomingSubscriptionsList({
  subscriptions,
  currency = 'USD',
}: UpcomingSubscriptionsListProps) {
  if (subscriptions.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500 dark:text-gray-400">
        لا توجد اشتراكات قادمة
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {subscriptions.map((sub) => (
        <Link
          key={sub.id}
          href={`/subscriptions/${sub.id}`}
          className="block p-4 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 hover:shadow-md transition-shadow"
        >
          <div className="flex items-center justify-between">
            <div className="flex-1">
              <h3 className="font-semibold text-gray-900 dark:text-white">
                {sub.name}
              </h3>
              <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                {formatDate(sub.next_due_date)}
                {sub.days_until_due !== null && sub.days_until_due !== undefined && (
                  <span className="ml-2">
                    {sub.days_until_due === 0
                      ? '(اليوم)'
                      : sub.days_until_due === 1
                      ? '(غداً)'
                      : `(خلال ${sub.days_until_due} أيام)`}
                  </span>
                )}
              </p>
            </div>
            <div className="text-right amount-container">
              <div className="min-w-0">
                <AmountDisplay
                  amount={Number(sub.amount)}
                  currency={sub.currency || currency}
                  size="sm"
                  threshold={(sub.currency || currency) === 'IQD' ? 1000 : 1000000}
                  className="font-semibold text-gray-900 dark:text-white"
                />
              </div>
            </div>
          </div>
        </Link>
      ))}
    </div>
  );
}

