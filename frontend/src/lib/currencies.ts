import { formatAmount } from './format';

// Currency constants for the application.
// `decimals` = number of fraction digits normally shown. The Iraqi Dinar (IQD)
// has no minor unit, so it should display with 0 decimals; the others use 2.
export const CURRENCIES = [
  { code: 'USD', name: 'USD - US Dollar', symbol: '$', decimals: 2 },
  { code: 'EUR', name: 'EUR - Euro', symbol: '€', decimals: 2 },
  { code: 'SAR', name: 'SAR - Saudi Riyal', symbol: 'ر.س', decimals: 2 },
  { code: 'AED', name: 'AED - UAE Dirham', symbol: 'د.إ', decimals: 2 },
  { code: 'EGP', name: 'EGP - Egyptian Pound', symbol: '£', decimals: 2 },
  { code: 'IQD', name: 'IQD - Iraqi Dinar', symbol: 'د.ع', decimals: 0 },
] as const;

export const CURRENCY_CODES = CURRENCIES.map((c) => c.code);

export function getCurrencyName(code: string): string {
  const currency = CURRENCIES.find((c) => c.code === code);
  return currency ? currency.name : code;
}

export function getCurrencySymbol(code: string): string {
  const currency = CURRENCIES.find((c) => c.code === code);
  return currency ? currency.symbol : code;
}

export function getCurrencyDecimals(code: string): number {
  const currency = CURRENCIES.find((c) => c.code === code);
  return currency ? currency.decimals : 2;
}

export function formatCurrency(amount: number | string, currency: string = 'USD'): string {
  return formatAmount(amount, { currency });
}

