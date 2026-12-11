'use client';

import { useState, useEffect } from 'react';
import { formatAmount } from '@/lib/format';
import { CURRENCIES } from '@/lib/currencies';

interface RecurringInvoiceFormProps {
  subscription?: any;
  categories?: any[];
  onSubmit: (data: any) => Promise<void>;
  onCancel: () => void;
}

const RECURRENCE_TYPES = [
  { value: 'weekly', label: 'أسبوعي' },
  { value: 'biweekly', label: 'كل أسبوعين' },
  { value: 'monthly', label: 'شهري' },
  { value: 'quarterly', label: 'ربع سنوي' },
  { value: 'yearly', label: 'سنوي' },
  { value: 'custom', label: 'مخصص' },
];

export default function RecurringInvoiceForm({
  subscription,
  categories = [],
  onSubmit,
  onCancel,
}: RecurringInvoiceFormProps) {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    amount: '',
    currency: 'USD',
    category: '',
    recurrence_type: 'monthly',
    custom_days: '',
    start_date: '',
    end_date: '',
    next_due_date: '',
    is_active: true,
    status: 'active',
    auto_create_expense: true,
    expense_category: '',
    notify_days_before: [] as number[],
    provider_name: '',
    provider_contact: '',
    notes: '',
  });
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [notifyDaysInput, setNotifyDaysInput] = useState('');

  useEffect(() => {
    if (subscription) {
      setFormData({
        name: subscription.name || '',
        description: subscription.description || '',
        amount: subscription.amount?.toString() || '',
        currency: subscription.currency || 'USD',
        category: subscription.category_id?.toString() || '',
        recurrence_type: subscription.recurrence_type || 'monthly',
        custom_days: subscription.custom_days?.toString() || '',
        start_date: subscription.start_date || '',
        end_date: subscription.end_date || '',
        next_due_date: subscription.next_due_date || subscription.start_date || '',
        is_active: subscription.is_active !== false,
        status: subscription.status || 'active',
        auto_create_expense: subscription.auto_create_expense !== false,
        expense_category: subscription.expense_category_id?.toString() || '',
        notify_days_before: subscription.notify_days_before || [],
        provider_name: subscription.provider_name || '',
        provider_contact: subscription.provider_contact || '',
        notes: subscription.notes || '',
      });
      setNotifyDaysInput((subscription.notify_days_before || []).join(', '));
    }
  }, [subscription]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    
    if (!formData.name || !formData.amount || !formData.start_date) {
      setError('يرجى ملء جميع الحقول المطلوبة');
      return;
    }

    const amountNum = parseFloat(formData.amount);
    if (!amountNum || amountNum <= 0) {
      setError('يرجى إدخال مبلغ صحيح');
      return;
    }

    if (formData.recurrence_type === 'custom' && !formData.custom_days) {
      setError('يرجى تحديد عدد الأيام عند اختيار نوع التكرار المخصص');
      return;
    }

    // Parse notify_days_before
    const notifyDays = notifyDaysInput
      .split(',')
      .map(d => parseInt(d.trim()))
      .filter(d => !isNaN(d) && d > 0);

    setIsSubmitting(true);
    try {
      await onSubmit({
        ...formData,
        amount: amountNum,
        category: formData.category ? parseInt(formData.category) : null,
        expense_category: formData.expense_category ? parseInt(formData.expense_category) : null,
        custom_days: formData.custom_days ? parseInt(formData.custom_days) : null,
        notify_days_before: notifyDays,
        end_date: formData.end_date || null,
        next_due_date: formData.next_due_date || formData.start_date,
      });
    } catch (err: any) {
      setError(err.response?.data?.error || err.message || 'حدث خطأ أثناء الحفظ');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {error && (
        <div className="p-3 bg-red-100 border border-red-400 text-red-700 rounded">
          {error}
        </div>
      )}

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          الاسم <span className="text-red-500">*</span>
        </label>
        <input
          type="text"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          required
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          الوصف
        </label>
        <textarea
          value={formData.description}
          onChange={(e) => setFormData({ ...formData, description: e.target.value })}
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          rows={3}
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            المبلغ <span className="text-red-500">*</span>
          </label>
          <input
            type="number"
            step="0.01"
            min="0"
            value={formData.amount}
            onChange={(e) => setFormData({ ...formData, amount: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
            required
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            العملة
          </label>
          <select
            value={formData.currency}
            onChange={(e) => setFormData({ ...formData, currency: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          >
            {CURRENCIES.map((curr) => (
              <option key={curr.code} value={curr.code}>
                {curr.code} - {curr.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            نوع التكرار
          </label>
          <select
            value={formData.recurrence_type}
            onChange={(e) => setFormData({ ...formData, recurrence_type: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          >
            {RECURRENCE_TYPES.map((type) => (
              <option key={type.value} value={type.value}>
                {type.label}
              </option>
            ))}
          </select>
        </div>
        {formData.recurrence_type === 'custom' && (
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              عدد الأيام <span className="text-red-500">*</span>
            </label>
            <input
              type="number"
              min="1"
              value={formData.custom_days}
              onChange={(e) => setFormData({ ...formData, custom_days: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
              required={formData.recurrence_type === 'custom'}
            />
          </div>
        )}
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            تاريخ البداية <span className="text-red-500">*</span>
          </label>
          <input
            type="date"
            value={formData.start_date}
            onChange={(e) => {
              const newStartDate = e.target.value;
              setFormData({
                ...formData,
                start_date: newStartDate,
                next_due_date: formData.next_due_date || newStartDate,
              });
            }}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
            required
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            تاريخ النهاية (اختياري)
          </label>
          <input
            type="date"
            value={formData.end_date}
            onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
            min={formData.start_date}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          />
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          تاريخ الاستحقاق التالي
        </label>
        <input
          type="date"
          value={formData.next_due_date}
          onChange={(e) => setFormData({ ...formData, next_due_date: e.target.value })}
          min={formData.start_date}
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            الفئة
          </label>
          <select
            value={formData.category}
            onChange={(e) => setFormData({ ...formData, category: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          >
            <option value="">اختر فئة</option>
            {categories.map((cat) => (
              <option key={cat.id} value={cat.id}>
                {cat.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            الحالة
          </label>
          <select
            value={formData.status}
            onChange={(e) => setFormData({ ...formData, status: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          >
            <option value="active">نشط</option>
            <option value="paused">متوقف</option>
            <option value="cancelled">ملغي</option>
            <option value="completed">مكتمل</option>
          </select>
        </div>
      </div>

      <div className="flex items-center">
        <input
          type="checkbox"
          id="auto_create_expense"
          checked={formData.auto_create_expense}
          onChange={(e) => setFormData({ ...formData, auto_create_expense: e.target.checked })}
          className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
        />
        <label htmlFor="auto_create_expense" className="ml-2 block text-sm text-gray-700 dark:text-gray-300">
          إنشاء نفقة تلقائياً عند الاستحقاق
        </label>
      </div>

      {formData.auto_create_expense && (
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            فئة النفقة التلقائية
          </label>
          <select
            value={formData.expense_category}
            onChange={(e) => setFormData({ ...formData, expense_category: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          >
            <option value="">اختر فئة</option>
            {categories.map((cat) => (
              <option key={cat.id} value={cat.id}>
                {cat.name}
              </option>
            ))}
          </select>
        </div>
      )}

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          أيام الإشعار قبل الاستحقاق (مفصولة بفواصل)
        </label>
        <input
          type="text"
          value={notifyDaysInput}
          onChange={(e) => setNotifyDaysInput(e.target.value)}
          placeholder="مثال: 1, 3, 7"
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            اسم المزود
          </label>
          <input
            type="text"
            value={formData.provider_name}
            onChange={(e) => setFormData({ ...formData, provider_name: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            معلومات الاتصال
          </label>
          <input
            type="text"
            value={formData.provider_contact}
            onChange={(e) => setFormData({ ...formData, provider_contact: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          />
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          ملاحظات
        </label>
        <textarea
          value={formData.notes}
          onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
          rows={3}
        />
      </div>

      <div className="flex gap-2">
        <button
          type="submit"
          disabled={isSubmitting}
          className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white rounded-md transition-colors"
        >
          {isSubmitting ? 'جاري الحفظ...' : subscription ? 'تحديث' : 'إضافة'}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="px-4 py-2 bg-gray-600 hover:bg-gray-700 disabled:bg-gray-400 text-white rounded-md transition-colors"
        >
          إلغاء
        </button>
      </div>
    </form>
  );
}

