import Link from 'next/link';
import { formatAmount } from '@/lib/format';
import { formatDate } from '@/lib/format';
import AmountDisplay from './AmountDisplay';
import { memo } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';

interface ReportCardProps {
  report: {
    id: number;
    title: string;
    period_start: string;
    period_end: string;
    total_income: number;
    total_expense: number;
    net_balance: number;
    generated_at: string;
    currency?: string;
    base_currency?: string;
  };
}

function ReportCard({ report }: ReportCardProps) {
  const { t } = useLanguage();
  const currency = report.base_currency || report.currency || 'USD';
  
  return (
    <Link href={`/reports/${report.id}`}>
      <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow hover:shadow-lg transition-all cursor-pointer transform hover:scale-[1.02]">
        <h3 className="text-xl font-semibold mb-2 text-gray-900 dark:text-white">{report.title}</h3>
        <p className="text-gray-600 dark:text-gray-400 mb-4 text-sm">
          {formatDate(report.period_start)} - {formatDate(report.period_end)}
        </p>
        <div className="space-y-2 mb-4">
          <div className="flex justify-between items-center amount-container">
            <span className="text-gray-600 dark:text-gray-400">{t('analytics.income_label')}</span>
            <div className="min-w-0 flex-1 text-right">
              <AmountDisplay
                amount={report.total_income}
                currency={currency}
                size="md"
                threshold={currency === 'IQD' ? 1000 : 1000000}
                className="text-green-600 dark:text-green-400"
              />
            </div>
          </div>
          <div className="flex justify-between items-center amount-container">
            <span className="text-gray-600 dark:text-gray-400">{t('analytics.expense_label')}</span>
            <div className="min-w-0 flex-1 text-right">
              <AmountDisplay
                amount={report.total_expense}
                currency={currency}
                size="md"
                threshold={currency === 'IQD' ? 1000 : 1000000}
                className="text-red-600 dark:text-red-400"
              />
            </div>
          </div>
          <div className="flex justify-between items-center amount-container border-t dark:border-gray-700 pt-2">
            <span className="font-semibold text-gray-900 dark:text-white">{t('reports.net_balance')}:</span>
            <div className="min-w-0 flex-1 text-right">
              <AmountDisplay
                amount={report.net_balance}
                currency={currency}
                size="md"
                threshold={currency === 'IQD' ? 1000 : 1000000}
                className={report.net_balance >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}
              />
            </div>
          </div>
        </div>
        <div className="text-xs text-gray-500 dark:text-gray-400">
          {t('reports.generated_at')}: {formatDate(report.generated_at)}
        </div>
      </div>
    </Link>
  );
}

export default memo(ReportCard);

