import type { ToastType } from '@/components/Toast';

type ErrorCode =
  | 'network'
  | 'server'
  | 'validation'
  | 'permission'
  | 'unauthorized'
  | 'not_found'
  | 'timeout'
  | 'generic';

interface ErrorLike {
  response?: {
    status?: number;
    data?: {
      error?: string;
      detail?: string;
      message?: string;
      [key: string]: any;
    };
  };
  request?: unknown;
  message?: string;
  code?: string;
}

export interface FeedbackOptions {
  /** Translation key to use directly. */
  key?: string;
  /** Optional fallback message if translation key is missing. */
  fallbackMessage?: string;
  /** Optional translation key fallback if the primary key is missing. */
  fallbackKey?: string;
  /** Allow overriding toast type when required. */
  toastType?: ToastType;
}

export function resolveErrorCode(error: unknown): ErrorCode {
  const err = (error as ErrorLike) || {};
  const status = err.response?.status;

  if (typeof status === 'number') {
    if (status >= 500) return 'server';
    if (status === 408) return 'timeout';
    if (status === 404) return 'not_found';
    if (status === 403) return 'permission';
    if (status === 401) return 'unauthorized';
    if (status === 422 || status === 400) return 'validation';
  }

  const message = (err.message || '').toLowerCase();

  if (err.code === 'ECONNABORTED') {
    return 'timeout';
  }

  if (message.includes('network')) {
    return 'network';
  }

  if (message.includes('timeout')) {
    return 'timeout';
  }

  return 'generic';
}

export function extractServerDetail(error: unknown): string | undefined {
  const err = (error as ErrorLike) || {};
  const data = err.response?.data;

  return (
    data?.error ||
    data?.detail ||
    data?.message ||
    (Array.isArray(data) ? data.join(', ') : undefined)
  );
}

export function getErrorMessage(
  t: (key: string, params?: Record<string, string | number>) => string,
  error: unknown,
  options: FeedbackOptions = {}
): { message: string; code: ErrorCode } {
  const code = resolveErrorCode(error);
  const detail = options.fallbackMessage ?? extractServerDetail(error);

  const candidateKeys: string[] = [];

  if (options.key) {
    candidateKeys.push(options.key);
  } else {
    candidateKeys.push(`messages.error.${code}`);
  }

  if (options.fallbackKey) {
    candidateKeys.push(options.fallbackKey);
  }

  candidateKeys.push('messages.error.generic');

  let message: string | undefined;

  for (const key of candidateKeys) {
    const translated = t(key);
    if (translated !== key) {
      message = translated;
      break;
    }
  }

  if (!message) {
    message = detail || 'Something went wrong.';
  } else if (detail && detail !== message) {
    // Append detail if it adds value and isn't a duplicate.
    message = `${message} ${detail}`.trim();
  }

  return { message, code };
}
