import { getRuntimePreferences } from './preferences';
import { getCurrencyDecimals } from './currencies';

const ARABIC_DIGITS = /[٠-٩۰-۹]/g;

function normalizeDigits(input: string): string {
  // Convert Arabic-Indic / Extended Arabic-Indic digits to ASCII 0-9.
  return input.replace(ARABIC_DIGITS, (d) => {
    const code = d.charCodeAt(0);
    const base = code >= 0x06F0 ? 0x06F0 : 0x0660;
    return String(code - base);
  });
}

/**
 * Parse a possibly-formatted numeric string into a number, or null if it holds
 * no digits. Strips currency symbols and thousands separators and infers the
 * decimal separator, so "1,234.56" -> 1234.56 and "$100" -> 100 instead of the
 * `parseFloat` results (1 and NaN).
 */
export function parseNumber(value: number | string | null | undefined): number | null {
  if (typeof value === 'number') {
    return Number.isFinite(value) ? value : null;
  }
  if (value == null) return null;

  let s = normalizeDigits(String(value)).replace(/٬/g, ',').replace(/٫/g, '.').trim();
  if (!s) return null;

  const negative = /^\s*-/.test(s) || /^\s*\(.*\)\s*$/.test(s); // -x or (x)
  const hasDot = s.includes('.');
  const hasComma = s.includes(',');

  if (hasDot && hasComma) {
    // The right-most separator is the decimal point; the other groups thousands.
    if (s.lastIndexOf('.') > s.lastIndexOf(',')) {
      s = s.replace(/,/g, '');
    } else {
      s = s.replace(/\./g, '').replace(',', '.');
    }
  } else if (hasComma) {
    // Comma only: decimal if it doesn't look like a thousands group (3 digits).
    const parts = s.split(',');
    if (parts.length === 2 && parts[1].length !== 3) {
      s = s.replace(',', '.');
    } else {
      s = s.replace(/,/g, '');
    }
  }

  // Drop everything that isn't a digit or a decimal point.
  s = s.replace(/[^0-9.]/g, '');
  if (!s || s === '.') return null;

  const parsed = parseFloat(s);
  if (!Number.isFinite(parsed)) return null;
  return negative ? -parsed : parsed;
}

function toNumber(value: number | string): number {
  const parsed = parseNumber(value);
  return parsed == null ? 0 : parsed;
}

function resolveLocale(customLocale?: string): string {
  const prefs = getRuntimePreferences();
  return customLocale || prefs.numberFormat || 'en-US';
}

function resolveCurrency(customCurrency?: string): string {
  const prefs = getRuntimePreferences();
  return customCurrency || prefs.currency || 'USD';
}

export interface FormatAmountOptions {
  currency?: string;
  minimumFractionDigits?: number;
  maximumFractionDigits?: number;
  locale?: string;
  compact?: boolean; // جديد - استخدام تنسيق مختصر للأرقام الكبيرة
  compactThreshold?: number; // جديد - threshold للتفعيل التلقائي
}

// دالة مساعدة لتحديد thresholds حسب العملة
function getCompactThresholds(currency: string): { k: number; m: number; b: number } {
  // IQD يحتاج compact في أرقام أصغر بسبب القيمة المنخفضة
  if (currency === 'IQD') {
    return { k: 1000, m: 1000000, b: 1000000000 };
  }
  // عملات أخرى - نفس النظام
  return { k: 1000, m: 1000000, b: 1000000000 };
}

