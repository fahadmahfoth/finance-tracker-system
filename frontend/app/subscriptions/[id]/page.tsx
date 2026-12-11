'use client';

import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { recurringInvoicesAPI, invoicesAPI, loadAllPages } from '@/lib/api';
import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import Loading from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { usePreferences } from '@/contexts/PreferencesContext';

export default function SubscriptionDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { preferences } = usePreferences();
  const subscriptionId = parseInt(params.id as string);
  
  const [subscription, setSubscription] = useState<any>(null);
  const [generatedInvoices, setGeneratedInvoices] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const { execute: loadSubscription } = useApi({ showErrorToast: true });
  const { execute: loadInvoices } = useApi({ showErrorToast: true });
  const { execute: generateInvoice } = useApi({ showErrorToast: true });

  useEffect(() => {
    loadData();
  }, [subscriptionId]);

  const loadData = async () => {
    try {
      const [subscriptionData, invoicesData] = await Promise.all([
        loadSubscription(() => recurringInvoicesAPI.get(subscriptionId)),
        loadAllPages<any>((page) => invoicesAPI.forSubscription(subscriptionId, page)),
      ]);

      if (subscriptionData) setSubscription(subscriptionData);
      setGeneratedInvoices(invoicesData);
    } catch (error) {
      console.error('Error loading subscription:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateInvoice = async () => {
    try {
      await generateInvoice(() => recurringInvoicesAPI.generateInvoice(subscriptionId));
      alert('تم إنشاء الفاتورة بنجاح');
      loadData();
    } catch (error) {
      console.error('Error generating invoice:', error);
    }
  };

  if (loading) {
    return <Loading />;
  }

  if (!subscription) {
    return (
      <div className="container mx-auto px-4 py-8">
        <p className="text-gray-500 dark:text-gray-400">الاشتراك غير موجود</p>
      </div>
    );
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

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-6">
        <button
          onClick={() => router.back()}
          className="text-blue-600 hover:text-blue-700 dark:text-blue-400 mb-4"
        >
          ← العودة
        </button>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">{subscription.name}</h1>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">معلومات أساسية</h2>
          <div className="space-y-3">
            <div className="flex justify-between amount-container">
              <span className="text-gray-600 dark:text-gray-400">المبلغ</span>
              <div className="min-w-0 flex-1 text-right">
                <AmountDisplay
                  amount={Number(subscription.amount)}
                  currency={subscription.currency}
                  size="sm"
                  threshold={subscription.currency === 'IQD' ? 1000 : 1000000}
                  className="font-semibold text-gray-900 dark:text-white"
                />
              </div>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600 dark:text-gray-400">نوع التكرار</span>
              <span className="font-semibold text-gray-900 dark:text-white">
                {RECURRENCE_LABELS[subscription.recurrence_type] || subscription.recurrence_type}
              </span>
            </div>
            {subscription.custom_days && (
              <div className="flex justify-between">
                <span className="text-gray-600 dark:text-gray-400">عدد الأيام</span>
                <span className="font-semibold text-gray-900 dark:text-white">
                  {subscription.custom_days} يوم
                </span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-gray-600 dark:text-gray-400">الحالة</span>
              <span className="font-semibold text-gray-900 dark:text-white">
                {STATUS_LABELS[subscription.status] || subscription.status}
              </span>
            </div>
          </div>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">التواريخ</h2>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-gray-600 dark:text-gray-400">تاريخ البداية</span>
              <span className="font-semibold text-gray-900 dark:text-white">
                {formatDate(subscription.start_date)}
              </span>
            </div>
            {subscription.end_date && (
              <div className="flex justify-between">
                <span className="text-gray-600 dark:text-gray-400">تاريخ النهاية</span>
                <span className="font-semibold text-gray-900 dark:text-white">
                  {formatDate(subscription.end_date)}
                </span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-gray-600 dark:text-gray-400">الاستحقاق التالي</span>
              <span className={`font-semibold ${
                subscription.is_due_soon ? 'text-orange-600 dark:text-orange-400' : 'text-gray-900 dark:text-white'
              }`}>
                {formatDate(subscription.next_due_date)}
                {subscription.days_until_due !== null && subscription.days_until_due !== undefined && (
                  <span className="ml-2 text-sm">
                    ({subscription.days_until_due === 0 ? 'اليوم' : subscription.days_until_due === 1 ? 'غداً' : `خلال ${subscription.days_until_due} أيام`})
                  </span>
                )}
              </span>
            </div>
          </div>
        </div>
      </div>

      {subscription.description && (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">الوصف</h2>
          <p className="text-gray-600 dark:text-gray-400">{subscription.description}</p>
        </div>
      )}

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">الفواتير المولدة</h2>
          {subscription.is_active && subscription.status === 'active' && (
            <button
              onClick={handleGenerateInvoice}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-md transition-colors"
            >
              إنشاء فاتورة
            </button>
          )}
        </div>
        {generatedInvoices.length === 0 ? (
          <p className="text-gray-500 dark:text-gray-400">لا توجد فواتير مولدة</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
              <thead className="bg-gray-50 dark:bg-gray-700">
                <tr>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                    رقم الفاتورة
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                    المبلغ
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                    تاريخ الإصدار
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                    الحالة
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white dark:bg-gray-800 divide-y divide-gray-200 dark:divide-gray-700">
                {generatedInvoices.map((invoice) => (
                  <tr key={invoice.id}>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-white">
                      {invoice.invoice_number}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-white amount-container">
                      <div className="min-w-0">
                        <AmountDisplay
                          amount={Number(invoice.total_amount)}
                          currency={invoice.currency}
                          size="sm"
                          threshold={invoice.currency === 'IQD' ? 1000 : 1000000}
                          className="text-gray-900 dark:text-white"
                        />
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-white">
                      {formatDate(invoice.issue_date)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm">
                      <span className={`px-2 py-1 rounded-full text-xs ${
                        invoice.status === 'paid' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' :
                        invoice.status === 'overdue' ? 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200' :
                        'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200'
                      }`}>
                        {invoice.status === 'paid' ? 'مدفوع' :
                         invoice.status === 'overdue' ? 'متأخر' :
                         invoice.status === 'sent' ? 'مرسل' : invoice.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">إحصائيات</h2>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <span className="text-gray-600 dark:text-gray-400">عدد الفواتير المولدة</span>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">
              {subscription.total_generated || 0}
            </p>
          </div>
          {subscription.last_generated_date && (
            <div>
              <span className="text-gray-600 dark:text-gray-400">آخر فاتورة مولدة</span>
              <p className="text-lg font-semibold text-gray-900 dark:text-white">
                {formatDate(subscription.last_generated_date)}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

