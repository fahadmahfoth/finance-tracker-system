'use client';

import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from './AmountDisplay';
import { memo } from 'react';
import Link from 'next/link';
import ProgressBar from './ProgressBar';
import { Icon } from './Icon';

interface DebtCardProps {
  debt: {
    id: number;
    name: string;
    debt_type: string;
    total_amount: number | string;
    remaining_amount: number | string;
    monthly_payment?: number | string | null;
    due_date?: string | null;
    start_date: string;
    end_date?: string | null;
    currency: string;
    payment_schedule: string;
    is_active: boolean;
    completion_percentage?: number;
    months_remaining?: number | null;
    is_overdue?: boolean;
    next_payment_date?: string | null;
  };
  onEdit?: (id: number) => void;
  onDelete?: (id: number) => void;
  onAddPayment?: (debt: any) => void;
}

function DebtCard({ debt, onEdit, onDelete, onAddPayment }: DebtCardProps) {
  const total = typeof debt.total_amount === 'string' ? parseFloat(debt.total_amount) : debt.total_amount;
  const remaining = typeof debt.remaining_amount === 'string' ? parseFloat(debt.remaining_amount) : debt.remaining_amount;
  const monthly = debt.monthly_payment ? (typeof debt.monthly_payment === 'string' ? parseFloat(debt.monthly_payment) : debt.monthly_payment) : null;
  const completion = debt.completion_percentage || 0;
  const currency = debt.currency || 'USD';
  
  const debtTypeLabels: Record<string, string> = {
    personal_loan: 'قرض شخصي',
    mortgage: 'رهن عقاري',
    car_loan: 'قرض سيارة',
    business_loan: 'قرض تجاري',
    other: 'أخرى',
  };

  return (
    <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow hover:shadow-lg transition-all">
      <div className="flex justify-between items-start mb-4">
        <div className="flex-1">
          <Link href={`/debts/${debt.id}`}>
            <h3 className="text-xl font-semibold text-gray-900 dark:text-white hover:text-blue-600 dark:hover:text-blue-400 cursor-pointer">
              {debt.name}
            </h3>
          </Link>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            {debtTypeLabels[debt.debt_type] || debt.debt_type}
          </p>
        </div>
        <div className="flex gap-2">
          {debt.is_overdue && (
            <span className="px-2 py-1 text-xs rounded bg-red-100 dark:bg-red-900 text-red-800 dark:text-red-200">
              متأخر
            </span>
          )}
          <span className={`px-2 py-1 text-xs rounded ${
            debt.is_active 
              ? 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-200' 
              : 'bg-gray-100 dark:bg-gray-700 text-gray-800 dark:text-gray-200'
          }`}>
            {debt.is_active ? 'نشط' : 'مكتمل'}
          </span>
        </div>
      </div>

      <div className="space-y-3 mb-4">
        <div className="flex justify-between items-center amount-container">
          <span className="text-gray-600 dark:text-gray-400">إجمالي الدين:</span>
          <div className="min-w-0 flex-1 text-right">
            <AmountDisplay
              amount={total}
              currency={currency}
              size="md"
              threshold={currency === 'IQD' ? 1000 : 1000000}
              className="text-gray-900 dark:text-white"
            />
          </div>
        </div>
        <div className="flex justify-between items-center amount-container">
          <span className="text-gray-600 dark:text-gray-400">المتبقي:</span>
          <div className="min-w-0 flex-1 text-right">
            <AmountDisplay
              amount={remaining}
              currency={currency}
              size="md"
              threshold={currency === 'IQD' ? 1000 : 1000000}
              className="text-gray-900 dark:text-white"
            />
          </div>
        </div>
        {monthly && (
          <div className="flex justify-between items-center amount-container">
            <span className="text-gray-600 dark:text-gray-400">الدفعة الشهرية:</span>
            <div className="min-w-0 flex-1 text-right">
              <AmountDisplay
                amount={monthly}
                currency={currency}
                size="md"
                threshold={currency === 'IQD' ? 1000 : 1000000}
                className="text-gray-900 dark:text-white"
              />
            </div>
          </div>
        )}
        {debt.months_remaining !== null && debt.months_remaining !== undefined && (
          <div className="flex justify-between items-center">
            <span className="text-gray-600 dark:text-gray-400">الأشهر المتبقية:</span>
            <span className="font-semibold text-gray-900 dark:text-white">
              {debt.months_remaining} شهر
            </span>
          </div>
        )}
        {debt.due_date && (
          <div className="flex justify-between items-center">
            <span className="text-gray-600 dark:text-gray-400">تاريخ الاستحقاق:</span>
            <span className="font-semibold text-gray-900 dark:text-white">
              {formatDate(debt.due_date)}
            </span>
          </div>
        )}
      </div>

      <div className="mb-4">
        <div className="flex justify-between items-center mb-2">
          <span className="text-sm text-gray-600 dark:text-gray-400">نسبة الإتمام</span>
          <span className="text-sm font-semibold text-gray-900 dark:text-white">
            {completion.toFixed(1)}%
          </span>
        </div>
        <ProgressBar 
          progress={completion}
        />
      </div>

      <div className="flex gap-2 mt-4">
        <Link
          href={`/debts/${debt.id}`}
          className="flex-1 text-center px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded transition-colors"
        >
          عرض التفاصيل
        </Link>
        {onAddPayment && debt.is_active && (typeof debt.remaining_amount === 'number' ? debt.remaining_amount > 0 : parseFloat(debt.remaining_amount) > 0) && (
          <button
            onClick={() => onAddPayment(debt)}
            className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded transition-colors"
            title="إضافة دفعة"
            aria-label="إضافة دفعة"
          >
            <Icon name="coins" className="h-4 w-4" />
          </button>
        )}
        {onEdit && (
          <button
            onClick={() => onEdit(debt.id)}
            className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded transition-colors"
          >
            تعديل
          </button>
        )}
        {onDelete && (
          <button
            onClick={() => onDelete(debt.id)}
            className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded transition-colors"
          >
            حذف
          </button>
        )}
      </div>
    </div>
  );
}

export default memo(DebtCard);

