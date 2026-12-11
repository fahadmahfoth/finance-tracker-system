'use client';

import { useCallback } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useToast } from '@/components/Toast';
import { FeedbackOptions, getErrorMessage, resolveErrorCode } from '@/lib/messages';

export function useFeedback() {
  const { t } = useLanguage();
  const { showToast } = useToast();

  const notifyError = useCallback(
    (error: unknown, options: FeedbackOptions = {}) => {
      const { message, code } = getErrorMessage(t, error, options);
      const toastType = options.toastType ?? 'error';
      showToast(message, toastType);
      return { message, code };
    },
    [showToast, t]
  );

  const notifySuccess = useCallback(
    (key: string = 'messages.success.action_completed') => {
      const message = t(key);
      showToast(message, 'success');
      return message;
    },
    [showToast, t]
  );

  const getActionLabels = useCallback(() => {
    const retry = t('messages.actions.retry');
    const support = t('messages.actions.contact_support');
    return {
      retry: retry === 'messages.actions.retry' ? undefined : retry,
      support: support === 'messages.actions.contact_support' ? undefined : support,
    };
  }, [t]);

  return { notifyError, notifySuccess, getActionLabels, resolveErrorCode };
}
