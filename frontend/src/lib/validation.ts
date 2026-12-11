import { parseNumber } from './format';

export interface ValidationError {
  field: string;
  message: string;
}

export function validateEmail(email: string): ValidationError | null {
  if (!email) {
    return { field: 'email', message: 'Email is required' };
  }
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(email)) {
    return { field: 'email', message: 'Invalid email format' };
  }
  return null;
}

export function validateRequired(value: any, fieldName: string): ValidationError | null {
  if (!value || (typeof value === 'string' && value.trim() === '')) {
    return { field: fieldName, message: `${fieldName} is required` };
  }
  return null;
}

export function validateNumber(value: any, fieldName: string, min?: number, max?: number): ValidationError | null {
  // parseNumber understands thousands separators and currency symbols, so
  // "1,234.56" validates instead of being misread as 1 by parseFloat.
  const num = parseNumber(value);
  if (num == null) {
    return { field: fieldName, message: `${fieldName} must be a valid number` };
  }
  if (min !== undefined && num < min) {
    return { field: fieldName, message: `${fieldName} must be at least ${min}` };
  }
  if (max !== undefined && num > max) {
    return { field: fieldName, message: `${fieldName} must be at most ${max}` };
  }
  return null;
}

export function validateDateRange(startDate: string, endDate: string): ValidationError | null {
  if (!startDate || !endDate) {
    return null; // Let required validation handle this
  }
  
  const start = new Date(startDate);
  const end = new Date(endDate);
  
  if (start > end) {
    return { field: 'dateRange', message: 'Start date must be before end date' };
  }
  
  return null;
}

export function validateGoalDates(startDate: string, endDate: string): ValidationError | null {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  
  if (startDate) {
    const start = new Date(startDate);
    if (start < today) {
      return { field: 'start_date', message: 'Start date cannot be in the past' };
    }
  }
  
  if (endDate) {
    const end = new Date(endDate);
    if (end < today) {
      return { field: 'end_date', message: 'End date cannot be in the past' };
    }
  }
  
  return validateDateRange(startDate, endDate);
}

export function validatePassword(password: string): ValidationError | null {
  if (!password) {
    return { field: 'password', message: 'Password is required' };
  }
  if (password.length < 8) {
    return { field: 'password', message: 'Password must be at least 8 characters' };
  }
  return null;
}

export function validateForm<T extends Record<string, any>>(
  data: T,
  rules: Record<keyof T, Array<(value: any) => ValidationError | null>>
): Record<string, string> {
  const errors: Record<string, string> = {};
  
  for (const [field, validators] of Object.entries(rules)) {
    for (const validator of validators) {
      const error = validator(data[field]);
      if (error) {
        errors[field] = error.message;
        break; // Stop at first error for this field
      }
    }
  }
  
  return errors;
}

