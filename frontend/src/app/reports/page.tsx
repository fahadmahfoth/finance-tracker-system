'use client';

import { useEffect, useState, useMemo } from 'react';
import { useRouter } from 'next/navigation';
import { reportsAPI } from '@/lib/api';
import ReportCard from '@/components/ReportCard';
import FilterBar from '@/components/FilterBar';
import Loading, { SkeletonCard } from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { useToast } from '@/components/Toast';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { validateDateRange } from '@/lib/validation';

export default function ReportsPage() {
  const router = useRouter();
  const { showToast } = useToast();
  const [reports, setReports] = useState<any[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});
  
  // Filter states
  const [baseCurrencyFilter, setBaseCurrencyFilter] = useState('');
  const [periodAfter, setPeriodAfter] = useState('');
  const [periodBefore, setPeriodBefore] = useState('');

  const { execute: loadReports, loading } = useApi({ showErrorToast: true });
  const { execute: generateReport, loading: generating } = useApi({ 
    showErrorToast: true, 
    showSuccessToast: true, 
    successMessage: 'Report generated successfully!' 
  });

  useEffect(() => {
    loadReportsData();
  }, [baseCurrencyFilter, periodAfter, periodBefore]);

  const loadReportsData = async () => {
    const params: any = {};
    if (baseCurrencyFilter) params.base_currency = baseCurrencyFilter;
    if (periodAfter) params.period_after = periodAfter;
    if (periodBefore) params.period_before = periodBefore;

    try {
      const data = await loadReports(() => reportsAPI.list(params));
      if (data) {
        setReports(Array.isArray(data) ? data : []);
      }
    } catch (error) {
      console.error('Error loading reports:', error);
    }
  };

  const handleGenerate = async () => {
    const dateError = validateDateRange(fromDate, toDate);
    if (dateError) {
      setFormErrors({ [dateError.field]: dateError.message });
      return;
    }
    
    if (!fromDate || !toDate) {
      setFormErrors({ dateRange: 'Please select both start and end dates' });
      return;
    }
    
    setFormErrors({});
    
    try {
      await generateReport(() => reportsAPI.generate(fromDate, toDate));
      setShowModal(false);
      setFromDate('');
      setToDate('');
      loadReportsData();
    } catch (error: any) {
      console.error('Error generating report:', error);
    }
  };

  const resetFilters = () => {
    setBaseCurrencyFilter('');
    setPeriodAfter('');
    setPeriodBefore('');
  };

  const filteredReports = useMemo(() => {
    return reports;
  }, [reports]);

  if (loading && reports.length === 0) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-8">Reports</h1>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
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
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold">Reports</h1>
          <button
            onClick={() => setShowModal(true)}
            className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition-colors shadow-md hover:shadow-lg"
          >
            + Generate Report
          </button>
        </div>

        <FilterBar
          filters={{
            select: [
              {
                name: 'currency',
                label: 'Currency',
                options: [
                  { value: '', label: 'All' },
                  { value: 'USD', label: 'USD' },
                  { value: 'EUR', label: 'EUR' },
                  { value: 'SAR', label: 'SAR' },
                  { value: 'AED', label: 'AED' },
                  { value: 'EGP', label: 'EGP' },
                  { value: 'IQD', label: 'IQD' },
                ],
                value: baseCurrencyFilter,
                onChange: setBaseCurrencyFilter,
              },
            ],
            dateRange: {
              startDate: periodAfter,
              endDate: periodBefore,
              onStartDateChange: setPeriodAfter,
              onEndDateChange: setPeriodBefore,
            },
          }}
          onReset={resetFilters}
        />

        {filteredReports.length === 0 ? (
          <div className="text-center py-12 bg-white rounded-lg shadow">
            <p className="text-gray-500 mb-4 text-lg">
              {reports.length === 0 ? 'No reports yet' : 'No reports match your filters'}
            </p>
            {reports.length === 0 && (
              <button
                onClick={() => setShowModal(true)}
                className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition-colors"
              >
                Generate Your First Report
              </button>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredReports.map((report: any) => (
              <div
                key={report.id}
                onClick={() => router.push(`/reports/${report.id}`)}
                className="cursor-pointer transform hover:scale-105 transition-transform"
              >
                <ReportCard report={report} />
              </div>
            ))}
          </div>
        )}

        {showModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
            <div className="bg-white p-6 rounded-lg w-full max-w-md shadow-xl">
              <h2 className="text-2xl font-bold mb-4">Generate Report</h2>
              <div className="space-y-4">
                <div>
                  <label className="block mb-2 font-medium">From Date *</label>
                  <input
                    type="date"
                    value={fromDate}
                    onChange={(e) => {
                      setFromDate(e.target.value);
                      if (formErrors.dateRange) setFormErrors({ ...formErrors, dateRange: '' });
                    }}
                    className={`w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 ${
                      formErrors.dateRange ? 'border-red-500 focus:ring-red-500' : 'focus:ring-blue-500'
                    }`}
                    required
                  />
                </div>
                <div>
                  <label className="block mb-2 font-medium">To Date *</label>
                  <input
                    type="date"
                    value={toDate}
                    onChange={(e) => {
                      setToDate(e.target.value);
                      if (formErrors.dateRange) setFormErrors({ ...formErrors, dateRange: '' });
                    }}
                    className={`w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 ${
                      formErrors.dateRange ? 'border-red-500 focus:ring-red-500' : 'focus:ring-blue-500'
                    }`}
                    required
                  />
                  {formErrors.dateRange && (
                    <p className="text-red-500 text-sm mt-1">{formErrors.dateRange}</p>
                  )}
                </div>
                <div className="flex gap-2 pt-4">
                  <button
                    onClick={handleGenerate}
                    disabled={generating}
                    className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    {generating ? 'Generating...' : 'Generate'}
                  </button>
                  <button
                    onClick={() => {
                      setShowModal(false);
                      setFromDate('');
                      setToDate('');
                      setFormErrors({});
                    }}
                    className="flex-1 bg-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-400 transition-colors"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </ErrorBoundary>
  );
}
