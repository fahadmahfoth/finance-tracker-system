'use client';

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { useRef } from 'react';
import { profileAPI } from '@/lib/api';
import { setRuntimePreferences } from '@/lib/preferences';

export type DateFormat = 'YYYY-MM-DD' | 'DD/MM/YYYY' | 'MM/DD/YYYY';

export interface UserPreferences {
  currency: string;
  timezone: string;
  dateFormat: DateFormat;
  numberFormat: string;
}

interface PreferencesContextValue {
  preferences: UserPreferences;
  loading: boolean;
  refreshPreferences: () => Promise<void>;
  updatePreferences: (prefs: Partial<UserPreferences>) => void;
}

const DEFAULT_PREFERENCES: UserPreferences = {
  currency: 'USD',
  timezone: 'UTC',
  dateFormat: 'YYYY-MM-DD',
  numberFormat: 'en-US',
};

const PreferencesContext = createContext<PreferencesContextValue | undefined>(undefined);

function persistPreferences(preferences: UserPreferences) {
  if (typeof window === 'undefined') return;
  try {
    localStorage.setItem('user_preferences', JSON.stringify(preferences));
  } catch (error) {
    console.warn('Unable to persist preferences', error);
  }
}

function loadStoredPreferences(): UserPreferences | null {
  if (typeof window === 'undefined') return null;
  try {
    const raw = localStorage.getItem('user_preferences');
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed && typeof parsed === 'object') {
      return {
        ...DEFAULT_PREFERENCES,
        ...parsed,
      };
    }
  } catch (error) {
    console.warn('Unable to load stored preferences', error);
  }
  return null;
}

export function PreferencesProvider({ children }: { children: React.ReactNode }) {
  const [preferences, setPreferences] = useState<UserPreferences>(() => {
    setRuntimePreferences(DEFAULT_PREFERENCES);
    return DEFAULT_PREFERENCES;
  });
  const [loading, setLoading] = useState<boolean>(true);

  const applyPreferences = useCallback((next: Partial<UserPreferences>) => {
    setPreferences((prev) => {
      const merged: UserPreferences = {
        ...prev,
        ...next,
      };
      setRuntimePreferences(merged);
      persistPreferences(merged);
      return merged;
    });
  }, []);

  const fetchPreferences = useCallback(async () => {
    try {
      const { data } = await profileAPI.get();
      if (data) {
        applyPreferences({
          currency: data.default_currency ?? DEFAULT_PREFERENCES.currency,
          timezone: data.timezone ?? DEFAULT_PREFERENCES.timezone,
          dateFormat: data.date_format ?? DEFAULT_PREFERENCES.dateFormat,
          numberFormat: data.number_format ?? DEFAULT_PREFERENCES.numberFormat,
        });
      }
    } catch (error) {
      // Silently ignore; fallback to stored/default preferences
    } finally {
      setLoading(false);
    }
  }, [applyPreferences]);

  const hasAppliedStoredRef = useRef(false);

  useEffect(() => {
    if (hasAppliedStoredRef.current) {
      return;
    }
    const stored = loadStoredPreferences();
    if (stored) {
      applyPreferences(stored);
    }
    hasAppliedStoredRef.current = true;
  }, [applyPreferences]);

  useEffect(() => {
    const hasToken = typeof window !== 'undefined' ? Boolean(localStorage.getItem('access_token')) : false;
    if (!hasToken) {
      setLoading(false);
      return;
    }
    fetchPreferences();
  }, [fetchPreferences]);

  const refreshPreferences = useCallback(async () => {
    setLoading(true);
    await fetchPreferences();
  }, [fetchPreferences]);

  const updatePreferences = useCallback(
    (next: Partial<UserPreferences>) => {
      applyPreferences(next);
    },
    [applyPreferences]
  );

  const value = useMemo<PreferencesContextValue>(() => ({
    preferences,
    loading,
    refreshPreferences,
    updatePreferences,
  }), [preferences, loading, refreshPreferences, updatePreferences]);

  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>;
}

export function usePreferences() {
  const context = useContext(PreferencesContext);
  if (!context) {
    throw new Error('usePreferences must be used within a PreferencesProvider');
  }
  return context;
}
