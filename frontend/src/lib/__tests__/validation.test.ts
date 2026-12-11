import { describe, it, expect } from 'vitest';
import { validateNumber } from '../validation';

describe('validateNumber', () => {
  it('accepts plain numbers', () => {
    expect(validateNumber('100', 'amount')).toBeNull();
    expect(validateNumber(100, 'amount')).toBeNull();
  });

  it('accepts thousands-separated / symbol strings (regression)', () => {
    // parseFloat("1,234.56") === 1 would have passed a min check incorrectly;
    // now it is parsed as 1234.56.
    expect(validateNumber('1,234.56', 'amount')).toBeNull();
    expect(validateNumber('$100', 'amount')).toBeNull();
  });

  it('rejects non-numeric input', () => {
    expect(validateNumber('abc', 'amount')).toMatchObject({ field: 'amount' });
    expect(validateNumber('', 'amount')).toMatchObject({ field: 'amount' });
  });

  it('enforces min/max on the parsed value', () => {
    expect(validateNumber('1,000', 'amount', 0, 500)).toMatchObject({ field: 'amount' });
    expect(validateNumber('1,000', 'amount', 0, 5000)).toBeNull();
    expect(validateNumber('-5', 'amount', 0)).toMatchObject({ field: 'amount' });
  });
});
