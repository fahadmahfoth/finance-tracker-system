/**
 * AUDIT: src/lib/format.ts (+ currencies.ts)
 *
 * Assertions describe the CORRECT behaviour. Confirmed defects are written with
 * `it.fails(...)` and a `BUG-n` comment so the suite stays green while the bug is
 * documented. When a bug is fixed, `it.fails` will start failing -> flip it to `it`.
 */
import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import {
  parseNumber,
  formatAmount,
  formatNumber,
  formatDate,
  formatDateTime,
  formatCompactAmount,
  groupByCurrency,
} from '../format';
import { setRuntimePreferences, getRuntimePreferences } from '../preferences';
import { getCurrencyDecimals, getCurrencySymbol, formatCurrency } from '../currencies';

const DEFAULT_PREFS = {
  currency: 'USD',
  timezone: 'UTC',
  dateFormat: 'YYYY-MM-DD' as const,
  numberFormat: 'en-US',
};

beforeEach(() => setRuntimePreferences({ ...DEFAULT_PREFS }));
afterEach(() => setRuntimePreferences({ ...DEFAULT_PREFS }));

// ---------------------------------------------------------------------------
// parseNumber
// ---------------------------------------------------------------------------
describe('audit: parseNumber (working behaviour)', () => {
  it('normalises Arabic-Indic and Persian digits', () => {
    expect(parseNumber('١٢٣')).toBe(123);
    expect(parseNumber('۱۲۳')).toBe(123);
    expect(parseNumber('١٢.٥')).toBe(12.5);
  });

  it('keeps Django Decimal strings exact', () => {
    expect(parseNumber('1234.50')).toBe(1234.5);
    expect(parseNumber('-0.01')).toBe(-0.01);
    expect(parseNumber('9999999999999.99')).toBe(9999999999999.99);
  });

  it('rejects non-finite numbers', () => {
    expect(parseNumber(Infinity)).toBeNull();
    expect(parseNumber(NaN)).toBeNull();
  });
});

describe('audit: parseNumber (bugs)', () => {
  // BUG-1: Arabic decimal separator U+066B and thousands separator U+066C are not
  // normalised. They are stripped as "non-digits", so the decimal point vanishes:
  // "١٢٫٥" -> 125 (10x too large) and "١٬٢٣٤٫٥٠" -> 123450 (100x too large).
  // This is exactly what Intl.NumberFormat('ar-SA') (profile option "ar-SA") emits.
  it('BUG-1: parses Arabic decimal separator (U+066B)', () => {
    expect(parseNumber('١٢٫٥')).toBe(12.5);
  });
  it('BUG-1: parses Arabic thousands + decimal separators', () => {
    expect(parseNumber('١٬٢٣٤٫٥٠')).toBe(1234.5);
  });

  // BUG-2: sign is lost when the string comes from an RTL-formatted value. Intl emits
  // an Arabic Letter Mark (U+061C) before '-' and an RLM after it, so /^\s*-/ fails,
  // and a true minus sign (U+2212) or "$-5" is also treated as positive.
  it.fails('BUG-2: round-trips a negative amount formatted with ar-SA', () => {
    const text = formatAmount(-1500, { currency: 'IQD', locale: 'ar-SA' });
    expect(parseNumber(text)).toBe(-1500);
  });
  it.fails('BUG-2: unicode minus sign U+2212 is negative', () => {
    expect(parseNumber('−5')).toBe(-5);
  });
  it.fails('BUG-2: "$-5" is negative', () => {
    expect(parseNumber('$-5')).toBe(-5);
  });

  // BUG-3: more than one '.' and no ',' (e.g. "1.234.567" European thousands) is not
  // detected, parseFloat then stops at the 2nd dot -> 1.234.
  it.fails('BUG-3: "1.234.567" is one million two hundred thousand', () => {
    expect(parseNumber('1.234.567')).toBe(1234567);
  });
});

// ---------------------------------------------------------------------------
// formatAmount / formatNumber
// ---------------------------------------------------------------------------
describe('audit: formatAmount (working behaviour)', () => {
  it('IQD has 0 decimals, others 2 (currencies.ts)', () => {
    expect(getCurrencyDecimals('IQD')).toBe(0);
    for (const c of ['USD', 'EUR', 'SAR', 'AED', 'EGP']) expect(getCurrencyDecimals(c)).toBe(2);
    expect(formatAmount(1500.5, { currency: 'IQD' })).not.toMatch(/\.\d/);
    expect(formatAmount('1234.5', { currency: 'SAR' })).toMatch(/1,234\.50/);
  });

  it('accepts Decimal strings and renders negatives with a sign', () => {
    expect(formatAmount('-12.30', 'USD')).toBe('-$12.30');
  });

  it('compact: below threshold falls back to full text', () => {
    expect(formatAmount(999, { currency: 'USD', compact: true })).toBe('$999.00');
  });

  it('compact: keeps the sign on negatives', () => {
    expect(formatAmount(-2500000, { currency: 'USD', compact: true })).toBe('-$2.5M');
  });

  it('formatCompactAmount exposes the full text for tooltips', () => {
    const r = formatCompactAmount(1500000, 'USD');
    expect(r.isCompact).toBe(true);
    expect(r.fullText).toBe('$1,500,000.00');
  });

  it('formatCompactAmount uses a 1,000 threshold for IQD only', () => {
    expect(formatCompactAmount(5000, 'IQD').isCompact).toBe(true);
    expect(formatCompactAmount(5000, 'USD').isCompact).toBe(false);
  });

  it('formatCurrency delegates to formatAmount', () => {
    expect(formatCurrency(10, 'EUR')).toBe(formatAmount(10, { currency: 'EUR' }));
  });

  it('non-numeric input renders as zero (documented behaviour, see report: improvement)', () => {
    expect(formatAmount('abc', 'USD')).toBe('$0.00');
    expect(formatAmount(null as any, 'USD')).toBe('$0.00');
  });
});

