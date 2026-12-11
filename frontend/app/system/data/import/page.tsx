'use client';

import { useState } from 'react';
import { dataAPI } from '@/lib/api';
import { useLanguage } from '@/contexts/LanguageContext';
import Loading from '@/components/Loading';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import FileUpload from '@/components/FileUpload';
import BankStatementImport from '@/components/BankStatementImport';
import { Icon } from '@/components/Icon';

export default function DataImportPage() {
  const { t } = useLanguage();
  const [tab, setTab] = useState<'backup' | 'bank'>('bank');
  const [loading, setLoading] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [mergeStrategy, setMergeStrategy] = useState<'smart' | 'replace' | 'add'>('smart');
  const [importResult, setImportResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileSelect = (file: File) => {
    setSelectedFile(file);
    setError(null);
    setImportResult(null);
  };

  const handleImport = async () => {
    if (!selectedFile) {
      setError(t('data.no_file_selected') || 'Please select a file first');
      return;
    }

    setLoading(true);
    setError(null);
    setImportResult(null);

    try {
      const response = await dataAPI.importData(selectedFile, mergeStrategy);
      setImportResult(response.data);
    } catch (err: any) {
      console.error('Import error:', err);
      setError(err.response?.data?.error || err.message || (t('data.import_error') || 'Failed to import data'));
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
            {t('data.import_title') || 'Import Data'}
          </h1>
          <p className="text-gray-600">
            {t('data.import_subtitle') || 'Import your financial data from Excel, CSV, or JSON files'}
          </p>
        </div>

        {/* Tabs */}
        <div className="mb-6 inline-flex rounded-xl border border-gray-200 bg-white p-1 shadow-sm">
          <button
            onClick={() => setTab('bank')}
            className={`rounded-lg px-4 py-2 text-sm font-semibold transition ${
              tab === 'bank' ? 'bg-indigo-600 text-white shadow' : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            <span className="inline-flex items-center gap-1.5"><Icon name="bank" className="h-4 w-4" /> Bank statement (CSV)</span>
          </button>
          <button
            onClick={() => setTab('backup')}
            className={`rounded-lg px-4 py-2 text-sm font-semibold transition ${
              tab === 'backup' ? 'bg-indigo-600 text-white shadow' : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            <span className="inline-flex items-center gap-1.5"><Icon name="refresh" className="h-4 w-4" /> App backup (Excel/CSV/JSON)</span>
          </button>
        </div>

        {tab === 'bank' && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <BankStatementImport />
          </div>
        )}

        {tab === 'backup' && (
        <div className="bg-white rounded-xl shadow-lg p-6 space-y-6">
          {/* File Upload */}
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-3">
              {t('data.select_file') || 'Select File'} <span className="text-red-500">*</span>
            </label>
            <FileUpload
              onFileSelect={handleFileSelect}
              acceptedTypes={['.xlsx', '.xls', '.csv', '.json']}
              maxSize={10}
            />
            {selectedFile && (
              <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg">
                <p className="text-sm text-green-700">
                  <span className="font-semibold">{t('data.selected_file') || 'Selected:'}</span> {selectedFile.name}
                  <span className="ml-2 text-gray-500">
                    ({(selectedFile.size / (1024 * 1024)).toFixed(2)} MB)
                  </span>
                </p>
              </div>
            )}
          </div>

          {/* Merge Strategy */}
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-3">
              {t('data.merge_strategy') || 'Merge Strategy'} <span className="text-red-500">*</span>
            </label>
            <div className="space-y-3">
              <label className="flex items-start space-x-3 cursor-pointer">
                <input
                  type="radio"
                  name="mergeStrategy"
                  value="smart"
                  checked={mergeStrategy === 'smart'}
                  onChange={(e) => setMergeStrategy(e.target.value as any)}
                  className="mt-1 w-5 h-5 text-indigo-600 focus:ring-indigo-500"
                />
                <div>
                  <span className="font-semibold text-gray-700">
                    {t('data.merge_smart') || 'Smart Merge (Recommended)'}
                  </span>
                  <p className="text-sm text-gray-500">
                    {t('data.merge_smart_desc') || 'Update existing records and add new ones based on unique identifiers'}
                  </p>
                </div>
              </label>
              <label className="flex items-start space-x-3 cursor-pointer">
                <input
                  type="radio"
                  name="mergeStrategy"
                  value="replace"
                  checked={mergeStrategy === 'replace'}
                  onChange={(e) => setMergeStrategy(e.target.value as any)}
                  className="mt-1 w-5 h-5 text-indigo-600 focus:ring-indigo-500"
                />
                <div>
                  <span className="font-semibold text-gray-700">
                    {t('data.merge_replace') || 'Replace Existing'}
                  </span>
                  <p className="text-sm text-gray-500">
                    {t('data.merge_replace_desc') || 'Update existing records only, skip new ones'}
                  </p>
                </div>
              </label>
              <label className="flex items-start space-x-3 cursor-pointer">
                <input
                  type="radio"
                  name="mergeStrategy"
                  value="add"
                  checked={mergeStrategy === 'add'}
                  onChange={(e) => setMergeStrategy(e.target.value as any)}
                  className="mt-1 w-5 h-5 text-indigo-600 focus:ring-indigo-500"
                />
                <div>
                  <span className="font-semibold text-gray-700">
                    {t('data.merge_add') || 'Add Only'}
                  </span>
                  <p className="text-sm text-gray-500">
                    {t('data.merge_add_desc') || 'Add new records only, skip existing ones'}
                  </p>
                </div>
              </label>
            </div>
          </div>

          {/* Import Button */}
          <div className="pt-4 border-t border-gray-200">
            <button
              onClick={handleImport}
              disabled={!selectedFile || loading}
              className="w-full rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? (t('data.importing') || 'Importing...') : (t('data.import_button') || 'Import Data')}
            </button>
          </div>

          {/* Error Message */}
          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-700 font-semibold">{t('data.error') || 'Error'}</p>
              <p className="text-red-600 text-sm mt-1">{error}</p>
            </div>
          )}

          {/* Import Results */}
          {importResult && (
            <div className="p-4 bg-green-50 border border-green-200 rounded-lg space-y-3">
              <p className="text-green-700 font-semibold">
                {t('data.import_success') || 'Import Completed Successfully!'}
              </p>
              {importResult.summary && (
                <div className="space-y-2 text-sm">
                  <p className="text-gray-700">
                    <span className="font-semibold">{t('data.added') || 'Added:'}</span>{' '}
                    {importResult.summary.total_added || 0} {t('data.records') || 'records'}
                  </p>
                  <p className="text-gray-700">
                    <span className="font-semibold">{t('data.updated') || 'Updated:'}</span>{' '}
                    {importResult.summary.total_updated || 0} {t('data.records') || 'records'}
                  </p>
                  {importResult.summary.total_errors > 0 && (
                    <p className="text-orange-700">
                      <span className="font-semibold">{t('data.errors') || 'Errors:'}</span>{' '}
                      {importResult.summary.total_errors} {t('data.issues') || 'issues'}
                    </p>
                  )}
                </div>
              )}
              {importResult.results?.errors && importResult.results.errors.length > 0 && (
                <div className="mt-4">
                  <p className="text-sm font-semibold text-orange-700 mb-2">
                    {t('data.error_details') || 'Error Details:'}
                  </p>
                  <div className="max-h-40 overflow-y-auto space-y-1">
                    {importResult.results.errors.map((err: string, idx: number) => (
                      <p key={idx} className="text-xs text-orange-600">{err}</p>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
        )}
      </div>
    </ErrorBoundary>
  );
}

