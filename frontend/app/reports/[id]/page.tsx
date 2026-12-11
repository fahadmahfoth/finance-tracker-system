'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { reportsAPI } from '@/lib/api';
import { exportReportToPDF, exportReportToCSV } from '@/lib/export';
import { formatAmount, formatDate } from '@/lib/format';
import AmountDisplay from '@/components/AmountDisplay';
import Loading from '@/components/Loading';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePreferences } from '@/contexts/PreferencesContext';

export default function ReportDetailPage() {
  const router = useRouter();
  const params = useParams();
  const reportId = params.id as string;
  const { t } = useLanguage();
  const { preferences } = usePreferences();
  const [report, setReport] = useState<any>(null);
  const [analysis, setAnalysis] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (reportId) {
      loadReport();
    }
  }, [reportId]);

  const loadReport = async () => {
    try {
      const response = await reportsAPI.detail(parseInt(reportId));
      setReport(response.data?.report);
      setAnalysis(response.data?.analysis);
    } catch (error: any) {
      console.error('Error loading report:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleExportPDF = () => {
    if (report && analysis) {
      exportReportToPDF(report, analysis);
    }
  };

  const handleExportCSV = () => {
    if (report && analysis) {
      exportReportToCSV(report, analysis);
    }
  };

  if (loading) {
    return <Loading />;
  }

  if (!report) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <svg className="w-16 h-16 text-gray-300 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <p className="text-gray-500 text-lg font-medium mb-2">{t('reports.report_not_found')}</p>
          <button
            onClick={() => router.push('/reports')}
            className="px-6 py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transition-all duration-200"
          >
            {t('reports.back_to_reports')}
          </button>
        </div>
      </div>
    );
  }

  const currency = report.base_currency || report.currency || analysis?.summary?.base_currency || 'USD';

  return (
    <ErrorBoundary>
      <div className="container mx-auto px-4 py-8 max-w-7xl">
        {/* Header */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <button
              onClick={() => router.push('/reports')}
              className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-4 transition-colors"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
              </svg>
              {t('reports.back_to_reports')}
            </button>
            <h1 className="text-4xl font-bold text-gray-900 mb-2">{report.title || t('reports.default_title')}</h1>
            {report.period_start && report.period_end && (
              <p className="text-gray-600">
                {formatDate(report.period_start)} - {formatDate(report.period_end)}
              </p>
            )}
          </div>
          <div className="flex gap-3">
          <button
            onClick={handleExportPDF}
              className="px-5 py-3 bg-gradient-to-r from-red-600 to-rose-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 transition-all duration-200 flex items-center gap-2"
          >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
              </svg>
            {t('reports.export_pdf')}
          </button>
          <button
            onClick={handleExportCSV}
              className="px-5 py-3 bg-gradient-to-r from-green-600 to-emerald-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 transition-all duration-200 flex items-center gap-2"
          >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            {t('reports.export_csv')}
          </button>
        </div>
      </div>

        {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="bg-gradient-to-br from-green-50 to-emerald-50 p-6 rounded-2xl shadow-lg hover:shadow-xl transition-all duration-200 border border-green-100 card-hover">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-green-100 rounded-xl">
                <svg className="w-6 h-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
            </div>
            <h3 className="text-gray-600 mb-2 text-sm font-semibold uppercase tracking-wide">{t('reports.total_income')}</h3>
            <div className="min-w-0">
              <AmountDisplay
                amount={report.total_income || 0}
                currency={currency}
                size="xl"
                threshold={currency === 'IQD' ? 1000 : 1000000}
                className="text-green-600"
              />
            </div>
        </div>
          <div className="bg-gradient-to-br from-red-50 to-rose-50 p-6 rounded-2xl shadow-lg hover:shadow-xl transition-all duration-200 border border-red-100 card-hover amount-container">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-red-100 rounded-xl">
                <svg className="w-6 h-6 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 9V7a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2m2 4h10a2 2 0 002-2v-6a2 2 0 00-2-2H9a2 2 0 00-2 2v6a2 2 0 002 2zm7-5a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
              </div>
            </div>
            <h3 className="text-gray-600 mb-2 text-sm font-semibold uppercase tracking-wide">{t('reports.total_expense')}</h3>
            <div className="min-w-0">
              <AmountDisplay
                amount={report.total_expense || 0}
                currency={currency}
                size="xl"
                threshold={currency === 'IQD' ? 1000 : 1000000}
                className="text-red-600"
              />
            </div>
        </div>
          <div className="bg-gradient-to-br from-blue-50 to-indigo-50 p-6 rounded-2xl shadow-lg hover:shadow-xl transition-all duration-200 border border-blue-100 card-hover amount-container">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-blue-100 rounded-xl">
                <svg className="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                </svg>
              </div>
            </div>
            <h3 className="text-gray-600 mb-2 text-sm font-semibold uppercase tracking-wide">{t('reports.net_balance')}</h3>
            <div className="min-w-0">
              <AmountDisplay
                amount={report.net_balance || 0}
                currency={currency}
                size="xl"
                threshold={currency === 'IQD' ? 1000 : 1000000}
                className={report.net_balance >= 0 ? 'text-green-600' : 'text-red-600'}
              />
            </div>
        </div>
      </div>

      {/* Analysis */}
      {analysis && (
        <div className="bg-white p-6 rounded-2xl shadow-lg border border-gray-200">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">{t('reports.analysis')}</h2>
            <div className="space-y-6">
            {analysis.top_expense_category && (
                <div className="p-4 bg-red-50 rounded-xl border border-red-100">
                  <h3 className="font-semibold text-gray-900 mb-2">{t('reports.top_expense_category')}</h3>
                  <div className="amount-container">
                    <span className="text-lg font-semibold text-red-700">
                      {analysis.top_expense_category.name}:{' '}
                      <AmountDisplay
                        amount={analysis.top_expense_category.total || 0}
                        currency={currency}
                        size="md"
                        threshold={currency === 'IQD' ? 1000 : 1000000}
                        className="text-red-700"
                      />
                    </span>
                  </div>
              </div>
            )}
            {analysis.top_income_source && (
                <div className="p-4 bg-green-50 rounded-xl border border-green-100">
                  <h3 className="font-semibold text-gray-900 mb-2">{t('reports.top_income_source')}</h3>
                  <div className="amount-container">
                    <span className="text-lg font-semibold text-green-700">
                      {analysis.top_income_source.name}:{' '}
                      <AmountDisplay
                        amount={analysis.top_income_source.total || 0}
                        currency={currency}
                        size="md"
                        threshold={currency === 'IQD' ? 1000 : 1000000}
                        className="text-green-700"
                      />
                    </span>
                  </div>
              </div>
            )}
            {analysis.goal_progress && Object.keys(analysis.goal_progress).length > 0 && (
              <div>
                  <h3 className="font-semibold text-gray-900 mb-4">{t('reports.goal_progress')}</h3>
                  <div className="space-y-4">
                {Object.values(analysis.goal_progress).map((goal: any, index: number) => (
                      <div key={index} className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                        <div className="flex justify-between items-center mb-3">
                          <span className="font-semibold text-gray-900">{goal.title}</span>
                          <span className="text-lg font-bold text-blue-600">{goal.progress?.toFixed(1) || 0}%</span>
                    </div>
                        <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
                      <div
                            className="bg-gradient-to-r from-blue-600 to-indigo-600 h-3 rounded-full transition-all duration-500"
                            style={{ width: `${Math.min(100, goal.progress || 0)}%` }}
                      />
                    </div>
                  </div>
                ))}
                  </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
    </ErrorBoundary>
  );
}
