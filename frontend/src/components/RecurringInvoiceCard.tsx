'use client';

import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from './AmountDisplay';
import { memo } from 'react';
import Link from 'next/link';

interface RecurringInvoiceCardProps {
  subscription: {
    id: number;
    name: string;
    description?: string;
    amount: number | string;
    currency: string;
    recurrence_type: string;
    next_due_date: string;
    status: string;
    is_active: boolean;
    is_due_soon?: boolean;
    days_until_due?: number | null;
    provider_name?: string;
  };
  onEdit?: (id: number) => void;
  onDelete?: (id: number) => void;
  onGenerateInvoice?: (id: number) => void;
  onPause?: (id: number) => void;
  onResume?: (id: number) => void;
  onCancel?: (id: number) => void;
}

const RECURRENCE_LABELS: Record<string, string> = {
  weekly: 'أسبوعي',
  biweekly: 'كل أسبوعين',
  monthly: 'شهري',
  quarterly: 'ربع سنوي',
  yearly: 'سنوي',
  custom: 'مخصص',
};

const STATUS_LABELS: Record<string, string> = {
  active: 'نشط',
  paused: 'متوقف',
  cancelled: 'ملغي',
  completed: 'مكتمل',
};

const STATUS_COLORS: Record<string, string> = {
  active: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
  paused: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
  cancelled: 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200',
  completed: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
};

function RecurringInvoiceCard({
  subscription,
  onEdit,
  onDelete,
  onGenerateInvoice,
  onPause,
  onResume,
  onCancel,
}: RecurringInvoiceCardProps) {
  const isDueSoon = subscription.is_due_soon || (subscription.days_until_due !== null && subscription.days_until_due !== undefined && subscription.days_until_due >= 0 && subscription.days_until_due <= 7);

  return (
    <div className={`rounded-lg border p-6 shadow-sm transition-shadow hover:shadow-md ${
      isDueSoon ? 'border-orange-300 bg-orange-50 dark:border-orange-700 dark:bg-orange-900/20' : 'border-gray-200 dark:border-gray-700'
    }`}>
      <div className="flex items-start justify-between mb-4">
        <div className="flex-1">
          <Link href={`/subscriptions/${subscription.id}`}>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white hover:text-blue-600 dark:hover:text-blue-400 cursor-pointer">
              {subscription.name}
            </h3>
          </Link>
          {subscription.provider_name && (
            <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
              {subscription.provider_name}
            </p>
          )}
        </div>
        <span className={`px-2 py-1 text-xs font-medium rounded-full ${STATUS_COLORS[subscription.status] || STATUS_COLORS.active}`}>
          {STATUS_LABELS[subscription.status] || subscription.status}
        </span>
      </div>

      {subscription.description && (
        <p className="text-sm text-gray-600 dark:text-gray-400 mb-4 line-clamp-2">
          {subscription.description}
        </p>
      )}

      <div className="space-y-2 mb-4">
        <div className="flex justify-between items-center amount-container">
          <span className="text-sm text-gray-600 dark:text-gray-400">المبلغ</span>
          <div className="min-w-0 flex-1 text-right">
            <AmountDisplay
              amount={Number(subscription.amount)}
              currency={subscription.currency}
              size="md"
              threshold={subscription.currency === 'IQD' ? 1000 : 1000000}
              className="text-gray-900 dark:text-white"
            />
          </div>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-sm text-gray-600 dark:text-gray-400">نوع التكرار</span>
          <span className="text-sm font-medium text-gray-900 dark:text-white">
            {RECURRENCE_LABELS[subscription.recurrence_type] || subscription.recurrence_type}
          </span>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-sm text-gray-600 dark:text-gray-400">الاستحقاق التالي</span>
          <span className={`text-sm font-medium ${
            isDueSoon ? 'text-orange-600 dark:text-orange-400' : 'text-gray-900 dark:text-white'
          }`}>
            {formatDate(subscription.next_due_date)}
            {subscription.days_until_due !== null && subscription.days_until_due !== undefined && (
              <span className="ml-2 text-xs">
                ({subscription.days_until_due < 0 ? `متأخر ${Math.abs(subscription.days_until_due)} يوم` : subscription.days_until_due === 0 ? 'اليوم' : subscription.days_until_due === 1 ? 'غداً' : `خلال ${subscription.days_until_due} أيام`})
              </span>
            )}
          </span>
        </div>
      </div>

      <div className="flex gap-2 mt-4">
        {onGenerateInvoice && subscription.is_active && subscription.status === 'active' && (
          <button
            onClick={() => onGenerateInvoice(subscription.id)}
            className="flex-1 px-3 py-2 text-sm bg-blue-600 hover:bg-blue-700 text-white rounded-md transition-colors"
          >
            إنشاء فاتورة
          </button>
        )}
        {onPause && subscription.status === 'active' && (
          <button
            onClick={() => onPause(subscription.id)}
            className="px-3 py-2 text-sm bg-yellow-600 hover:bg-yellow-700 text-white rounded-md transition-colors"
          >
            إيقاف
          </button>
        )}
        {onResume && subscription.status === 'paused' && (
          <button
            onClick={() => onResume(subscription.id)}
            className="px-3 py-2 text-sm bg-green-600 hover:bg-green-700 text-white rounded-md transition-colors"
          >
            استئناف
          </button>
        )}
        {onEdit && (
          <button
            onClick={() => onEdit(subscription.id)}
            className="px-3 py-2 text-sm bg-gray-600 hover:bg-gray-700 text-white rounded-md transition-colors"
          >
            تعديل
          </button>
        )}
        {onCancel && subscription.status !== 'cancelled' && subscription.status !== 'completed' && (
          <button
            onClick={() => onCancel(subscription.id)}
            className="px-3 py-2 text-sm bg-red-600 hover:bg-red-700 text-white rounded-md transition-colors"
          >
            إلغاء
          </button>
        )}
        {onDelete && (
          <button
            onClick={() => onDelete(subscription.id)}
            className="px-3 py-2 text-sm bg-red-600 hover:bg-red-700 text-white rounded-md transition-colors"
          >
            حذف
          </button>
        )}
      </div>
    </div>
  );
}

export default memo(RecurringInvoiceCard);

