import { useState, useCallback } from 'react';
import { useFeedback } from './useFeedback';
import { extractServerDetail } from '@/lib/messages';

interface UseApiOptions {
  showErrorToast?: boolean;
  showSuccessToast?: boolean;
  successMessage?: string;
}

export function useApi<T = any>(options: UseApiOptions = {}) {
  const { showErrorToast = true, showSuccessToast = false, successMessage } = options;
  const { notifyError, notifySuccess } = useFeedback();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<T | null>(null);

  const execute = useCallback(
    async (apiCall: () => Promise<any>) => {
      setLoading(true);
      setError(null);
      
      try {
        const response = await apiCall();
        setData(response.data);
        
        if (showSuccessToast && successMessage) {
          notifySuccess(successMessage);
        }
        
        return response.data;
      } catch (err: any) {
        const detail = extractServerDetail(err) || err?.message;
        if (showErrorToast) {
          const { message } = notifyError(err, { fallbackMessage: detail });
          setError(message);
        } else {
          setError(detail ?? '');
        }
        throw err;
      } finally {
        setLoading(false);
      }
    },
    [notifyError, notifySuccess, showErrorToast, showSuccessToast, successMessage]
  );

  return { execute, loading, error, data };
}

