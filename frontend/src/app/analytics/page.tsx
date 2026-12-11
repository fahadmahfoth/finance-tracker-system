'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { analyticsAPI } from '@/lib/api';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts';
import ChartCard from '@/components/ChartCard';
import { formatAmount } from '@/lib/format';

export default function AnalyticsPage() {
  const router = useRouter();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadAnalytics();
  }, []);

  const loadAnalytics = async () => {
    try {
      const response = await analyticsAPI.summary();
      setData(response.data);
    } catch (error) {
      console.error('Error loading analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="flex items-center justify-center min-h-screen">Loading...</div>;
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">Analytics</h1>

      {/* Cashflow Trend Chart */}
      <ChartCard title="Cashflow Trend" className="mb-8">
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data?.trend_charts?.cashflow_trend || []}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="income" stroke="#22c55e" name="Income" />
            <Line type="monotone" dataKey="expense" stroke="#ef4444" name="Expense" />
            <Line type="monotone" dataKey="net" stroke="#3b82f6" name="Net" />
          </LineChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* Goal Progress Chart */}
      {data?.goal_progress_summary && data.goal_progress_summary.length > 0 && (
        <ChartCard title="Goal Progress" className="mb-8">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data.goal_progress_summary}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="title" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="progress_percentage" fill="#3b82f6" name="Progress %" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      )}

      {/* Comparison */}
      {data?.comparison && (
        <ChartCard title="Month Comparison">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <h3 className="font-semibold mb-2">Current Month</h3>
              <p>Income: {formatAmount(data.comparison.current.income, data.base_currency || 'USD')}</p>
              <p>Expense: {formatAmount(data.comparison.current.expense, data.base_currency || 'USD')}</p>
              <p>Net: {formatAmount(data.comparison.current.net, data.base_currency || 'USD')}</p>
            </div>
            <div>
              <h3 className="font-semibold mb-2">Previous Month</h3>
              <p>Income: {formatAmount(data.comparison.previous.income, data.base_currency || 'USD')}</p>
              <p>Expense: {formatAmount(data.comparison.previous.expense, data.base_currency || 'USD')}</p>
              <p>Net: {formatAmount(data.comparison.previous.net, data.base_currency || 'USD')}</p>
            </div>
          </div>
          <div className="mt-4">
            <h3 className="font-semibold mb-2">Changes</h3>
            <p>Income Change: {data.comparison.changes.income_percentage.toFixed(1)}%</p>
            <p>Expense Change: {data.comparison.changes.expense_percentage.toFixed(1)}%</p>
          </div>
        </ChartCard>
      )}
    </div>
  );
}

