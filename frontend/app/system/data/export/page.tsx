'use client';

import { useState } from 'react';
import { exportAdvancedData } from '@/lib/export';
import { useLanguage } from '@/contexts/LanguageContext';
import Loading from '@/components/Loading';
import { ErrorBoundary } from '@/components/ErrorBoundary';

export default function DataExportPage() {
  const { t } = useLanguage();
  const [loading, setLoading] = useState(false);
  const [format, setFormat] = useState<'excel' | 'csv' | 'json'>('excel');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  
  // Data selection options
  const [includeGoals, setIncludeGoals] = useState(true);
  const [includeIncome, setIncludeIncome] = useState(true);
  const [includeExpenses, setIncludeExpenses] = useState(true);
  const [includeBudgets, setIncludeBudgets] = useState(true);
  const [includeInvoices, setIncludeInvoices] = useState(true);
  const [includeProjects, setIncludeProjects] = useState(true);
  const [includeReports, setIncludeReports] = useState(false);

  const handleExport = async () => {
    setLoading(true);
    try {
      console.log('Starting export with format:', format);
      await exportAdvancedData({
        format: format || 'json',
        include_goals: includeGoals,
        include_income: includeIncome,
        include_expenses: includeExpenses,
        include_budgets: includeBudgets,
        include_invoices: includeInvoices,
        include_projects: includeProjects,
        include_reports: includeReports,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      });
    } catch (error: any) {
      console.error('Export error:', error);
      const errorMessage = error?.message || error?.response?.data?.error || error?.response?.data?.detail || (t('data.export_error') || 'Failed to export data');
      alert(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <Loading />;
  }

  return (
    <ErrorBoundary>
      <div className="container mx-auto px-4 py-8 max-w-4xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            {t('data.export_title') || 'Export Data'}
          </h1>
          <p className="text-gray-600">
            {t('data.export_subtitle') || 'Export your financial data in various formats'}
          </p>
        </div>

        <div className="bg-white rounded-xl shadow-lg p-6 space-y-6">
          {/* Format Selection */}
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-3">
              {t('data.export_format') || 'Export Format'} <span className="text-red-500">*</span>
            </label>
            <div className="grid grid-cols-3 gap-4">
              <button
                type="button"
                onClick={() => setFormat('excel')}
                className={`px-4 py-3 rounded-xl border-2 transition-all ${
                  format === 'excel'
                    ? 'border-indigo-500 bg-indigo-50 text-indigo-700'
                    : 'border-gray-300 hover:border-gray-400'
                }`}
              >
                Excel (.xlsx)
              </button>
              <button
                type="button"
                onClick={() => setFormat('csv')}
                className={`px-4 py-3 rounded-xl border-2 transition-all ${
                  format === 'csv'
                    ? 'border-indigo-500 bg-indigo-50 text-indigo-700'
                    : 'border-gray-300 hover:border-gray-400'
                }`}
              >
                CSV (.zip)
              </button>
              <button
                type="button"
                onClick={() => setFormat('json')}
                className={`px-4 py-3 rounded-xl border-2 transition-all ${
                  format === 'json'
                    ? 'border-indigo-500 bg-indigo-50 text-indigo-700'
                    : 'border-gray-300 hover:border-gray-400'
                }`}
              >
                JSON
              </button>
            </div>
          </div>

          {/* Date Range */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">
                {t('common.start_date') || 'Start Date'} (Optional)
              </label>
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">
                {t('common.end_date') || 'End Date'} (Optional)
              </label>
              <input
                type="date"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                className="w-full rounded-xl border-2 border-gray-300 px-4 py-3 transition-all focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>

          {/* Data Selection */}
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-3">
              {t('data.select_data') || 'Select Data to Export'}
            </label>
            <div className="space-y-3">
              <label className="flex items-center space-x-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeGoals}
                  onChange={(e) => setIncludeGoals(e.target.checked)}
                  className="w-5 h-5 text-indigo-600 rounded focus:ring-indigo-500"
                />
                <span className="text-gray-700">{t('nav.goals') || 'Goals'}</span>
              </label>
              <label className="flex items-center space-x-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeIncome}
                  onChange={(e) => setIncludeIncome(e.target.checked)}
                  className="w-5 h-5 text-indigo-600 rounded focus:ring-indigo-500"
                />
                <span className="text-gray-700">{t('nav.income') || 'Income'}</span>
              </label>
              <label className="flex items-center space-x-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeExpenses}
                  onChange={(e) => setIncludeExpenses(e.target.checked)}
                  className="w-5 h-5 text-indigo-600 rounded focus:ring-indigo-500"
                />
                <span className="text-gray-700">{t('nav.expenses') || 'Expenses'}</span>
              </label>
              <label className="flex items-center space-x-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeBudgets}
                  onChange={(e) => setIncludeBudgets(e.target.checked)}
                  className="w-5 h-5 text-indigo-600 rounded focus:ring-indigo-500"
                />
                <span className="text-gray-700">{t('nav.budget') || 'Budgets'}</span>
              </label>
              <label className="flex items-center space-x-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeInvoices}
                  onChange={(e) => setIncludeInvoices(e.target.checked)}
                  className="w-5 h-5 text-indigo-600 rounded focus:ring-indigo-500"
                />
                <span className="text-gray-700">{t('nav.invoices') || 'Invoices'}</span>
              </label>
              <label className="flex items-center space-x-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeProjects}
                  onChange={(e) => setIncludeProjects(e.target.checked)}
                  className="w-5 h-5 text-indigo-600 rounded focus:ring-indigo-500"
                />
                <span className="text-gray-700">{t('data.projects') || 'Projects'}</span>
              </label>
              <label className="flex items-center space-x-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeReports}
                  onChange={(e) => setIncludeReports(e.target.checked)}
                  className="w-5 h-5 text-indigo-600 rounded focus:ring-indigo-500"
                />
                <span className="text-gray-700">{t('nav.reports') || 'Reports'}</span>
              </label>
            </div>
          </div>

          {/* Export Button */}
          <div className="pt-4 border-t border-gray-200">
            <button
              onClick={handleExport}
              disabled={loading || (!includeGoals && !includeIncome && !includeExpenses && !includeBudgets && !includeInvoices && !includeProjects && !includeReports)}
              className="w-full rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? (t('data.exporting') || 'Exporting...') : (t('data.export_button') || 'Export Data')}
            </button>
          </div>
        </div>
      </div>
    </ErrorBoundary>
  );
}

