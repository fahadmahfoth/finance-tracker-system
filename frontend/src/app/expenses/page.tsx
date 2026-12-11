'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { expensesAPI } from '@/lib/api';
import { CURRENCIES } from '@/lib/currencies';
import { formatAmount } from '@/lib/format';

export default function ExpensesPage() {
  const router = useRouter();
  const [categories, setCategories] = useState<any[]>([]);
  const [entries, setEntries] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCategoryModal, setShowCategoryModal] = useState(false);
  const [showEntryModal, setShowEntryModal] = useState(false);
  const [categoryForm, setCategoryForm] = useState({
    name: '',
    type: 'variable',
    monthly_limit: '',
  });
  const [entryForm, setEntryForm] = useState({
    category: '',
    amount: '',
    date: '',
    currency: 'USD',
    notes: '',
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [categoriesRes, entriesRes] = await Promise.all([
        expensesAPI.categories.list(),
        expensesAPI.entries.list(),
      ]);
      setCategories(categoriesRes.data.results || categoriesRes.data);
      setEntries(entriesRes.data.results || entriesRes.data);
    } catch (error) {
      console.error('Error loading expenses data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await expensesAPI.categories.create({
        ...categoryForm,
        monthly_limit: categoryForm.monthly_limit ? parseFloat(categoryForm.monthly_limit) : null,
      });
      setShowCategoryModal(false);
      setCategoryForm({ name: '', type: 'variable', monthly_limit: '' });
      loadData();
    } catch (error) {
      console.error('Error creating category:', error);
    }
  };

  const handleCreateEntry = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await expensesAPI.entries.create({
        ...entryForm,
        amount: parseFloat(entryForm.amount),
        category: parseInt(entryForm.category),
      });
      setShowEntryModal(false);
      setEntryForm({ category: '', amount: '', date: '', currency: 'USD', notes: '' });
      loadData();
    } catch (error) {
      console.error('Error creating entry:', error);
    }
  };

  if (loading) {
    return <div className="flex items-center justify-center min-h-screen">Loading...</div>;
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-3xl font-bold">Expenses</h1>
        <div className="flex gap-2">
          <button
            onClick={() => setShowCategoryModal(true)}
            className="bg-orange-600 text-white px-4 py-2 rounded hover:bg-orange-700"
          >
            Add Category
          </button>
          <button
            onClick={() => setShowEntryModal(true)}
            className="bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700"
          >
            Add Entry
          </button>
        </div>
      </div>

      {/* Categories Section */}
      <div className="mb-8">
        <h2 className="text-2xl font-bold mb-4">Expense Categories</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {categories.map((category: any) => (
            <div key={category.id} className="bg-white p-4 rounded-lg shadow">
              <h3 className="font-semibold">{category.name}</h3>
              <p className="text-sm text-gray-600 capitalize">{category.type}</p>
              {category.monthly_limit && (
                <p className="text-sm font-medium">Limit: ${category.monthly_limit}</p>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Entries Section */}
      <div>
        <h2 className="text-2xl font-bold mb-4">Expense Entries</h2>
        <div className="bg-white rounded-lg shadow overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-2 text-left">Date</th>
                <th className="px-4 py-2 text-left">Category</th>
                <th className="px-4 py-2 text-right">Amount</th>
                <th className="px-4 py-2 text-left">Currency</th>
                <th className="px-4 py-2 text-left">Notes</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((entry: any) => (
                <tr key={entry.id} className="border-t">
                  <td className="px-4 py-2">{entry.date}</td>
                  <td className="px-4 py-2">{entry.category}</td>
                  <td className="px-4 py-2 text-right font-semibold text-red-600">
                    {formatAmount(entry.amount, entry.currency || 'USD')}
                  </td>
                  <td className="px-4 py-2">{entry.currency || 'USD'}</td>
                  <td className="px-4 py-2 text-sm text-gray-600">{entry.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Category Modal */}
      {showCategoryModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white p-6 rounded-lg w-full max-w-md">
            <h2 className="text-2xl font-bold mb-4">Add Expense Category</h2>
            <form onSubmit={handleCreateCategory} className="space-y-4">
              <div>
                <label className="block mb-2">Name</label>
                <input
                  type="text"
                  value={categoryForm.name}
                  onChange={(e) => setCategoryForm({ ...categoryForm, name: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                />
              </div>
              <div>
                <label className="block mb-2">Type</label>
                <select
                  value={categoryForm.type}
                  onChange={(e) => setCategoryForm({ ...categoryForm, type: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="fixed">Fixed</option>
                  <option value="variable">Variable</option>
                </select>
              </div>
              <div>
                <label className="block mb-2">Monthly Limit (Optional)</label>
                <input
                  type="number"
                  value={categoryForm.monthly_limit}
                  onChange={(e) => setCategoryForm({ ...categoryForm, monthly_limit: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  step="0.01"
                  min="0"
                />
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 bg-orange-600 text-white px-4 py-2 rounded hover:bg-orange-700"
                >
                  Create
                </button>
                <button
                  type="button"
                  onClick={() => setShowCategoryModal(false)}
                  className="flex-1 bg-gray-300 text-gray-700 px-4 py-2 rounded hover:bg-gray-400"
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Entry Modal */}
      {showEntryModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white p-6 rounded-lg w-full max-w-md">
            <h2 className="text-2xl font-bold mb-4">Add Expense Entry</h2>
            <form onSubmit={handleCreateEntry} className="space-y-4">
              <div>
                <label className="block mb-2">Category</label>
                <select
                  value={entryForm.category}
                  onChange={(e) => setEntryForm({ ...entryForm, category: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                >
                  <option value="">Select Category</option>
                  {categories.map((category: any) => (
                    <option key={category.id} value={category.id}>
                      {category.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block mb-2">Amount</label>
                <input
                  type="number"
                  value={entryForm.amount}
                  onChange={(e) => setEntryForm({ ...entryForm, amount: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                  step="0.01"
                  min="0"
                />
              </div>
              <div>
                <label className="block mb-2">Date</label>
                <input
                  type="date"
                  value={entryForm.date}
                  onChange={(e) => setEntryForm({ ...entryForm, date: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                />
              </div>
              <div>
                <label className="block mb-2">Currency</label>
                <select
                  value={entryForm.currency}
                  onChange={(e) => setEntryForm({ ...entryForm, currency: e.target.value })}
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
                <label className="block mb-2">Notes</label>
                <textarea
                  value={entryForm.notes}
                  onChange={(e) => setEntryForm({ ...entryForm, notes: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  rows={3}
                />
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700"
                >
                  Create
                </button>
                <button
                  type="button"
                  onClick={() => setShowEntryModal(false)}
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

