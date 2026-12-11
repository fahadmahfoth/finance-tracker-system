'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { reportsAPI } from '@/lib/api';
import { exportReportToPDF, exportReportToCSV } from '@/lib/export';
import { formatAmount } from '@/lib/format';

export default function ReportDetailPage() {
  const router = useRouter();
  const params = useParams();
  const reportId = params.id as string;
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
      setReport(response.data.report);
      setAnalysis(response.data.analysis);
    } catch (error) {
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
    return <div className="flex items-center justify-center min-h-screen">Loading...</div>;
  }

  if (!report) {
    return <div className="flex items-center justify-center min-h-screen">Report not found</div>;
  }

  const currency = report.base_currency || report.currency || analysis?.summary?.base_currency || 'USD';

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-3xl font-bold">{report.title}</h1>
        <div className="flex gap-2">
          <button
            onClick={handleExportPDF}
            className="bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700"
          >
            Export PDF
          </button>
          <button
            onClick={handleExportCSV}
            className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700"
          >
            Export CSV
          </button>
        </div>
      </div>

      {/* Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-gray-600 mb-2">Total Income</h3>
          <p className="text-2xl font-bold text-green-600">
            {formatAmount(report.total_income, currency)}
          </p>
        </div>
        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-gray-600 mb-2">Total Expense</h3>
          <p className="text-2xl font-bold text-red-600">
            {formatAmount(report.total_expense, currency)}
          </p>
        </div>
        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-gray-600 mb-2">Net Balance</h3>
          <p className={`text-2xl font-bold ${report.net_balance >= 0 ? 'text-green-600' : 'text-red-600'}`}>
            {formatAmount(report.net_balance, currency)}
          </p>
        </div>
      </div>

      {/* Analysis */}
      {analysis && (
        <div className="bg-white p-6 rounded-lg shadow mb-8">
          <h2 className="text-2xl font-bold mb-4">Analysis</h2>
          <div className="space-y-4">
            {analysis.top_expense_category && (
              <div>
                <h3 className="font-semibold">Top Expense Category</h3>
                <p>{analysis.top_expense_category.name}: {formatAmount(analysis.top_expense_category.total, currency)}</p>
              </div>
            )}
            {analysis.top_income_source && (
              <div>
                <h3 className="font-semibold">Top Income Source</h3>
                <p>{analysis.top_income_source.name}: {formatAmount(analysis.top_income_source.total, currency)}</p>
              </div>
            )}
            {analysis.goal_progress && Object.keys(analysis.goal_progress).length > 0 && (
              <div>
                <h3 className="font-semibold mb-2">Goal Progress</h3>
                {Object.values(analysis.goal_progress).map((goal: any, index: number) => (
                  <div key={index} className="mb-2">
                    <div className="flex justify-between mb-1">
                      <span>{goal.title}</span>
                      <span>{goal.progress.toFixed(1)}%</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-blue-600 h-2 rounded-full"
                        style={{ width: `${goal.progress}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