export function formatAmount(value: number | string, options: FormatAmountOptions | string = {}): string {
  const amount = toNumber(value);
  const opts: FormatAmountOptions = typeof options === 'string' ? { currency: options } : options;
  const locale = resolveLocale(opts.locale);
  const currency = resolveCurrency(opts.currency);
  // Default fraction digits to the currency's own convention (IQD -> 0, else 2),
  // unless the caller overrides them explicitly.
  const currencyDecimals = getCurrencyDecimals(currency);
  const minimumFractionDigits = opts.minimumFractionDigits
    ?? Math.min(currencyDecimals, opts.maximumFractionDigits ?? currencyDecimals);
  const maximumFractionDigits = Math.max(minimumFractionDigits, opts.maximumFractionDigits ?? currencyDecimals);
  const useCompact = (opts.compact === true && Math.abs(amount) >= 1000)
    || (opts.compact !== false && opts.compactThreshold !== undefined
      && Math.abs(amount) >= opts.compactThreshold && Math.abs(amount) >= 1000);

  try {
    return new Intl.NumberFormat(locale, {
      style: 'currency',
      currency,
      currencyDisplay: 'symbol',
      ...(useCompact
        ? { notation: 'compact', minimumFractionDigits: 0, maximumFractionDigits: 1 }
        : { minimumFractionDigits, maximumFractionDigits }),
    }).format(amount);
  } catch (error) {
    return `${amount.toFixed(2)} ${currency}`;
  }
}

export interface FormatNumberOptions {
  locale?: string;
  minimumFractionDigits?: number;
  maximumFractionDigits?: number;
}

export function formatNumber(value: number | string, options: FormatNumberOptions = {}): string {
  const amount = toNumber(value);
  const locale = resolveLocale(options.locale);
  const minimumFractionDigits = options.minimumFractionDigits ?? 0;
  const maximumFractionDigits = options.maximumFractionDigits ?? 2;

  try {
    return new Intl.NumberFormat(locale, {
      minimumFractionDigits,
      maximumFractionDigits,
    }).format(amount);
  } catch (error) {
    return amount.toString();
  }
}

export interface FormatDateOptions {
  locale?: string;
  timeZone?: string;
  dateFormat?: 'YYYY-MM-DD' | 'DD/MM/YYYY' | 'MM/DD/YYYY';
}

function formatDateParts(date: Date, locale: string, timeZone: string) {
  const formatter = new Intl.DateTimeFormat(locale, {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  });

  const parts = formatter.formatToParts(date);
  const map: Record<string, string> = {};
  for (const part of parts) {
    if (part.type === 'year' || part.type === 'month' || part.type === 'day') {
      map[part.type] = part.value;
    }
  }
  return map;
}

function formatYMD(year: string, month: string, day: string, pattern: string): string {
  switch (pattern) {
    case 'DD/MM/YYYY':
      return `${day}/${month}/${year}`;
    case 'MM/DD/YYYY':
      return `${month}/${day}/${year}`;
    default:
      return `${year}-${month}-${day}`;
  }
}

export function formatDate(value: string | number | Date, options: FormatDateOptions = {}): string {
  const prefs = getRuntimePreferences();
  const locale = resolveLocale(options.locale);
  const timeZone = options.timeZone || prefs.timezone || 'UTC';
  const pattern = options.dateFormat || prefs.dateFormat || 'YYYY-MM-DD';

  // A bare calendar date ("YYYY-MM-DD") has no time/zone. Parsing it via
  // `new Date()` treats it as UTC midnight, which can render as the previous
  // day in timezones behind UTC. Format the calendar parts directly instead.
  if (typeof value === 'string') {
    const dateOnly = value.match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (dateOnly) {
      return formatYMD(dateOnly[1], dateOnly[2], dateOnly[3], pattern);
    }
  }

  const date = value instanceof Date ? value : new Date(value);

  if (Number.isNaN(date.getTime())) {
    return '--';
  }

  const parts = formatDateParts(date, locale, timeZone);
  const year = parts.year ?? String(date.getFullYear());
  const month = parts.month ?? String(date.getMonth() + 1).padStart(2, '0');
  const day = parts.day ?? String(date.getDate()).padStart(2, '0');

  return formatYMD(year, month, day, pattern);
}

export interface FormatDateTimeOptions extends FormatDateOptions {
  includeTime?: boolean;
}

