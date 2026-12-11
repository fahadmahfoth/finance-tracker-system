'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { incomeAPI } from '@/lib/api';
import { CURRENCIES } from '@/lib/currencies';
import { formatAmount } from '@/lib/format';

export default function IncomePage() {
  const router = useRouter();
  const [sources, setSources] = useState<any[]>([]);
  const [entries, setEntries] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showSourceModal, setShowSourceModal] = useState(false);
  const [showEntryModal, setShowEntryModal] = useState(false);
  const [sourceForm, setSourceForm] = useState({
    name: '',
    type: 'salary',
    currency: 'USD',
  });
  const [entryForm, setEntryForm] = useState({
    source: '',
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
      const [sourcesRes, entriesRes] = await Promise.all([
        incomeAPI.sources.list(),
        incomeAPI.entries.list(),
      ]);
      setSources(sourcesRes.data.results || sourcesRes.data);
      setEntries(entriesRes.data.results || entriesRes.data);
    } catch (error) {
      console.error('Error loading income data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateSource = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await incomeAPI.sources.create(sourceForm);
      setShowSourceModal(false);
      setSourceForm({ name: '', type: 'salary', currency: 'USD' });
      loadData();
    } catch (error) {
      console.error('Error creating source:', error);
    }
  };

  const handleCreateEntry = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await incomeAPI.entries.create({
        ...entryForm,
        amount: parseFloat(entryForm.amount),
        source: parseInt(entryForm.source),
      });
      setShowEntryModal(false);
      setEntryForm({ source: '', amount: '', date: '', currency: 'USD', notes: '' });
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
        <h1 className="text-3xl font-bold">Income</h1>
        <div className="flex gap-2">
          <button
            onClick={() => setShowSourceModal(true)}
            className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700"
          >
            Add Source
          </button>
          <button
            onClick={() => setShowEntryModal(true)}
            className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
          >
            Add Entry
          </button>
        </div>
      </div>

      {/* Sources Section */}
      <div className="mb-8">
        <h2 className="text-2xl font-bold mb-4">Income Sources</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {sources.map((source: any) => (
            <div key={source.id} className="bg-white p-4 rounded-lg shadow">
              <h3 className="font-semibold">{source.name}</h3>
              <p className="text-sm text-gray-600">{source.type}</p>
              <p className="text-sm font-medium">{source.currency}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Entries Section */}
      <div>
        <h2 className="text-2xl font-bold mb-4">Income Entries</h2>
        <div className="bg-white rounded-lg shadow overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-2 text-left">Date</th>
                <th className="px-4 py-2 text-left">Source</th>
                <th className="px-4 py-2 text-right">Amount</th>
                <th className="px-4 py-2 text-left">Currency</th>
                <th className="px-4 py-2 text-left">Notes</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((entry: any) => (
                <tr key={entry.id} className="border-t">
                  <td className="px-4 py-2">{entry.date}</td>
                  <td className="px-4 py-2">{entry.source}</td>
                  <td className="px-4 py-2 text-right font-semibold text-green-600">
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

      {/* Source Modal */}
      {showSourceModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white p-6 rounded-lg w-full max-w-md">
            <h2 className="text-2xl font-bold mb-4">Add Income Source</h2>
            <form onSubmit={handleCreateSource} className="space-y-4">
              <div>
                <label className="block mb-2">Name</label>
                <input
                  type="text"
                  value={sourceForm.name}
                  onChange={(e) => setSourceForm({ ...sourceForm, name: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                />
              </div>
              <div>
                <label className="block mb-2">Type</label>
                <select
                  value={sourceForm.type}
                  onChange={(e) => setSourceForm({ ...sourceForm, type: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="salary">Salary</option>
                  <option value="freelance">Freelance</option>
                  <option value="investment">Investment</option>
                  <option value="business">Business</option>
                  <option value="other">Other</option>
                </select>
              </div>
              <div>
                <label className="block mb-2">Currency</label>
                <select
                  value={sourceForm.currency}
                  onChange={(e) => setSourceForm({ ...sourceForm, currency: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  {CURRENCIES.map((currency) => (
                    <option key={currency.code} value={currency.code}>
                      {currency.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700"
                >
                  Create
                </button>
                <button
                  type="button"
                  onClick={() => setShowSourceModal(false)}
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
            <h2 className="text-2xl font-bold mb-4">Add Income Entry</h2>
            <form onSubmit={handleCreateEntry} className="space-y-4">
              <div>
                <label className="block mb-2">Source</label>
                <select
                  value={entryForm.source}
                  onChange={(e) => setEntryForm({ ...entryForm, source: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  required
                >
                  <option value="">Select Source</option>
                  {sources.map((source: any) => (
                    <option key={source.id} value={source.id}>
                      {source.name}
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
                  className="flex-1 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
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

