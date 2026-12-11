'use client';

import { formatAmount, formatCompactAmount } from '@/lib/format';
import Tooltip from './Tooltip';

interface AmountDisplayProps {
  amount: number | string | null;
  currency?: string;
  compact?: boolean;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  showTooltip?: boolean;
  className?: string;
  threshold?: number;
}

const sizeClasses = {
  sm: 'text-sm',
  md: 'text-base',
  lg: 'text-xl sm:text-2xl lg:text-3xl',
  xl: 'text-2xl sm:text-3xl lg:text-4xl',
};

export default function AmountDisplay({
  amount,
  currency = 'USD',
  compact,
  size = 'lg',
  showTooltip = true,
  className = '',
  threshold,
}: AmountDisplayProps) {
  if (amount === null) {
    return <span className={`${sizeClasses[size]} font-bold ${className}`}>—</span>;
  }
  const result = compact === undefined
    ? formatCompactAmount(amount, currency, threshold)
    : {
      formatted: formatAmount(amount, { currency, compact }),
      fullText: formatAmount(amount, { currency }),
      isCompact: compact,
    };
  
  const displayText = result.formatted;
  const fullText = result.fullText;
  const isCompact = result.isCompact;

  const sizeClass = sizeClasses[size];
  const baseClasses = `${sizeClass} font-bold break-words overflow-hidden ${className}`;

  // إذا كان compact و showTooltip مفعّل، اعرض tooltip
  if (isCompact && showTooltip && fullText !== displayText) {
    return (
      <Tooltip content={fullText} position="top">
        <span className={`${baseClasses} cursor-help amount-compact`} title={fullText}>
          {displayText}
        </span>
      </Tooltip>
    );
  }

  return (
    <span className={baseClasses} title={showTooltip ? fullText : undefined}>
      {displayText}
    </span>
  );
}

