'use client';

import { useEffect, useState, useMemo } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { analyticsAPI, goalsAPI, insightsAPI } from '@/lib/api';
import GoalCard from '@/components/GoalCard';
import { formatAmount } from '@/lib/format';
import Loading, { SkeletonCard } from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { ErrorBoundary } from '@/components/ErrorBoundary';

export default function DashboardPage() {
  const router = useRouter();
  const [summary, setSummary] = useState<any>(null);
  const [goals, setGoals] = useState<any[]>([]);
  const [insights, setInsights] = useState<any[]>([]);
  
  const { execute: loadSummary, loading: loadingSummary } = useApi({ showErrorToast: true });
  const { execute: loadGoals, loading: loadingGoals } = useApi({ showErrorToast: true });
  const { execute: loadInsights, loading: loadingInsights } = useApi({ showErrorToast: true });

  const loading = loadingSummary || loadingGoals || loadingInsights;

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [summaryData, goalsData, insightsData] = await Promise.all([
        loadSummary(() => analyticsAPI.summary()),
        loadGoals(() => goalsAPI.progress()),
        loadInsights(() => insightsAPI.active()),
      ]);
      
      if (summaryData) setSummary(summaryData);
      if (goalsData) setGoals(goalsData.goals || []);
      if (insightsData) setInsights(insightsData.insights || []);
    } catch (error) {
      console.error('Error loading dashboard data:', error);
      // Error toast is already shown by useApi hook
    }
  };

  const baseCurrency = useMemo(() => {
    return summary?.base_currency || 'USD';
  }, [summary]);

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-8">Dashboard</h1>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          {[1, 2, 3].map((i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      </div>
    );
  }

  return (
    <ErrorBoundary>
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-8">Dashboard</h1>
        
        {/* Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="bg-white p-6 rounded-lg shadow hover:shadow-lg transition-shadow">
            <h3 className="text-gray-600 mb-2 text-sm font-medium">Net Income</h3>
            <p className="text-2xl font-bold text-green-600">
              {formatAmount(summary?.metrics?.net_income || 0, baseCurrency)}
            </p>
          </div>
          <div className="bg-white p-6 rounded-lg shadow hover:shadow-lg transition-shadow">
            <h3 className="text-gray-600 mb-2 text-sm font-medium">Saving Rate</h3>
            <p className="text-2xl font-bold text-blue-600">
              {summary?.metrics?.saving_rate?.toFixed(1) || '0'}%
            </p>
          </div>
          <div className="bg-white p-6 rounded-lg shadow hover:shadow-lg transition-shadow">
            <h3 className="text-gray-600 mb-2 text-sm font-medium">Average Expense</h3>
            <p className="text-2xl font-bold text-red-600">
              {formatAmount(summary?.metrics?.average_expense || 0, baseCurrency)}
            </p>
          </div>
        </div>

        {/* Goals Section */}
        <div className="bg-white p-6 rounded-lg shadow mb-8">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-2xl font-bold">Active Goals</h2>
            <Link 
              href="/goals" 
              className="text-blue-600 hover:text-blue-800 hover:underline transition-colors"
            >
              View All →
            </Link>
          </div>
          {goals.length === 0 ? (
            <div className="text-center py-8">
              <p className="text-gray-500 mb-4">No active goals</p>
              <Link 
                href="/goals" 
                className="inline-block text-blue-600 hover:text-blue-800 hover:underline transition-colors"
              >
                Create your first goal
              </Link>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {goals.slice(0, 3).map((goal: any) => (
                <GoalCard key={goal.id} goal={goal} />
              ))}
            </div>
          )}
        </div>

        {/* Insights Section */}
        <div className="bg-white p-6 rounded-lg shadow">
          <h2 className="text-2xl font-bold mb-4">Insights</h2>
          {insights.length === 0 ? (
            <p className="text-gray-500">No insights available</p>
          ) : (
            <div className="space-y-2">
              {insights.map((insight: any, index: number) => (
                <div
                  key={index}
                  className={`p-4 rounded transition-colors ${
                    insight.severity === 'danger' ? 'bg-red-50 border-l-4 border-red-500' :
                    insight.severity === 'warning' ? 'bg-yellow-50 border-l-4 border-yellow-500' :
                    'bg-green-50 border-l-4 border-green-500'
                  }`}
                >
                  <p className="text-sm">{insight.message}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </ErrorBoundary>
  );
}

