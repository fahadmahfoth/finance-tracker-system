/**
 * AUDIT: src/lib/validation.ts and src/lib/export.ts
 * Correct expectations; confirmed defects use `it.fails` + `BUG-n` comments.
 */
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';

const pdfText: string[] = [];
vi.mock('jspdf', () => ({
  default: class {
    setFontSize() {}
    text(t: string) {
      pdfText.push(String(t));
    }
    save() {}
  },
}));

import {
  validateNumber,
  validateRequired,
  validateDateRange,
  validateGoalDates,
} from '../validation';
import { exportReportToCSV, exportReportToPDF } from '../export';
import { setRuntimePreferences } from '../preferences';

const DEFAULT_PREFS = {
  currency: 'USD',
  timezone: 'UTC',
  dateFormat: 'YYYY-MM-DD' as const,
  numberFormat: 'en-US',
};

describe('audit: validateNumber (working behaviour)', () => {
  it('enforces min/max with ASCII and Arabic-Indic input', () => {
    expect(validateNumber('0', 'x', 0.01)).not.toBeNull();
    expect(validateNumber('٥', 'x', 1, 10)).toBeNull();
    expect(validateNumber('11', 'x', 1, 10)).not.toBeNull();
    expect(validateNumber('', 'x')).not.toBeNull();
    expect(validateNumber('abc', 'x')).not.toBeNull();
  });

  it('accepts thousands separators', () => {
    expect(validateNumber('1,234.56', 'x', 0)).toBeNull();
  });
});

describe('audit: validation (bugs)', () => {
  // BUG-13: validateRequired uses `!value`, so the number 0 is "required/missing".
  // Any numeric field validated through it (amount 0, balance 0) is rejected.
  it.fails('BUG-13: validateRequired accepts the number 0', () => {
    expect(validateRequired(0, 'Amount')).toBeNull();
  });

  // BUG-14: validateNumber relies on parseNumber, which strips every non-digit, so
  // junk such as "12abc" or "abc1" passes as 12 / 1. Callers then submit with
  // parseFloat(), which disagrees (parseFloat("1,234") === 1, parseFloat("$5") is NaN).
  it.fails('BUG-14: validateNumber rejects "12abc"', () => {
    expect(validateNumber('12abc', 'x')).not.toBeNull();
  });
  it.fails('BUG-14: validateNumber rejects "1-2-3"', () => {
    expect(validateNumber('1-2-3', 'x')).not.toBeNull();
  });

  // BUG-15: validateGoalDates compares new Date('YYYY-MM-DD') (UTC midnight) with
  // today's LOCAL midnight. West of UTC, "today" is flagged as in the past.
  // Arab-region users (UTC+2..+4) are unaffected; Americas/Atlantic users are.
  describe('BUG-15 timezone', () => {
    const originalTZ = process.env.TZ;
    beforeEach(() => {
      process.env.TZ = 'America/New_York';
      vi.useFakeTimers();
      vi.setSystemTime(new Date('2026-06-15T15:00:00Z')); // 11:00 on Jun 15 in New York
    });
    afterEach(() => {
      vi.useRealTimers();
      if (originalTZ === undefined) delete process.env.TZ;
      else process.env.TZ = originalTZ;
    });
    it.fails('BUG-15: a goal starting today is not "in the past"', () => {
      expect(validateGoalDates('2026-06-15', '2026-12-31')).toBeNull();
    });
  });
});

describe('audit: validateGoalDates / validateDateRange (working behaviour)', () => {
  it('flags end before start', () => {
    expect(validateDateRange('2026-02-01', '2026-01-01')).not.toBeNull();
    expect(validateDateRange('2026-01-01', '2026-01-01')).toBeNull();
    expect(validateDateRange('', '2026-01-01')).toBeNull();
  });

  it('rejects clearly past start dates', () => {
    // NOTE (page-level bug, see report): the goals page runs this same validator on EDIT,
    // so a goal that legitimately started in the past can no longer be edited/saved.
    expect(validateGoalDates('2000-01-01', '2999-01-01')?.field).toBe('start_date');
  });
});

// ---------------------------------------------------------------------------
// export.ts
// ---------------------------------------------------------------------------
describe('audit: exportReportToCSV', () => {
  let csv = '';
  beforeEach(() => {
    csv = '';
    vi.spyOn(globalThis, 'Blob').mockImplementation(function (parts: any) {
      csv = String(parts?.[0] ?? '');
      return {} as any;
    } as any);
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
  });
  afterEach(() => vi.restoreAllMocks());

  const base = {
    title: 'Jan',
    period_start: '2026-01-01',
    period_end: '2026-01-31',
    total_income: '1000.50',
    total_expense: '400.25',
    net_balance: '600.25',
    currency: 'USD',
  };

  it('writes raw numeric values (no symbols, no grouping separators)', () => {
    exportReportToCSV(base, null);
    expect(csv).toContain('Total Income,1000.5\n');
    expect(csv).toContain('Net Balance,600.25\n');
    expect(csv).toContain('Currency,USD');
  });

  it('quotes commas and quotes in text', () => {
    exportReportToCSV({ ...base, title: 'A, "B"' }, null);
    expect(csv).toContain('Title,"A, ""B"""');
  });

  // BUG-16a: csvNumber uses Number(v); Number(null) === 0 and Number('') === 0, so a
  // missing amount is exported as a real 0 instead of an empty cell.
  it.fails('BUG-16: null total exports as an empty cell, not 0', () => {
    exportReportToCSV({ ...base, total_income: null }, null);
    expect(csv).toContain('Total Income,\n');
  });

  // BUG-16b: spreadsheet formula injection. Free text beginning with = + - @ is
  // written verbatim, Excel/Sheets evaluate it when the CSV is opened.
  it.fails('BUG-16: text starting with "=" is neutralised', () => {
    exportReportToCSV({ ...base, title: '=HYPERLINK("http://x","y")' }, null);
    expect(csv).not.toMatch(/^Title,"?=/m);
  });
});

describe('audit: exportReportToPDF', () => {
  beforeEach(() => {
    pdfText.length = 0;
  });
  afterEach(() => setRuntimePreferences({ ...DEFAULT_PREFS }));

  const report = {
    title: 'Jan',
    period_start: '2026-01-01',
    period_end: '2026-01-31',
    total_income: '1000.50',
    total_expense: '400.25',
    net_balance: '600.25',
    currency: 'SAR',
  };

  it('prints Latin text with an en-US number format', () => {
    exportReportToPDF(report, null);
    expect(pdfText.join('\n')).toMatch(/Total Income: SAR\s1,000\.50/);
  });

  // BUG-17: the PDF uses jsPDF's built-in (Latin-1) font, but amounts go through
  // formatAmount, which follows the user's numberFormat preference. With "ar-SA" the
  // strings contain Arabic-Indic digits, U+066B/U+066C separators and bidi marks that
  // the built-in font cannot draw (renders as garbage/blank). PDF should force a
  // Latin locale (e.g. formatAmount(x, { currency, locale: 'en-US' })).
  it.fails('BUG-17: PDF text stays Latin-1 even when the preference is ar-SA', () => {
    setRuntimePreferences({ numberFormat: 'ar-SA' });
    exportReportToPDF(report, null);
    // eslint-disable-next-line no-control-regex
    expect(pdfText.join('\n')).toMatch(/^[\u0000-ÿ\n]*$/);
  });
});
