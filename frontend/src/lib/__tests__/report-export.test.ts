import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { exportReportToCSV } from '../export';

describe('exportReportToCSV', () => {
  let captured = '';

  beforeEach(() => {
    captured = '';
    // Capture the CSV text passed to Blob.
    vi.stubGlobal('Blob', class {
      constructor(parts: any[]) {
        captured = parts.join('');
      }
    } as any);
    // Stub the DOM download path.
    const anchor = { href: '', download: '', click: vi.fn() } as any;
    vi.spyOn(document, 'createElement').mockReturnValue(anchor);
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('writes RAW numbers, not formatted currency strings', () => {
    exportReportToCSV(
      {
        title: 'March',
        period_start: '2024-03-01',
        period_end: '2024-03-31',
        total_income: 1234.56,
        total_expense: 1000,
        net_balance: 234.56,
        currency: 'USD',
      },
      null
    );

    expect(captured).toContain('Total Income,1234.56');
    expect(captured).toContain('Total Expense,1000');
    expect(captured).toContain('Net Balance,234.56');
    // No formatted "$1,234.56" thousands/symbol in numeric cells.
    expect(captured).not.toContain('$1,234.56');
    expect(captured).not.toContain('1,234.56');
  });

  it('escapes commas in free-text fields', () => {
    exportReportToCSV(
      {
        title: 'Q1, 2024',
        period_start: '2024-01-01',
        period_end: '2024-03-31',
        total_income: 10,
        total_expense: 5,
        net_balance: 5,
        currency: 'USD',
      },
      null
    );
    expect(captured).toContain('"Q1, 2024"');
  });
});
