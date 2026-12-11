'use client';

import { useState, useEffect } from 'react';
import { formatAmount, formatDate } from '@/lib/format';

interface DebtPaymentFormProps {
  debt: {
    id: number;
    name: string;
    remaining_amount: number | string;
    currency: string;
  };
  onSubmit: (data: { amount: number; payment_date: string; notes?: string }) => Promise<void>;
  onCancel: () => void;
  initialData?: {
    amount?: number;
    payment_date?: string;
    notes?: string;
  };
}

export default function DebtPaymentForm({ debt, onSubmit, onCancel, initialData }: DebtPaymentFormProps) {
  const [amount, setAmount] = useState<string>(initialData?.amount?.toString() || '');
  const [paymentDate, setPaymentDate] = useState<string>(
    initialData?.payment_date || new Date().toISOString().split('T')[0]
  );
  const [notes, setNotes] = useState<string>(initialData?.notes || '');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string>('');

  const remaining = typeof debt.remaining_amount === 'string' 
    ? parseFloat(debt.remaining_amount) 
    : debt.remaining_amount;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    const amountNum = parseFloat(amount);
    if (!amountNum || amountNum <= 0) {
      setError('يرجى إدخال مبلغ صحيح');
      return;
    }

    if (amountNum > remaining) {
      setError(`المبلغ لا يمكن أن يكون أكبر من المبلغ المتبقي (${formatAmount(remaining, { currency: debt.currency })})`);
      return;
    }

    setIsSubmitting(true);
    try {
      await onSubmit({
        amount: amountNum,
        payment_date: paymentDate,
        notes: notes.trim() || undefined,
      });
    } catch (err: any) {
      setError(err.response?.data?.error || err.message || 'حدث خطأ أثناء إضافة الدفعة');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          الدين
        </label>
        <input
          type="text"
          value={debt.name}
          disabled
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          المبلغ المتبقي
        </label>
        <input
          type="text"
          value={formatAmount(remaining, { currency: debt.currency })}
          disabled
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          مبلغ الدفعة <span className="text-red-500">*</span>
        </label>
        <input
          type="number"
          step="0.01"
          min="0"
          max={remaining}
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          required
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          placeholder={`أقصى مبلغ: ${formatAmount(remaining, { currency: debt.currency })}`}
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          تاريخ الدفعة <span className="text-red-500">*</span>
        </label>
        <input
          type="date"
          value={paymentDate}
          onChange={(e) => setPaymentDate(e.target.value)}
          required
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          ملاحظات
        </label>
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={3}
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          placeholder="ملاحظات إضافية (اختياري)"
        />
      </div>

      {error && (
        <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-md">
          <p className="text-sm text-red-800 dark:text-red-200">{error}</p>
        </div>
      )}

      <div className="flex gap-2 pt-4">
        <button
          type="submit"
          disabled={isSubmitting}
          className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-md transition-colors"
        >
          {isSubmitting ? 'جاري الحفظ...' : 'حفظ'}
        </button>
        <button
          type="button"
          onClick={onCancel}
          disabled={isSubmitting}
          className="px-4 py-2 bg-gray-600 hover:bg-gray-700 disabled:bg-gray-400 text-white rounded-md transition-colors"
        >
          إلغاء
        </button>
      </div>
    </form>
  );
}

