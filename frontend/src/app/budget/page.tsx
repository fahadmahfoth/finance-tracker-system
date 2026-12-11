'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { budgetsAPI } from '@/lib/api';
import { formatAmount, formatDate } from '@/lib/format';
import { CURRENCIES } from '@/lib/currencies';

export default function BudgetPage() {
  const router = useRouter();
  const [budgets, setBudgets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    amount: '',
    currency: 'USD',
    period: 'monthly',
    start_date: '',
    end_date: '',
    category: '',
  });

  useEffect(() => {
    loadBudgets();
  }, []);

  const loadBudgets = async () => {
    try {
      const response = await budgetsAPI.list();
      setBudgets(response.data.results || response.data);
    } catch (error) {
      console.error('Error loading budgets:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await budgetsAPI.create({
        ...formData,
        amount: parseFloat(formData.amount),
        category: formData.category ? parseInt(formData.category) : null,
      });
      setShowModal(false);
      setFormData({
        name: '',
        amount: '',
        currency: 'USD',
        period: 'monthly',
        start_date: '',
        end_date: '',
        category: '',
      });
      loadBudgets();
    } catch (error) {
      console.error('Error creating budget:', error);
    }
  };

  if (loading) {
    return <div className="flex items-center justify-center min-h-screen">Loading...</div>;
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-3xl font-bold">Budgets</h1>
        <button
          onClick={() => setShowModal(true)}
          className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
        >
          Add Budget
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {budgets.map((budget: any) => (
          <div key={budget.id} className="bg-white p-6 rounded-lg shadow">
            <div className="flex justify-between items-start mb-4">
              <h3 className="text-xl font-semibold">{budget.name}</h3>
              <span className={`px-2 py-1 text-xs rounded ${
                budget.is_active ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
              }`}>
                {budget.is_active ? 'Active' : 'Inactive'}
              </span>
            </div>
            
            <div className="mb-4">
              <div className="flex justify-between mb-2 text-sm">
                <span className="text-gray-600">Budget:</span>
                <span className="font-semibold">{formatAmount(budget.amount, budget.currency)}</span>
              </div>
              <div className="flex justify-between mb-2 text-sm">
                <span className="text-gray-600">Spent:</span>
                <span className="font-semibold text-red-600">
                  {formatAmount(budget.spent_amount, budget.currency)}
                </span>
              </div>
              <div className="flex justify-between mb-2 text-sm">
                <span className="text-gray-600">Remaining:</span>
                <span className="font-semibold text-green-600">
                  {formatAmount(budget.remaining_amount, budget.currency)}
                </span>
              </div>
            </div>

            <div className="mb-4">
              <div className="flex justify-between mb-2 text-sm">
                <span className="text-gray-600">Progress</span>
                <span className="font-semibold">{budget.progress_percentage.toFixed(1)}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className={`h-2 rounded-full transition-all ${
                    budget.progress_percentage >= 100 ? 'bg-red-600' :
                    budget.progress_percentage >= 80 ? 'bg-yellow-500' :
                    'bg-green-600'
                  }`}
                  style={{ width: `${Math.min(100, budget.progress_percentage)}%` }}
                />
              </div>
            </div>

            <div className="text-xs text-gray-500">
              <p>Period: {budget.period}</p>
              <p>{formatDate(budget.start_date)} - {formatDate(budget.end_date)}</p>
            </div>
          </div>
        ))}
      </div>

      {showModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white p-6 rounded-lg w-full max-w-md">
            <h2 className="text-2xl font-bold mb-4">Add Budget</h2>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block mb-2">Name</label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                />
              </div>
              <div>
                <label className="block mb-2">Amount</label>
                <input
                  type="number"
                  value={formData.amount}
                  onChange={(e) => setFormData({ ...formData, amount: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                  step="0.01"
                  min="0"
                />
              </div>
              <div>
                <label className="block mb-2">Currency</label>
                <select
                  value={formData.currency}
                  onChange={(e) => setFormData({ ...formData, currency: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  {CURRENCIES.map((currency) => (
                    <option key={currency.code} value={currency.code}>
                      {currency.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block mb-2">Period</label>
                <select
                  value={formData.period}
                  onChange={(e) => setFormData({ ...formData, period: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="monthly">Monthly</option>
                  <option value="yearly">Yearly</option>
                  <option value="custom">Custom</option>
                </select>
              </div>
              <div>
                <label className="block mb-2">Start Date</label>
                <input
                  type="date"
                  value={formData.start_date}
                  onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                />
              </div>
              <div>
                <label className="block mb-2">End Date</label>
                <input
                  type="date"
                  value={formData.end_date}
                  onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                />
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
                >
                  Create
                </button>
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="flex-1 bg-gray-300 text-gray-700 px-4 py-2 rounded hover:bg-gray-400"
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