describe('audit: formatAmount / formatNumber (bugs)', () => {
  // BUG-4: explicit maximumFractionDigits lower than the currency default makes
  // Intl throw RangeError (min stays 2, max 0); the catch returns "1234.56 USD".
  // No current caller does this, but the option is public API.
  it('BUG-4: maximumFractionDigits: 0 on USD rounds instead of falling back', () => {
    expect(formatAmount(1234.56, { currency: 'USD', maximumFractionDigits: 0 })).toBe('$1,235');
  });

  // BUG-5: compact formatting rounds with toFixed(1) AFTER dividing, so values just
  // under a boundary roll over to "1000.0K" / "1000.0M" instead of "1M" / "1B".
  it('BUG-5: 999,950 compacts to 1M, not "1000.0K"', () => {
    const out = formatAmount(999950, { currency: 'USD', compact: true });
    expect(out).not.toMatch(/1000(\.0)?K/);
  });
  it('BUG-5: 999,999,999 compacts to 1B, not "1000.0M"', () => {
    const out = formatAmount(999999999, { currency: 'USD', compact: true });
    expect(out).not.toMatch(/1000(\.0)?M/);
  });

  // BUG-6: compact output is hand-built ("1.5M $", symbol AFTER, getCurrencySymbol)
  // while the full format is Intl-built ("$1,500,000.00" / "SAR 1,500,000.00").
  // The same figure therefore shows the currency in two different positions/glyphs
  // (and in RTL the trailing symbol is visually detached). Digits/letters ignore locale.
  it('BUG-6: compact USD matches Intl compact notation ("$1.5M")', () => {
    expect(formatAmount(1500000, { currency: 'USD', compact: true })).toBe('$1.5M');
  });
  it('BUG-6: compact SAR uses the same currency glyph as the full format', () => {
    const full = formatAmount(1500000, { currency: 'SAR' }); // "SAR 1,500,000.00"
    const compact = formatAmount(1500000, { currency: 'SAR', compact: true });
    const glyph = (s: string) => s.replace(/[\d.,\s KMB-]/g, '');
    expect(glyph(compact)).toBe(glyph(full));
  });

  // BUG-7: formatNumber has no min/max reconciliation (formatAmount has).
  // minimumFractionDigits: 3 with default max 2 -> RangeError -> unformatted "1234.5".
  it.fails('BUG-7: formatNumber honours minimumFractionDigits above the default max', () => {
    expect(formatNumber(1234.5, { minimumFractionDigits: 3 })).toBe('1,234.500');
  });

  // BUG-12: tiny negative float residue renders as "-$0.00" (shown red as a deficit).
  // Client-side sums such as income - expense or budget remaining can produce -1e-13.
  it.fails('BUG-12: -1e-13 renders as zero without a minus sign', () => {
    expect(formatAmount(0.3 - 0.1 - 0.2, 'USD')).toBe('$0.00');
  });
});

// ---------------------------------------------------------------------------
// formatDate / formatDateTime
// ---------------------------------------------------------------------------
describe('audit: formatDate (working behaviour)', () => {
  it('date-only strings are never timezone shifted', () => {
    expect(formatDate('2026-03-01', { timeZone: 'America/Los_Angeles' })).toBe('2026-03-01');
    expect(formatDate('2026-03-01', { dateFormat: 'DD/MM/YYYY' })).toBe('01/03/2026');
    expect(formatDate('2026-03-01', { dateFormat: 'MM/DD/YYYY' })).toBe('03/01/2026');
  });

  it('timestamps are converted to the preferred timezone', () => {
    // 22:30Z on Jan 15 is already Jan 16 in Baghdad (UTC+3)
    expect(formatDate('2026-01-15T22:30:00Z', { timeZone: 'Asia/Baghdad' })).toBe('2026-01-16');
    expect(formatDate('2026-01-15T22:30:00Z', { timeZone: 'UTC' })).toBe('2026-01-15');
  });

  it('invalid dates render "--"', () => {
    expect(formatDate('not-a-date')).toBe('--');
    expect(formatDate(undefined as any)).toBe('--');
  });
});

