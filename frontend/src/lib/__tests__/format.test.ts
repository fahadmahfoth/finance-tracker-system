import { describe, it, expect } from 'vitest';
import {
  parseNumber,
  formatAmount,
  formatDate,
  groupByCurrency,
} from '../format';

describe('parseNumber', () => {
  it('parses plain numbers and strings', () => {
    expect(parseNumber(1234.56)).toBe(1234.56);
    expect(parseNumber('1234.56')).toBe(1234.56);
    expect(parseNumber('0')).toBe(0);
  });

  it('handles thousands separators (regression: parseFloat gave 1)', () => {
    expect(parseNumber('1,234.56')).toBe(1234.56);
    expect(parseNumber('1,234')).toBe(1234);
    expect(parseNumber('1,234,567')).toBe(1234567);
  });

  it('strips currency symbols (regression: parseFloat gave NaN)', () => {
    expect(parseNumber('$100')).toBe(100);
    expect(parseNumber('€1,000.50')).toBe(1000.5);
  });

  it('treats a lone comma with 1-2 trailing digits as a decimal', () => {
    expect(parseNumber('1,5')).toBe(1.5);
    expect(parseNumber('10,50')).toBe(10.5);
  });

  it('handles European format (dot thousands, comma decimal)', () => {
    expect(parseNumber('1.234,56')).toBe(1234.56);
  });

  it('handles negatives and parentheses', () => {
    expect(parseNumber('-5')).toBe(-5);
    expect(parseNumber('(100)')).toBe(-100);
  });

  it('returns null for non-numeric / empty input', () => {
    expect(parseNumber('')).toBeNull();
    expect(parseNumber('abc')).toBeNull();
    expect(parseNumber(null)).toBeNull();
    expect(parseNumber(undefined)).toBeNull();
  });
});

describe('formatAmount per-currency decimals', () => {
  it('renders IQD with 0 decimals', () => {
    const out = formatAmount(1500, { currency: 'IQD' });
    expect(out).not.toMatch(/\.\d/); // no fractional part
    expect(out).toMatch(/1,?500/);
  });

  it('renders USD with 2 decimals', () => {
    const out = formatAmount(1500, { currency: 'USD' });
    expect(out).toContain('1,500.00');
  });

  it('respects explicit fraction-digit overrides', () => {
    const out = formatAmount(1500, { currency: 'IQD', minimumFractionDigits: 2, maximumFractionDigits: 2 });
    expect(out).toMatch(/1,?500\.00/);
  });
});

describe('formatDate off-by-one', () => {
  it('formats a bare calendar date without timezone shift', () => {
    // Regardless of the runtime timezone, the calendar date is preserved.
    expect(formatDate('2024-03-15', { dateFormat: 'YYYY-MM-DD' })).toBe('2024-03-15');
    expect(formatDate('2024-01-01', { dateFormat: 'DD/MM/YYYY' })).toBe('01/01/2024');
    expect(formatDate('2024-01-01', { dateFormat: 'MM/DD/YYYY' })).toBe('01/01/2024');
  });
});

describe('groupByCurrency', () => {
  const rows = [
    { amount: 100, currency: 'USD' },
    { amount: 50, currency: 'USD' },
    { amount: 1000000, currency: 'IQD' },
  ];

  it('buckets per currency and never mixes them', () => {
    const result = groupByCurrency(rows, 'amount', { preferredCurrency: 'USD' });
    expect(result.hasMultipleCurrencies).toBe(true);
    expect(result.preferred.currency).toBe('USD');
    expect(result.preferred.total).toBe(150);
    expect(result.preferred.count).toBe(2);
    const iqd = result.buckets.find((b) => b.currency === 'IQD');
    expect(iqd?.total).toBe(1000000);
  });

  it('reports a single currency correctly', () => {
    const result = groupByCurrency(
      [{ amount: 10, currency: 'USD' }],
      'amount',
      { preferredCurrency: 'USD' }
    );
    expect(result.hasMultipleCurrencies).toBe(false);
    expect(result.currencies).toEqual(['USD']);
  });

  it('zeroes the preferred bucket when that currency is absent', () => {
    const result = groupByCurrency(
      [{ amount: 5, currency: 'EUR' }],
      'amount',
      { preferredCurrency: 'USD' }
    );
    expect(result.preferred.total).toBe(0);
    expect(result.preferred.count).toBe(0);
  });

  it('handles an empty list', () => {
    const result = groupByCurrency([], 'amount', { preferredCurrency: 'USD' });
    expect(result.buckets).toEqual([]);
    expect(result.hasMultipleCurrencies).toBe(false);
  });
});
