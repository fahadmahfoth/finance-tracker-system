'use client';

import { useMemo, useState } from 'react';
import { dataAPI } from '@/lib/api';
import { usePreferences } from '@/contexts/PreferencesContext';
import { CURRENCIES } from '@/lib/currencies';

type SignRule = 'negative_expense' | 'positive_expense' | 'all_expense' | 'all_income';

interface PreviewData {
  headers: string[];
  rows: Record<string, string>[];
  delimiter: string;
}

// Heuristic: pick the first header whose name matches any pattern.
function guessColumn(headers: string[], patterns: RegExp[]): string {
  for (const p of patterns) {
    const hit = headers.find((h) => p.test(h));
    if (hit) return hit;
  }
  return '';
}

export default function BankStatementImport() {
  const { preferences } = usePreferences();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<PreviewData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);

  // Mapping state
  const [dateCol, setDateCol] = useState('');
  const [amountCol, setAmountCol] = useState('');
  const [descCol, setDescCol] = useState('');
  const [signRule, setSignRule] = useState<SignRule>('negative_expense');
  const [currency, setCurrency] = useState(preferences.currency || 'USD');
  const [expenseCategory, setExpenseCategory] = useState('Imported');
  const [incomeSource, setIncomeSource] = useState('Imported');
  const [skipDuplicates, setSkipDuplicates] = useState(true);

  const handleFile = async (f: File | null) => {
    setFile(f);
    setPreview(null);
    setResult(null);
    setError(null);
    if (!f) return;
    if (!f.name.toLowerCase().endsWith('.csv')) {
      setError('Please choose a .csv file.');
      return;
    }
    setLoading(true);
    try {
      const res = await dataAPI.previewBankStatement(f);
      const data: PreviewData = res.data;
      setPreview(data);
      // Auto-guess the column mapping.
      setDateCol(guessColumn(data.headers, [/date/i, /time/i]));
      setAmountCol(
        guessColumn(data.headers, [/^amount$/i, /amount/i, /debit|credit/i, /value/i])
      );
      setDescCol(
        guessColumn(data.headers, [/desc/i, /detail/i, /memo|narrat/i, /payee|name|merchant/i])
      );
    } catch (err: any) {
      setError(err.response?.data?.error || err.message || 'Could not read the CSV.');
    } finally {
      setLoading(false);
    }
  };

  const handleImport = async () => {
    if (!file || !dateCol || !amountCol) {
      setError('Pick the Date and Amount columns first.');
      return;
    }
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await dataAPI.importBankStatement(file, {
        date_column: dateCol,
        amount_column: amountCol,
        description_column: descCol || undefined,
        sign_rule: signRule,
        currency,
        expense_category: expenseCategory || undefined,
        income_source: incomeSource || undefined,
        skip_duplicates: skipDuplicates,
      });
      setResult(res.data.summary);
    } catch (err: any) {
      setError(err.response?.data?.error || err.message || 'Import failed.');
    } finally {
      setLoading(false);
    }
  };

  const previewColumns = useMemo(() => preview?.headers ?? [], [preview]);
  const selectClass =
    'w-full rounded-lg border-2 border-gray-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none';

  return (
    <div className="space-y-6">
      {/* Step 1: choose file */}
      <div>
        <label className="mb-2 block text-sm font-semibold text-gray-700">
          Bank statement CSV <span className="text-red-500">*</span>
        </label>
        <input
          type="file"
          accept=".csv"
          onChange={(e) => handleFile(e.target.files?.[0] ?? null)}
          className="block w-full text-sm text-gray-600 file:mr-4 file:rounded-lg file:border-0 file:bg-indigo-600 file:px-4 file:py-2 file:font-semibold file:text-white hover:file:bg-indigo-700"
        />
        <p className="mt-2 text-xs text-gray-500">
          Export a CSV from your bank, then map its columns below. Rows are added as income or
          expense entries; nothing is overwritten.
        </p>
      </div>

      {loading && !preview && <p className="text-sm text-gray-500">Reading file…</p>}

      {preview && (
        <>
          {/* Step 2: map columns */}
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-gray-600">Date column *</label>
              <select className={selectClass} value={dateCol} onChange={(e) => setDateCol(e.target.value)}>
                <option value="">—</option>
                {previewColumns.map((h) => <option key={h} value={h}>{h}</option>)}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-gray-600">Amount column *</label>
              <select className={selectClass} value={amountCol} onChange={(e) => setAmountCol(e.target.value)}>
                <option value="">—</option>
                {previewColumns.map((h) => <option key={h} value={h}>{h}</option>)}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-gray-600">Description column</label>
              <select className={selectClass} value={descCol} onChange={(e) => setDescCol(e.target.value)}>
                <option value="">— (none)</option>
                {previewColumns.map((h) => <option key={h} value={h}>{h}</option>)}
              </select>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-gray-600">Income vs. expense</label>
              <select className={selectClass} value={signRule} onChange={(e) => setSignRule(e.target.value as SignRule)}>
                <option value="negative_expense">Negative = expense, positive = income</option>
                <option value="positive_expense">Positive = expense, negative = income</option>
                <option value="all_expense">Every row is an expense</option>
                <option value="all_income">Every row is income</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-gray-600">Currency</label>
              <select className={selectClass} value={currency} onChange={(e) => setCurrency(e.target.value)}>
                {CURRENCIES.map((c) => <option key={c.code} value={c.code}>{c.name}</option>)}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-gray-600">File expenses under (category)</label>
              <input className={selectClass} value={expenseCategory} onChange={(e) => setExpenseCategory(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-gray-600">File income under (source)</label>
              <input className={selectClass} value={incomeSource} onChange={(e) => setIncomeSource(e.target.value)} />
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm text-gray-600">
            <input type="checkbox" checked={skipDuplicates} onChange={(e) => setSkipDuplicates(e.target.checked)} className="h-4 w-4" />
            Skip rows that already exist (same date, amount &amp; description)
          </label>

          {/* Preview table */}
          <div>
            <p className="mb-2 text-xs font-semibold text-gray-600">Preview (first {preview.rows.length} rows)</p>
            <div className="overflow-x-auto rounded-lg border border-gray-200">
              <table className="min-w-full text-left text-xs">
                <thead className="bg-gray-50 text-gray-600">
                  <tr>
                    {previewColumns.map((h) => (
                      <th key={h} className={`px-3 py-2 font-semibold ${h === dateCol || h === amountCol ? 'text-indigo-600' : ''}`}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {preview.rows.map((row, i) => (
                    <tr key={i} className="text-gray-700">
                      {previewColumns.map((h) => <td key={h} className="whitespace-nowrap px-3 py-1.5">{row[h]}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <button
            onClick={handleImport}
            disabled={loading || !dateCol || !amountCol}
            className="w-full rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-lg transition hover:-translate-y-0.5 hover:shadow-xl disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? 'Importing…' : 'Import transactions'}
          </button>
        </>
      )}

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-600">{error}</div>
      )}

      {result && (
        <div className="space-y-1 rounded-lg border border-green-200 bg-green-50 p-4 text-sm">
          <p className="font-semibold text-green-700">Import complete</p>
          <p className="text-gray-700">Income added: <b>{result.income_added}</b></p>
          <p className="text-gray-700">Expenses added: <b>{result.expense_added}</b></p>
          <p className="text-gray-700">Duplicates skipped: <b>{result.skipped_duplicates}</b></p>
          {result.skipped_invalid > 0 && (
            <p className="text-orange-700">Rows skipped (bad date/amount): <b>{result.skipped_invalid}</b></p>
          )}
          {result.errors?.length > 0 && (
            <div className="mt-2 max-h-40 overflow-y-auto">
              {result.errors.map((e: string, i: number) => (
                <p key={i} className="text-xs text-orange-600">{e}</p>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