describe('audit: formatDate / formatDateTime (bugs)', () => {
  // BUG-8: with an Arabic number-format preference, date-only strings come out in
  // ASCII digits (early-return branch) but Date/timestamp inputs come out in
  // Arabic-Indic digits, so two columns of the same table look different.
  it.fails('BUG-8: date-only and timestamp inputs use the same digit system under ar-SA', () => {
    const a = formatDate('2026-01-15', { locale: 'ar-SA' });
    const b = formatDate('2026-01-15T12:00:00Z', { locale: 'ar-SA' });
    expect(a).toBe(b);
  });

  // BUG-9: null reaches new Date(null) === epoch -> "1970-01-01" (e.g. paid_date,
  // due_date, end_date are nullable in the API; several call sites do not guard).
  it.fails('BUG-9: formatDate(null) is "--", not 1970-01-01', () => {
    expect(formatDate(null as any)).toBe('--');
  });

  // BUG-10: formatDateTime does not use formatDate's date-only protection. A bare
  // calendar date is parsed as UTC midnight, shifted into the user timezone, and a
  // fake "12:00 AM" time is appended.
  it.fails('BUG-10: formatDateTime keeps a bare date in a timezone behind UTC', () => {
    expect(formatDateTime('2026-01-15', { timeZone: 'America/New_York', includeTime: false })).toBe('2026-01-15');
  });
  it.fails('BUG-10: formatDateTime does not invent a time for a bare date', () => {
    expect(formatDateTime('2026-01-15')).toBe('2026-01-15');
  });
});

// ---------------------------------------------------------------------------
// groupByCurrency
// ---------------------------------------------------------------------------
describe('audit: groupByCurrency', () => {
  it('never mixes currencies and puts the preferred one first', () => {
    const r = groupByCurrency(
      [
        { amount: '1000000', currency: 'IQD' },
        { amount: '10.00', currency: 'USD' },
        { amount: '5.00', currency: 'USD' },
      ],
      'amount',
      { preferredCurrency: 'USD' },
    );
    expect(r.buckets.map((b) => b.currency)).toEqual(['USD', 'IQD']);
    expect(r.preferred.total).toBe(15);
    expect(r.hasMultipleCurrencies).toBe(true);
  });

  it('treats items without a currency as the preferred currency', () => {
    const r = groupByCurrency([{ amount: 5 }, { amount: 7, currency: 'EUR' }], 'amount', { preferredCurrency: 'USD' });
    expect(r.preferred.total).toBe(5);
    expect(r.preferred.count).toBe(1);
  });

  it('survives null/undefined/garbage amounts (counted as 0)', () => {
    const r = groupByCurrency([{ amount: null, currency: 'USD' }, { amount: 'x', currency: 'USD' }], 'amount', {
      preferredCurrency: 'USD',
    });
    expect(r.preferred.total).toBe(0);
    expect(Number.isNaN(r.preferred.total)).toBe(false);
  });

  // BUG-11: totals are accumulated as IEEE doubles. 0.10 + 0.20 (two Decimal(15,2)
  // strings) -> 0.30000000000000004; ten entries of 0.10 -> 0.9999999999999999.
  // Display rounds this away, but equality/threshold checks and the "-$0.00" case
  // (BUG-12) come from here. Sum in integer minor units (or round to 2dp per step).
  it.fails('BUG-11: 0.10 + 0.20 sums to exactly 0.30', () => {
    const r = groupByCurrency([{ amount: '0.10', currency: 'USD' }, { amount: '0.20', currency: 'USD' }], 'amount', {
      preferredCurrency: 'USD',
    });
    expect(r.preferred.total).toBe(0.3);
  });
  it.fails('BUG-11: ten entries of 0.10 sum to exactly 1', () => {
    const items = Array.from({ length: 10 }, () => ({ amount: '0.10', currency: 'USD' }));
    expect(groupByCurrency(items, 'amount', { preferredCurrency: 'USD' }).preferred.total).toBe(1);
  });
});

describe('audit: currencies.ts', () => {
  it('has a symbol for every supported currency and falls back to the code', () => {
    expect(getCurrencySymbol('USD')).toBe('$');
    expect(getCurrencySymbol('XYZ')).toBe('XYZ');
  });

  // Documented ambiguity (not asserted as a bug): EGP uses '£' which is also GBP's glyph,
  // and Intl renders EGP/SAR/AED as their ISO codes in en-US, so symbol-based compact
  // text and Intl-based full text disagree (see BUG-6).
  it('EGP glyph is the ambiguous pound sign', () => {
    expect(getCurrencySymbol('EGP')).toBe('£');
  });
});

// sanity: prefs plumbing used by the tests above
describe('audit: runtime preferences', () => {
  it('formatAmount falls back to the preferred currency/locale', () => {
    setRuntimePreferences({ currency: 'EUR' });
    expect(getRuntimePreferences().currency).toBe('EUR');
    expect(formatAmount(1)).toMatch(/€1\.00/);
  });
});
