'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { debtsAPI, debtPaymentsAPI } from '@/lib/api';
import DebtPaymentForm from '@/components/DebtPaymentForm';
import PayoffScheduleChart from '@/components/PayoffScheduleChart';
import Loading, { SkeletonCard } from '@/components/Loading';
import Modal from '@/components/Modal';
import { useApi } from '@/hooks/useApi';
import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import ProgressBar from '@/components/ProgressBar';

export default function DebtDetailPage() {
  const router = useRouter();
  const params = useParams();
  const debtId = parseInt(params.id as string);
  
  const [debt, setDebt] = useState<any>(null);
  const [payments, setPayments] = useState<any[]>([]);
  const [payoffSchedule, setPayoffSchedule] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showPaymentModal, setShowPaymentModal] = useState(false);

  const { execute: loadDebt, loading: loadingDebt } = useApi({ showErrorToast: true });
  const { execute: loadPayments, loading: loadingPayments } = useApi({ showErrorToast: true });
  const { execute: loadSchedule, loading: loadingSchedule } = useApi({ showErrorToast: true });
  const { execute: createPayment } = useApi({ showErrorToast: true });
  const { execute: deletePayment } = useApi({ showErrorToast: true });

  useEffect(() => {
    if (debtId) {
      loadData();
    }
  }, [debtId]);

  const loadData = async () => {
    try {
      const [debtData, paymentsData, scheduleData] = await Promise.all([
        loadDebt(() => debtsAPI.get(debtId)),
        loadPayments(() => debtPaymentsAPI.list({ debt: debtId })),
        loadSchedule(() => debtsAPI.payoffSchedule(debtId)),
      ]);

      if (debtData) setDebt(debtData);
      if (paymentsData) setPayments(paymentsData);
      if (scheduleData) setPayoffSchedule(scheduleData);
    } catch (error) {
      console.error('Error loading debt details:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAddPayment = async (data: { amount: number; payment_date: string; notes?: string }) => {
    try {
      await createPayment(() => debtPaymentsAPI.create({
        debt: debtId,
        ...data,
      }));
      setShowPaymentModal(false);
      loadData();
    } catch (error) {
      console.error('Error creating payment:', error);
      throw error;
    }
  };

  const handleDeletePayment = async (id: number) => {
    if (!confirm('هل أنت متأكد من حذف هذه الدفعة؟')) return;
    
    try {
      await deletePayment(() => debtPaymentsAPI.delete(id));
      loadData();
    } catch (error) {
      console.error('Error deleting payment:', error);
    }
  };

  if (loading || loadingDebt) {
    return (
      <div className="container mx-auto px-4 py-8">
        <SkeletonCard />
      </div>
    );
  }

  if (!debt) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="bg-white dark:bg-gray-800 p-8 rounded-lg shadow text-center">
          <p className="text-gray-500 dark:text-gray-400">الدين غير موجود</p>
          <button
            onClick={() => router.push('/debts')}
            className="mt-4 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-md transition-colors"
          >
            العودة إلى قائمة الديون
          </button>
        </div>
      </div>
    );
  }

  const total = typeof debt.total_amount === 'string' ? parseFloat(debt.total_amount) : debt.total_amount;
  const remaining = typeof debt.remaining_amount === 'string' ? parseFloat(debt.remaining_amount) : debt.remaining_amount;
  const paid = total - remaining;
  const completion = debt.completion_percentage || 0;

  const debtTypeLabels: Record<string, string> = {
    personal_loan: 'قرض شخصي',
    mortgage: 'رهن عقاري',
    car_loan: 'قرض سيارة',
    business_loan: 'قرض تجاري',
    other: 'أخرى',
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-6">
        <button
          onClick={() => router.push('/debts')}
          className="text-blue-600 hover:text-blue-700 dark:text-blue-400 mb-4"
        >
          ← العودة إلى قائمة الديون
        </button>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">{debt.name}</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-2">
          {debtTypeLabels[debt.debt_type] || debt.debt_type}
        </p>
      </div>

      {/* Debt Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
        <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow amount-container">
          <h3 className="text-sm font-medium text-gray-600 dark:text-gray-400 mb-2">إجمالي الدين</h3>
          <div className="min-w-0">
            <AmountDisplay
              amount={total}
              currency={debt.currency}
              size="lg"
              threshold={debt.currency === 'IQD' ? 1000 : 1000000}
              className="text-gray-900 dark:text-white"
            />
          </div>
        </div>
        <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow amount-container">
          <h3 className="text-sm font-medium text-gray-600 dark:text-gray-400 mb-2">المبلغ المتبقي</h3>
          <div className="min-w-0">
            <AmountDisplay
              amount={remaining}
              currency={debt.currency}
              size="lg"
              threshold={debt.currency === 'IQD' ? 1000 : 1000000}
              className="text-gray-900 dark:text-white"
            />
          </div>
        </div>
        <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow amount-container">
          <h3 className="text-sm font-medium text-gray-600 dark:text-gray-400 mb-2">المبلغ المدفوع</h3>
          <div className="min-w-0">
            <AmountDisplay
              amount={paid}
              currency={debt.currency}
              size="lg"
              threshold={debt.currency === 'IQD' ? 1000 : 1000000}
              className="text-green-600 dark:text-green-400"
            />
          </div>
        </div>
      </div>

      {/* Progress */}
      <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow mb-6">
        <div className="flex justify-between items-center mb-2">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">نسبة الإتمام</h3>
          <span className="text-lg font-semibold text-gray-900 dark:text-white">
            {completion.toFixed(1)}%
          </span>
        </div>
        <ProgressBar progress={completion} />
      </div>

      {/* Debt Info */}
      <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow mb-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">معلومات الدين</h3>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          <div>
            <p className="text-sm text-gray-600 dark:text-gray-400">تاريخ البداية</p>
            <p className="font-medium text-gray-900 dark:text-white">
              {formatDate(debt.start_date)}
            </p>
          </div>
          {debt.due_date && (
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">تاريخ الاستحقاق</p>
              <p className="font-medium text-gray-900 dark:text-white">
                {formatDate(debt.due_date)}
              </p>
            </div>
          )}
          {debt.monthly_payment && (
            <div className="amount-container">
              <p className="text-sm text-gray-600 dark:text-gray-400">الدفعة الشهرية</p>
              <div className="min-w-0">
                <AmountDisplay
                  amount={debt.monthly_payment}
                  currency={debt.currency}
                  size="sm"
                  threshold={debt.currency === 'IQD' ? 1000 : 1000000}
                  className="font-medium text-gray-900 dark:text-white"
                />
              </div>
            </div>
          )}
          {debt.months_remaining !== null && debt.months_remaining !== undefined && (
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">الأشهر المتبقية</p>
              <p className="font-medium text-gray-900 dark:text-white">
                {debt.months_remaining} شهر
              </p>
            </div>
          )}
          <div>
            <p className="text-sm text-gray-600 dark:text-gray-400">الحالة</p>
            <p className={`font-medium ${debt.is_active ? 'text-green-600' : 'text-gray-600'}`}>
              {debt.is_active ? 'نشط' : 'مكتمل'}
            </p>
          </div>
          {debt.is_overdue && (
            <div>
              <p className="text-sm text-red-600 dark:text-red-400 font-semibold">متأخر</p>
            </div>
          )}
        </div>
        {debt.notes && (
          <div className="mt-4">
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">ملاحظات</p>
            <p className="text-gray-900 dark:text-white">{debt.notes}</p>
          </div>
        )}
      </div>

      {/* Payoff Schedule */}
      {payoffSchedule && payoffSchedule.schedule && (
        <div className="mb-6">
          <PayoffScheduleChart
            schedule={payoffSchedule.schedule}
            currency={debt.currency}
            totalMonths={payoffSchedule.total_months}
          />
        </div>
      )}

      {/* Payments */}
      <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">سجل الدفعات</h3>
          <button
            onClick={() => setShowPaymentModal(true)}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-md transition-colors"
          >
            إضافة دفعة
          </button>
        </div>

        {payments.length === 0 ? (
          <p className="text-gray-500 dark:text-gray-400 text-center py-8">
            لا توجد دفعات مسجلة
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
              <thead className="bg-gray-50 dark:bg-gray-700">
                <tr>
                  <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">
                    التاريخ
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">
                    المبلغ
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">
                    ملاحظات
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">
                    إجراءات
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white dark:bg-gray-800 divide-y divide-gray-200 dark:divide-gray-700">
                {payments.map((payment) => (
                  <tr key={payment.id}>
                    <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900 dark:text-white">
                      {formatDate(payment.payment_date)}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900 dark:text-white amount-container">
                      <div className="min-w-0">
                        <AmountDisplay
                          amount={payment.amount}
                          currency={debt.currency}
                          size="sm"
                          threshold={debt.currency === 'IQD' ? 1000 : 1000000}
                          className="text-gray-900 dark:text-white"
                        />
                      </div>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">
                      {payment.notes || '-'}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap text-sm">
                      <button
                        onClick={() => handleDeletePayment(payment.id)}
                        className="text-red-600 hover:text-red-700 dark:text-red-400"
                      >
                        حذف
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add Payment Modal */}
      {showPaymentModal && (
        <Modal
          isOpen={showPaymentModal}
          onClose={() => setShowPaymentModal(false)}
          title="إضافة دفعة"
        >
          <DebtPaymentForm
            debt={debt}
            onSubmit={handleAddPayment}
            onCancel={() => setShowPaymentModal(false)}
          />
        </Modal>
      )}
    </div>
  );
}