export function formatDateTime(value: string | number | Date, options: FormatDateTimeOptions = {}): string {
  const prefs = getRuntimePreferences();
  const locale = resolveLocale(options.locale);
  const timeZone = options.timeZone || prefs.timezone || 'UTC';
  const includeTime = options.includeTime ?? true;
  const date = value instanceof Date ? value : new Date(value);

  if (Number.isNaN(date.getTime())) {
    return '--';
  }

  const datePart = formatDate(date, options);

  if (!includeTime) {
    return datePart;
  }

  try {
    const timeFormatter = new Intl.DateTimeFormat(locale, {
      timeZone,
      hour: '2-digit',
      minute: '2-digit',
      hour12: locale.startsWith('en'),
    });
    const timePart = timeFormatter.format(date);
    return `${datePart} ${timePart}`.trim();
  } catch (error) {
    return datePart;
  }
}

// Utility Functions للأرقام الكبيرة

/**
 * تحديد ما إذا كان يجب استخدام التنسيق المختصر
 */
export function shouldUseCompact(amount: number | string, currency: string, threshold?: number): boolean {
  const numAmount = toNumber(amount);
  const thresholds = getCompactThresholds(currency);
  
  if (threshold) {
    return Math.abs(numAmount) >= threshold;
  }
  
  // IQD يستخدم compact للأرقام >= 1000
  if (currency === 'IQD') {
    return Math.abs(numAmount) >= thresholds.k;
  }
  
  // عملات أخرى تستخدم compact للأرقام >= 1M
  return Math.abs(numAmount) >= thresholds.m;
}

/**
 * تنسيق مختصر مع إرجاع معلومات إضافية
 */
export function formatCompactAmount(
  value: number | string,
  currency: string = 'USD',
  threshold?: number
): { formatted: string; fullText: string; isCompact: boolean } {
  const fullText = formatAmount(value, { currency });
  const isCompact = Math.abs(toNumber(value)) >= 1000 && shouldUseCompact(value, currency, threshold);
  return {
    formatted: isCompact ? formatAmount(value, { currency, compact: true }) : fullText,
    fullText,
    isCompact,
  };
}

/**
 * الحصول على النص الكامل للـ tooltip
 */
export function getFullAmountText(value: number | string, currency: string = 'USD'): string {
  return formatAmount(value, { currency });
}

// ---------------------------------------------------------------------------
// Currency-safe aggregation
// ---------------------------------------------------------------------------

export interface CurrencyBucket {
  currency: string;
  count: number;
  total: number;
}

export interface GroupByCurrencyResult {
  /** One bucket per currency present in the list. */
  buckets: CurrencyBucket[];
  /** Bucket for the user's preferred currency (zeroed if none present). */
  preferred: CurrencyBucket;
  /** True when items span more than one currency. */
  hasMultipleCurrencies: boolean;
  /** Distinct currency codes present. */
  currencies: string[];
}

/**
 * Group a list of records by their currency and sum a numeric field per group.
 *
 * Different currencies must NOT be added together (1,000,000 IQD is not
 * 1,000,000 USD). Instead of one meaningless total, this returns a per-currency
 * breakdown plus a flag the UI can use to warn about mixed currencies — the same
 * approach the Budget page uses.
 */
export function groupByCurrency<T extends Record<string, any>>(
  items: T[],
  amountKey: keyof T,
  options: { currencyKey?: keyof T; preferredCurrency?: string } = {}
): GroupByCurrencyResult {
  const currencyKey = (options.currencyKey ?? 'currency') as keyof T;
  const preferredCurrency = options.preferredCurrency
    || getRuntimePreferences().currency
    || 'USD';

  const map = new Map<string, CurrencyBucket>();
  for (const item of items ?? []) {
    const currency = (item?.[currencyKey] as string) || preferredCurrency;
    const amount = toNumber(item?.[amountKey] as number | string);
    const bucket = map.get(currency) || { currency, count: 0, total: 0 };
    bucket.count += 1;
    bucket.total += amount;
    map.set(currency, bucket);
  }

  const buckets = Array.from(map.values()).sort((a, b) => {
    if (a.currency === preferredCurrency) return -1;
    if (b.currency === preferredCurrency) return 1;
    return b.total - a.total;
  });

  const preferred = map.get(preferredCurrency)
    || { currency: preferredCurrency, count: 0, total: 0 };

  return {
    buckets,
    preferred,
    hasMultipleCurrencies: map.size > 1,
    currencies: Array.from(map.keys()),
  };
}

