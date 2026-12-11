'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { aiAPI } from '@/lib/api';
import Loading, { SkeletonCard } from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { useLanguage } from '@/contexts/LanguageContext';
import { Icon } from '@/components/Icon';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, LineChart, Line } from 'recharts';

export default function AdminReportsPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [report, setReport] = useState<any>(null);
  const [periodDays, setPeriodDays] = useState(30);
  const [generating, setGenerating] = useState(false);
  
  const { execute: loadReport, loading } = useApi({ showErrorToast: true });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const data = await loadReport(() => aiAPI.getAdminReports({ period_days: periodDays }));
      if (data) {
        setReport(data);
      }
    } catch (error: any) {
      if (error.response?.status === 403) {
        router.push('/system/dashboard');
      }
      console.error('Error loading admin report:', error);
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const data = await aiAPI.getAdminReports({ period_days: periodDays });
      if (data) {
        setReport(data);
      }
    } catch (error) {
      console.error('Error generating report:', error);
    } finally {
      setGenerating(false);
    }
  };

  const prepareActivityData = () => {
    if (!report?.charts_data?.activity_timeline) return [];
    const timeline = report.charts_data.activity_timeline;
    return Object.entries(timeline).map(([date, count]) => ({
      date: new Date(date).toLocaleDateString('ar', { month: 'short', day: 'numeric' }),
      count: count
    }));
  };

  if (loading && !report) {
    return (
      <div className="p-6">
        <SkeletonCard />
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">{t('ai.admin_reports.title')}</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">{t('ai.admin_reports.subtitle')}</p>
        </div>
        <div className="flex gap-3">
          <select
            value={periodDays}
            onChange={(e) => setPeriodDays(Number(e.target.value))}
            className="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
          >
            <option value={7}>{t('ai.admin_reports.period_7_days')}</option>
            <option value={30}>{t('ai.admin_reports.period_30_days')}</option>
            <option value={90}>{t('ai.admin_reports.period_90_days')}</option>
          </select>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            {generating ? t('ai.admin_reports.generating') : t('ai.admin_reports.generate')}
          </button>
        </div>
      </div>

      {!report ? (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-12 text-center">
          <p className="text-gray-600 dark:text-gray-400 text-lg mb-4">{t('ai.admin_reports.no_report')}</p>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            {generating ? t('ai.admin_reports.generating') : t('ai.admin_reports.generate_first')}
          </button>
        </div>
      ) : (
        <>
          {/* Summary */}
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4 text-gray-900 dark:text-white">{t('ai.admin_reports.summary')}</h2>
            <p className="text-gray-700 dark:text-gray-300">{report.summary}</p>
          </div>

          {/* Key Metrics */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {Object.entries(report.key_metrics || {}).map(([key, value]) => (
              <div key={key} className="bg-white dark:bg-gray-800 rounded-lg shadow p-4">
                <div className="text-sm text-gray-600 dark:text-gray-400 mb-1">{t(`ai.admin_reports.metric.${key}`) || key}</div>
                <div className="text-2xl font-bold text-gray-900 dark:text-white">
                  {typeof value === 'number' ? value.toLocaleString() : String(value)}
                </div>
              </div>
            ))}
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Risk Distribution */}
            {report.charts_data?.risk_distribution && (
              <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                <h3 className="text-lg font-semibold mb-4 text-gray-900 dark:text-white">{t('ai.admin_reports.risk_distribution')}</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={[
                    { name: t('ai.admin_reports.risk_low'), value: report.charts_data.risk_distribution.low || 0 },
                    { name: t('ai.admin_reports.risk_medium'), value: report.charts_data.risk_distribution.medium || 0 },
                    { name: t('ai.admin_reports.risk_high'), value: report.charts_data.risk_distribution.high || 0 },
                  ]}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="value" fill="#3B82F6" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Activity Timeline */}
            {prepareActivityData().length > 0 && (
              <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                <h3 className="text-lg font-semibold mb-4 text-gray-900 dark:text-white">{t('ai.admin_reports.activity_timeline')}</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={prepareActivityData()}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" />
                    <YAxis />
                    <Tooltip />
                    <Line type="monotone" dataKey="count" stroke="#3B82F6" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          {/* Insights */}
          {report.insights && report.insights.length > 0 && (
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold mb-4 text-gray-900 dark:text-white">{t('ai.admin_reports.insights')}</h2>
              <ul className="space-y-2">
                {report.insights.map((insight: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-2 text-gray-700 dark:text-gray-300">
                    <span className="text-blue-600 dark:text-blue-400 mt-1">•</span>
                    <span>{insight}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Recommendations */}
          {report.recommendations && report.recommendations.length > 0 && (
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold mb-4 text-gray-900 dark:text-white">{t('ai.admin_reports.recommendations')}</h2>
              <ul className="space-y-2">
                {report.recommendations.map((rec: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-2 text-gray-700 dark:text-gray-300">
                    <Icon name="success" className="mt-1 h-4 w-4 text-green-600 dark:text-green-400" />
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
}

