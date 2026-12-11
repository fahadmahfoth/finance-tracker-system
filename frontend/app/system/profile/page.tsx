'use client';

import Link from 'next/link';
import { useEffect, useMemo, useRef, useState, useCallback } from 'react';
import Loading from '@/components/Loading';
import { useLanguage } from '@/contexts/LanguageContext';
import { profileAPI } from '@/lib/api';
import { CURRENCIES } from '@/lib/currencies';
import { useFeedback } from '@/hooks/useFeedback';
import { usePreferences } from '@/contexts/PreferencesContext';
import { Icon } from '@/components/Icon';

const TIMEZONES = [
  { value: 'UTC', label: 'UTC' },
  { value: 'Asia/Baghdad', label: 'Asia/Baghdad' },
  { value: 'Asia/Riyadh', label: 'Asia/Riyadh' },
  { value: 'Asia/Dubai', label: 'Asia/Dubai' },
  { value: 'Africa/Cairo', label: 'Africa/Cairo' },
];

const DATE_FORMATS = [
  { value: 'YYYY-MM-DD', label: 'YYYY-MM-DD' },
  { value: 'DD/MM/YYYY', label: 'DD/MM/YYYY' },
  { value: 'MM/DD/YYYY', label: 'MM/DD/YYYY' },
];

const NUMBER_FORMATS = [
  { value: 'en-US', label: '1,234.56 (en-US)' },
  { value: 'ar-SA', label: '١٬٢٣٤٫٥٦ (ar-SA)' },
  { value: 'de-DE', label: '1.234,56 (de-DE)' },
];

interface ProfileFormState {
  username: string;
  fullName: string;
  email: string;
  role: string;
  currency: string;
  timezone: string;
  dateFormat: string;
  numberFormat: string;
  autoReportsEnabled: boolean;
  password: string;
  passwordConfirm: string;
}

const INITIAL_STATE: ProfileFormState = {
  username: '',
  fullName: '',
  email: '',
  role: 'member',
  currency: 'USD',
  timezone: 'UTC',
  dateFormat: 'YYYY-MM-DD',
  numberFormat: 'en-US',
  autoReportsEnabled: false,
  password: '',
  passwordConfirm: '',
};

