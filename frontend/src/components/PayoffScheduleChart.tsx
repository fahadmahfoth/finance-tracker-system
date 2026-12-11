'use client';

import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import { memo } from 'react';

interface PayoffScheduleChartProps {
  schedule: {
    month: number;
    payment_date: string;
    payment_amount: number;
    remaining_after: number;
  }[];
  currency?: string;
  totalMonths?: number;
}

function PayoffScheduleChart({ schedule, currency = 'USD', totalMonths }: PayoffScheduleChartProps) {
  if (!schedule || schedule.length === 0) {
    return (
      <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow">
        <p className="text-gray-500 dark:text-gray-400 text-center">لا توجد بيانات للعرض</p>
      </div>
    );
  }

  return (
    <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow">
      <div className="mb-4">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
          جدول السداد
        </h3>
        {totalMonths && (
          <p className="text-sm text-gray-600 dark:text-gray-400">
            إجمالي الأشهر: {totalMonths} شهر
          </p>
        )}
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
          <thead className="bg-gray-50 dark:bg-gray-700">
            <tr>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                الشهر
              </th>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                تاريخ الدفعة
              </th>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                مبلغ الدفعة
              </th>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                المتبقي بعد الدفعة
              </th>
            </tr>
          </thead>
          <tbody className="bg-white dark:bg-gray-800 divide-y divide-gray-200 dark:divide-gray-700">
            {schedule.slice(0, 12).map((item, index) => (
              <tr key={index} className="hover:bg-gray-50 dark:hover:bg-gray-700">
                <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900 dark:text-white">
                  {item.month}
                </td>
                <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900 dark:text-white">
                  {formatDate(item.payment_date)}
                </td>
                <td className="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900 dark:text-white amount-container">
                  <div className="min-w-0">
                    <AmountDisplay
                      amount={item.payment_amount}
                      currency={currency}
                      size="sm"
                      threshold={currency === 'IQD' ? 1000 : 1000000}
                      className="text-gray-900 dark:text-white"
                    />
                  </div>
                </td>
                <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900 dark:text-white amount-container">
                  <div className="min-w-0">
                    <AmountDisplay
                      amount={item.remaining_after}
                      currency={currency}
                      size="sm"
                      threshold={currency === 'IQD' ? 1000 : 1000000}
                      className="text-gray-900 dark:text-white"
                    />
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {schedule.length > 12 && (
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-4 text-center">
            عرض أول 12 شهراً من أصل {schedule.length} شهر
          </p>
        )}
      </div>
    </div>
  );
}

export default memo(PayoffScheduleChart);

