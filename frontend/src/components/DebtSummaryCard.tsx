'use client';

import { formatAmount } from '@/lib/format';
import AmountDisplay from './AmountDisplay';
import { memo } from 'react';

interface DebtSummaryCardProps {
  title: string;
  value: number | string;
  currency?: string;
  subtitle?: string;
  icon?: React.ReactNode;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  className?: string;
}

function DebtSummaryCard({ 
  title, 
  value, 
  currency = 'USD', 
  subtitle, 
  icon,
  trend,
  trendValue,
  className = ''
}: DebtSummaryCardProps) {
  const numValue = typeof value === 'string' ? parseFloat(value) : value;
  
  const trendColors = {
    up: 'text-red-600 dark:text-red-400',
    down: 'text-green-600 dark:text-green-400',
    neutral: 'text-gray-600 dark:text-gray-400',
  };

  return (
    <div className={`bg-white dark:bg-gray-800 p-6 rounded-lg shadow ${className}`}>
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm font-medium text-gray-600 dark:text-gray-400">{title}</h3>
        {icon && <div className="text-gray-400">{icon}</div>}
      </div>
      <div className="mt-2 amount-container">
        <AmountDisplay
          amount={numValue}
          currency={currency}
          size="xl"
          threshold={currency === 'IQD' ? 1000 : 1000000}
          className="text-gray-900 dark:text-white"
        />
        {subtitle && (
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">{subtitle}</p>
        )}
        {trend && trendValue && (
          <p className={`text-sm mt-1 ${trendColors[trend]}`}>
            {trend === 'up' ? '↑' : trend === 'down' ? '↓' : ''} {trendValue}
          </p>
        )}
      </div>
    </div>
  );
}

export default memo(DebtSummaryCard);