export default function ProfilePage() {
  const { t, language, setLanguage } = useLanguage();
  const { updatePreferences } = usePreferences();
  const { notifyError, notifySuccess } = useFeedback();
  const [form, setForm] = useState<ProfileFormState>(INITIAL_STATE);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; message: string } | null>(
    null
  );
  const [initialUsername, setInitialUsername] = useState('');
  const [usernameStatus, setUsernameStatus] = useState<{
    state: 'idle' | 'current' | 'available' | 'unavailable' | 'invalid' | 'checking' | 'error';
    message: string;
  }>({ state: 'idle', message: '' });

  const usernameCheckTimeout = useRef<ReturnType<typeof setTimeout> | null>(null);
  const usernameAbortRef = useRef<AbortController | null>(null);
  const hasFetchedProfileRef = useRef(false);
  const isMountedRef = useRef(true);

  const scrollToSection = useCallback((id: string) => {
    const element = document.getElementById(id);
    if (element) {
      element.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, []);

  const fetchProfile = useCallback(async () => {
    if (!isMountedRef.current) {
      return;
    }

    const hasToken = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
    if (!hasToken) {
      setBanner({ type: 'error', message: t('profile.messages.requires_auth') });
      setLoading(false);
      return;
    }

    setLoading(true);

    try {
      const { data } = await profileAPI.get();
      if (!isMountedRef.current) return;

      setForm({
        username: data?.username || '',
        fullName: data?.full_name || '',
        email: data?.email || '',
        role: data?.role || 'member',
        currency: data?.default_currency || 'USD',
        timezone: data?.timezone || 'UTC',
        dateFormat: data?.date_format || 'YYYY-MM-DD',
        numberFormat: data?.number_format || 'en-US',
        autoReportsEnabled: Boolean(data?.auto_reports_enabled),
        password: '',
        passwordConfirm: '',
      });
      setInitialUsername(data?.username || '');

      if (typeof window !== 'undefined' && data?.role) {
        localStorage.setItem('user_role', (data.role || 'member').toLowerCase());
      }

      if (typeof window !== 'undefined') {
        const displayName = data?.full_name || data?.username;
        if (displayName) {
          localStorage.setItem('user_display_name', displayName);
        }
      }

      updatePreferences({
        currency: data?.default_currency,
        timezone: data?.timezone,
        dateFormat: data?.date_format,
        numberFormat: data?.number_format,
      });
    } catch (error: any) {
      if (!isMountedRef.current) return;
      const { message } = notifyError(error, { fallbackMessage: error?.message });
      setBanner({ type: 'error', message });
    } finally {
      if (isMountedRef.current) {
        setLoading(false);
      }
    }
  }, [notifyError, t, updatePreferences]);

  useEffect(() => {
    isMountedRef.current = true;
    if (!hasFetchedProfileRef.current) {
      hasFetchedProfileRef.current = true;
      fetchProfile();
    }

    return () => {
      isMountedRef.current = false;
      if (usernameCheckTimeout.current) {
        clearTimeout(usernameCheckTimeout.current);
      }
      if (usernameAbortRef.current) {
        usernameAbortRef.current.abort();
      }
    };
  }, [fetchProfile]);

  const currencyOptions = useMemo(
    () =>
      CURRENCIES.map((currency) => ({
        value: currency.code,
        label: `${currency.code} — ${currency.name}`,
      })),
    []
  );

  const roleLabel = useMemo(() => {
    const key = `profile.role.${form.role?.toLowerCase()}`;
    const translated = t(key);
    return translated === key ? form.role : translated;
  }, [form.role, t]);

  const completionRate = useMemo(() => {
    const fields: (keyof ProfileFormState)[] = [
      'username',
      'fullName',
      'email',
      'currency',
      'timezone',
      'dateFormat',
      'numberFormat',
    ];
    const filled = fields.reduce((count, field) => {
      const value = String(form[field] ?? '').trim();
      return value ? count + 1 : count;
    }, 0);
    return Math.round((filled / fields.length) * 100);
  }, [form]);

  const heroName = useMemo(() => {
    return form.fullName?.trim() || form.username?.trim() || t('profile.hero_fallback');
  }, [form.fullName, form.username, t]);

  const heroStats = useMemo(
    () => [
      {
        label: t('profile.stats.role'),
        value: roleLabel || '—',
        hint: t('profile.stats.role_hint'),
      },
      {
        label: t('profile.stats.currency'),
        value: form.currency || 'USD',
        hint: t('profile.stats.currency_hint', { timezone: form.timezone || 'UTC' }),
      },
      {
        label: t('profile.stats.completion'),
        value: `${completionRate}%`,
        hint: t('profile.stats.completion_hint'),
      },
    ],
    [completionRate, form.currency, form.timezone, roleLabel, t]
  );

  type QuickAction =
    | {
        type: 'button';
        title: string;
        description: string;
        icon: string;
        accent: string;
        onClick: () => void;
      }
    | {
        type: 'link';
        title: string;
        description: string;
        icon: string;
        accent: string;
        href: string;
      };

  const quickActions: QuickAction[] = useMemo(
    () => [
      {
        type: 'button',
        title: t('profile.quick_action_security'),
        description: t('profile.quick_action_security_hint'),
        icon: 'password',
        accent: 'from-blue-600 to-indigo-600',
        onClick: () => scrollToSection('security-section'),
      },
      {
        type: 'button',
        title: t('profile.quick_action_preferences'),
        description: t('profile.quick_action_preferences_hint'),
        icon: 'settings',
        accent: 'from-emerald-500 to-teal-500',
        onClick: () => scrollToSection('preferences-section'),
      },
      {
        type: 'link',
        title: t('profile.quick_action_notifications'),
        description: t('profile.quick_action_notifications_hint'),
        icon: 'notifications',
        accent: 'from-amber-500 to-orange-500',
        href: '/notifications',
      },
      {
        type: 'link',
        title: t('profile.quick_action_guide'),
        description: t('profile.quick_action_guide_hint'),
        icon: 'guide',
        accent: 'from-purple-500 to-pink-500',
        href: '/guide',
      },
    ],
    [scrollToSection, t]
  );

  const insights = useMemo(() => {
    const list: string[] = [];
    list.push(t('profile.insights.identity', { role: roleLabel || t('profile.role_label') }));
    if (!form.autoReportsEnabled) {
      list.push(t('profile.insights.enable_reports'));
    }
    list.push(
      language === 'ar'
        ? t('profile.insights.language_ar')
        : t('profile.insights.language_en')
    );
    list.push(t('profile.insights.security'));
    return list;
  }, [form.autoReportsEnabled, language, roleLabel, t]);

  const accountSummary = useMemo(
    () => [
      {
        label: t('profile.summary_items.username'),
        value: form.username || '—',
      },
      {
        label: t('profile.summary_items.email'),
        value: form.email || '—',
      },
      {
        label: t('profile.summary_items.timezone'),
        value: form.timezone || 'UTC',
      },
      {
        label: t('profile.summary_items.language'),
        value: language === 'ar' ? t('profile.language_ar') : t('profile.language_en'),
      },
    ],
    [form.email, form.timezone, form.username, language, t]
  );

  const handleChange = (field: keyof ProfileFormState, value: string | boolean) => {
    setForm((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  useEffect(() => {
    if (loading) return;

    const currentRaw = form.username || '';
    const current = currentRaw.trim();

    if (!current) {
      setUsernameStatus({ state: 'invalid', message: t('profile.username_required') });
      return;
    }

    if (!/^[a-zA-Z][a-zA-Z0-9_]{2,31}$/.test(current)) {
      setUsernameStatus({ state: 'invalid', message: t('profile.username_invalid') });
      return;
    }

    if (usernameCheckTimeout.current) {
      clearTimeout(usernameCheckTimeout.current);
    }

    if (usernameAbortRef.current) {
      usernameAbortRef.current.abort();
      usernameAbortRef.current = null;
    }

    if (current.toLowerCase() === initialUsername.toLowerCase()) {
      setUsernameStatus({ state: 'current', message: t('profile.username_current') });
      return;
    }

    setUsernameStatus({ state: 'checking', message: t('profile.username_checking') });

    usernameCheckTimeout.current = setTimeout(async () => {
      const controller = new AbortController();
      usernameAbortRef.current = controller;
      try {
        const { data } = await profileAPI.checkUsername(current, controller.signal);
        if (controller.signal.aborted) return;
        if (data?.available) {
          setUsernameStatus({ state: 'available', message: t('profile.username_available') });
        } else {
          setUsernameStatus({ state: 'unavailable', message: t('profile.username_unavailable') });
        }
      } catch (error: any) {
        if (controller.signal.aborted) return;
        const translated = t('profile.username_error');
        setUsernameStatus({ state: 'error', message: error?.message || translated });
      }
    }, 400);

    return () => {
      if (usernameCheckTimeout.current) {
        clearTimeout(usernameCheckTimeout.current);
      }
    };
  }, [form.username, initialUsername, loading, t]);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (usernameStatus.state === 'invalid' || usernameStatus.state === 'unavailable' || usernameStatus.state === 'error') {
      const { message } = notifyError(null, { key: 'profile.error_username_unavailable' });
      setBanner({ type: 'error', message });
      return;
    }

    if (usernameStatus.state === 'checking') {
      const { message } = notifyError(null, { key: 'profile.error_username_pending' });
      setBanner({ type: 'error', message });
      return;
    }

    if (form.password && form.password.length < 8) {
      const { message } = notifyError(null, { key: 'profile.error_password_length' });
      setBanner({ type: 'error', message });
      return;
    }

    if (form.password !== form.passwordConfirm) {
      const { message } = notifyError(null, { key: 'profile.error_password_mismatch' });
      setBanner({ type: 'error', message });
      return;
    }

    setSaving(true);
    setBanner(null);

    try {
      const payload: Record<string, unknown> = {
        username: form.username,
        full_name: form.fullName,
        email: form.email,
        default_currency: form.currency,
        timezone: form.timezone,
        date_format: form.dateFormat,
        number_format: form.numberFormat,
        auto_reports_enabled: form.autoReportsEnabled,
      };

      const trimmedPassword = form.password.trim();
      if (trimmedPassword) {
        payload.password = trimmedPassword;
      }

      const { data } = await profileAPI.update(payload);

      setForm((prev) => ({
        ...prev,
        username: data?.username ?? prev.username,
        fullName: data?.full_name ?? prev.fullName,
        email: data?.email ?? prev.email,
        role: data?.role ?? prev.role,
        currency: data?.default_currency ?? prev.currency,
        timezone: data?.timezone ?? prev.timezone,
        dateFormat: data?.date_format ?? prev.dateFormat,
        numberFormat: data?.number_format ?? prev.numberFormat,
        autoReportsEnabled:
          typeof data?.auto_reports_enabled !== 'undefined'
            ? Boolean(data?.auto_reports_enabled)
            : prev.autoReportsEnabled,
        password: '',
        passwordConfirm: '',
      }));
      const updatedUsername = (data?.username ?? form.username) || '';
      setInitialUsername(updatedUsername.trim());

      if (trimmedPassword) {
        const message = notifySuccess('profile.success_password');
        setBanner({ type: 'success', message });
      } else {
        const message = notifySuccess('profile.success');
        setBanner({ type: 'success', message });
      }
      if (typeof window !== 'undefined') {
        const displayName = data?.full_name || data?.username;
        if (displayName) {
          localStorage.setItem('user_display_name', displayName);
        }
      }
      updatePreferences({
        currency: data?.default_currency,
        timezone: data?.timezone,
        dateFormat: data?.date_format,
        numberFormat: data?.number_format,
      });
    } catch (error: any) {
      const { message } = notifyError(error, { fallbackMessage: error?.message });
      setBanner({ type: 'error', message });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gray-50">
        <Loading />
      </div>
    );
  }

  return (
    <div className="bg-gray-50 min-h-screen">
      <div className="container mx-auto px-4 py-10 max-w-6xl space-y-12">
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 text-white p-10">
          <div className="absolute inset-0 opacity-20">
            <div className="absolute -top-32 -right-24 h-72 w-72 rounded-full bg-white/20 blur-3xl" />
            <div className="absolute -bottom-20 left-1/3 h-64 w-64 rounded-full bg-blue-400/20 blur-3xl" />
          </div>
          <div className="relative z-10 flex flex-col gap-8 lg:flex-row lg:items-start">
            <div className="flex-1">
              <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-2 text-sm font-semibold uppercase tracking-wide text-white/90">
                {t('profile.hero_badge')}
              </span>
              <h1 className="mt-6 text-4xl font-bold leading-tight lg:text-5xl">
                {t('profile.hero_title', { name: heroName })}
              </h1>
              <p className="mt-4 max-w-2xl text-lg text-white/80">{t('profile.hero_subtitle')}</p>
              <div className="mt-8 flex flex-wrap gap-4">
                <button
                  type="button"
                  onClick={() => scrollToSection('profile-form')}
                  className="rounded-xl bg-white px-6 py-3 font-semibold text-blue-700 shadow-lg transition-all duration-200 hover:shadow-xl"
                >
                  {t('profile.hero_primary_cta')}
                </button>
                <Link
                  href="/guide"
                  className="rounded-xl border border-white/40 bg-white/10 px-6 py-3 font-semibold text-white transition-all duration-200 hover:bg-white/20"
                >
                  {t('profile.hero_secondary_cta')}
                </Link>
              </div>
            </div>
            <div className="w-full max-w-sm space-y-4 rounded-2xl border border-white/20 bg-white/10 p-6 backdrop-blur-sm">
              {heroStats.map((stat) => (
                <div key={stat.label} className="border-b border-white/15 pb-4 last:border-none last:pb-0">
                  <p className="text-sm text-white/70">{stat.label}</p>
                  <p className="mt-2 text-2xl font-semibold">{stat.value}</p>
                  <p className="mt-1 text-xs text-white/60">{stat.hint}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="rounded-2xl border border-gray-100 bg-white shadow-lg">
          <div className="flex flex-col gap-6 border-b border-gray-100 px-6 py-6 md:flex-row md:items-center md:justify-between">
            <div>
              <h2 className="text-2xl font-semibold text-gray-900">{t('profile.quick_actions_title')}</h2>
              <p className="mt-2 max-w-2xl text-sm text-gray-500">{t('profile.quick_actions_subtitle')}</p>
            </div>
          </div>
          <div className="grid grid-cols-1 gap-6 p-6 md:grid-cols-2">
            {quickActions.map((action) =>
              action.type === 'link' ? (
                <Link
                  key={action.title}
                  href={action.href}
                  className="group flex gap-4 rounded-2xl border border-gray-100 bg-gradient-to-br from-white to-gray-50 p-5 text-left transition-all duration-200 hover:border-blue-200 hover:shadow-lg"
                >
                  <span className={`flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl bg-gradient-to-br ${action.accent} text-white text-lg`}>
                    <Icon name={action.icon} className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="text-lg font-semibold text-gray-900 transition-colors group-hover:text-blue-700">
                      {action.title}
                    </p>
                    <p className="mt-2 text-sm text-gray-500">{action.description}</p>
                  </div>
                </Link>
              ) : (
                <button
                  key={action.title}
                  type="button"
                  onClick={action.onClick}
                  className="group flex gap-4 rounded-2xl border border-gray-100 bg-gradient-to-br from-white to-gray-50 p-5 text-left transition-all duration-200 hover:border-blue-200 hover:shadow-lg"
                >
                  <span className={`flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl bg-gradient-to-br ${action.accent} text-white text-lg`}>
                    <Icon name={action.icon} className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="text-lg font-semibold text-gray-900 transition-colors group-hover:text-blue-700">
                      {action.title}
                    </p>
                    <p className="mt-2 text-sm text-gray-500">{action.description}</p>
                  </div>
                </button>
              )
            )}
          </div>
        </section>

        {banner && (
          <div
            className={`mb-6 rounded-xl border px-4 py-3 shadow-sm flex items-center gap-3 text-sm ${
              banner.type === 'success'
                ? 'border-green-200 bg-green-50 text-green-800'
                : 'border-red-200 bg-red-50 text-red-800'
            }`}
          >
            <span className="text-lg">
              <Icon name={banner.type === 'success' ? 'success' : 'warning'} className="h-5 w-5" />
            </span>
            <span>{banner.message}</span>
            <button
              type="button"
              onClick={() => setBanner(null)}
              className="ml-auto text-xs font-semibold uppercase tracking-wide text-gray-500 hover:text-gray-700"
            >
              {t('common.close')}
            </button>
          </div>
        )}

        <section className="grid grid-cols-1 gap-8 xl:grid-cols-3">
          <div className="space-y-8 xl:col-span-2">
            <form id="profile-form" onSubmit={handleSubmit} className="space-y-8">
              <section id="personal-section" className="bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
                <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-4">
                  <h2 className="text-2xl font-semibold text-gray-900">
                    {t('profile.personal_information')}
                  </h2>
                  {form.role && (
                    <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 text-blue-700 text-sm font-medium">
                      {t('profile.role_label')}
                      <span className="font-semibold">{roleLabel}</span>
                    </span>
                  )}
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.username')} <span className="text-red-500">*</span>
                    </label>
                    <input
                      type="text"
                      value={form.username}
                      onChange={(event) => handleChange('username', event.target.value)}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                      required
                    />
                    <p className="text-xs text-gray-500 mt-2">{t('profile.username_helper')}</p>
                    {usernameStatus.message && (
                      <p
                        className={`mt-2 text-xs font-semibold ${
                          usernameStatus.state === 'available' || usernameStatus.state === 'current'
                            ? 'text-green-600'
                            : usernameStatus.state === 'checking'
                            ? 'text-blue-600'
                            : 'text-red-600'
                        }`}
                      >
                        {usernameStatus.message}
                      </p>
                    )}
                  </div>
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.full_name')} <span className="text-red-500">*</span>
                    </label>
                    <input
                      type="text"
                      value={form.fullName}
                      onChange={(event) => handleChange('fullName', event.target.value)}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                      required
                    />
                  </div>
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.email')} <span className="text-red-500">*</span>
                    </label>
                    <input
                      type="email"
                      value={form.email}
                      onChange={(event) => handleChange('email', event.target.value)}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                      required
                    />
                  </div>
                </div>
              </section>

              <section id="preferences-section" className="bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
                <h2 className="text-2xl font-semibold text-gray-900 mb-4">
                  {t('profile.preferences')}
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.language_label')}
                    </label>
                    <select
                      value={language}
                      onChange={(event) => setLanguage(event.target.value as 'ar' | 'en')}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    >
                      <option value="ar">{t('profile.language_ar')}</option>
                      <option value="en">{t('profile.language_en')}</option>
                    </select>
                  </div>
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.default_currency')}
                    </label>
                    <select
                      value={form.currency}
                      onChange={(event) => handleChange('currency', event.target.value)}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    >
                      {currencyOptions.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                    <p className="text-xs text-gray-500 mt-2">
                      {t('profile.default_currency_helper')}
                    </p>
                  </div>
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.timezone')}
                    </label>
                    <select
                      value={form.timezone}
                      onChange={(event) => handleChange('timezone', event.target.value)}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    >
                      {TIMEZONES.map((zone) => (
                        <option key={zone.value} value={zone.value}>
                          {zone.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.date_format')}
                    </label>
                    <select
                      value={form.dateFormat}
                      onChange={(event) => handleChange('dateFormat', event.target.value)}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    >
                      {DATE_FORMATS.map((format) => (
                        <option key={format.value} value={format.value}>
                          {format.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.number_format')}
                    </label>
                    <select
                      value={form.numberFormat}
                      onChange={(event) => handleChange('numberFormat', event.target.value)}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                    >
                      {NUMBER_FORMATS.map((format) => (
                        <option key={format.value} value={format.value}>
                          {format.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="md:col-span-2">
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.auto_reports')}
                    </label>
                    <div className="flex items-center justify-between bg-gray-50 border border-gray-200 rounded-xl px-4 py-3">
                      <div>
                        <p className="text-sm font-semibold text-gray-900">
                          {form.autoReportsEnabled
                            ? t('profile.auto_reports_enabled')
                            : t('profile.auto_reports_disabled')}
                        </p>
                        <p className="text-xs text-gray-500">
                          {form.autoReportsEnabled
                            ? t('profile.auto_reports_enabled_hint')
                            : t('profile.auto_reports_disabled_hint')}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() =>
                          handleChange('autoReportsEnabled', !form.autoReportsEnabled)
                        }
                        className={`px-4 py-2 rounded-xl text-sm font-semibold transition-colors ${
                          form.autoReportsEnabled
                            ? 'bg-blue-600 text-white hover:bg-blue-700'
                            : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                        }`}
                      >
                        {form.autoReportsEnabled ? t('common.disable') : t('common.enable')}
                      </button>
                    </div>
                  </div>
                </div>
              </section>

              <section id="security-section" className="bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
                <h2 className="text-2xl font-semibold text-gray-900 mb-4">
                  {t('profile.security')}
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.password')}
                    </label>
                    <input
                      type="password"
                      value={form.password}
                      onChange={(event) => handleChange('password', event.target.value)}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                      placeholder="••••••••"
                    />
                    <p className="text-xs text-gray-500 mt-2">
                      {t('profile.password_placeholder')}
                    </p>
                  </div>
                  <div>
                    <label className="block mb-2 text-sm font-semibold text-gray-700">
                      {t('profile.password_confirmation')}
                    </label>
                    <input
                      type="password"
                      value={form.passwordConfirm}
                      onChange={(event) => handleChange('passwordConfirm', event.target.value)}
                      className="w-full border-2 border-gray-200 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                      placeholder="••••••••"
                    />
                    <p className="text-xs text-gray-500 mt-2">
                      {t('profile.password_confirmation_placeholder')}
                    </p>
                  </div>
                </div>
              </section>

              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={saving}
                  className="px-6 py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed"
                >
                  {saving ? t('profile.saving') : t('profile.save_changes')}
                </button>
              </div>
            </form>
          </div>

          <aside className="space-y-8">
            <div className="rounded-2xl border border-gray-200 bg-white p-6 shadow-lg">
              <h2 className="text-xl font-semibold text-gray-900">{t('profile.insights_title')}</h2>
              <p className="mt-2 text-sm text-gray-500">{t('profile.insights_subtitle')}</p>
              <ul className="mt-4 space-y-3 text-sm text-gray-600">
                {insights.map((item) => (
                  <li key={item} className="flex items-start gap-3">
                    <span className="mt-1 inline-flex h-2 w-2 flex-shrink-0 rounded-full bg-blue-500" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-2xl border border-gray-200 bg-white p-6 shadow-lg">
              <h2 className="text-xl font-semibold text-gray-900">{t('profile.summary_title')}</h2>
              <p className="mt-2 text-sm text-gray-500">{t('profile.summary_subtitle')}</p>
              <div className="mt-4 space-y-3 text-sm text-gray-600">
                {accountSummary.map((item) => (
                  <div key={item.label} className="flex items-center justify-between">
                    <span>{item.label}</span>
                    <span className="font-semibold text-gray-900">{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          </aside>
        </section>
      </div>
    </div>
  );
}

