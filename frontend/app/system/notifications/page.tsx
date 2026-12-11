'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { notificationsAPI } from '@/lib/api';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useLanguage } from '@/contexts/LanguageContext';
import { useFeedback } from '@/hooks/useFeedback';
import QuickPanel from '@/components/QuickPanel';
import { formatDateTime } from '@/lib/format';
import { Icon } from '@/components/Icon';

export default function NotificationsPage() {
  const router = useRouter();
  const { t, dir } = useLanguage();
  const { notifyError, notifySuccess } = useFeedback();
  const [notifications, setNotifications] = useState<any[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [filterState, setFilterState] = useState<'all' | 'unread' | 'read'>('all');
  const [typeFilter, setTypeFilter] = useState<'all' | 'success' | 'warning' | 'danger' | 'info'>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [selectedNotification, setSelectedNotification] = useState<any | null>(null);
  const [isQuickPanelOpen, setQuickPanelOpen] = useState(false);
  const unreadSummary = useMemo(() => (
    unreadCount === 1
      ? t('notifications.unread_summary_single')
      : t('notifications.unread_summary_plural', { count: unreadCount })
  ), [t, unreadCount]);

  const loadNotifications = useCallback(async () => {
    try {
      const response = await notificationsAPI.list();
      setNotifications(response.data?.results || response.data || []);
    } catch (error: any) {
      console.error('Error loading notifications:', error);
      notifyError(error, { fallbackMessage: error?.message });
      setNotifications([]);
    } finally {
      setLoading(false);
    }
  }, [notifyError]);

  const loadUnreadCount = useCallback(async () => {
    try {
      const response = await notificationsAPI.unreadCount();
      setUnreadCount(response.data?.unread_count || 0);
    } catch (error: any) {
      console.error('Error loading unread count:', error);
      notifyError(error, { toastType: 'info', fallbackMessage: error?.message });
    }
  }, [notifyError]);

  useEffect(() => {
    loadNotifications();
    loadUnreadCount();
  }, [loadNotifications, loadUnreadCount]);

  const handleMarkRead = async (id: number) => {
    try {
      await notificationsAPI.markRead(id);
      loadNotifications();
      loadUnreadCount();
      notifySuccess('messages.success.action_completed');
    } catch (error: any) {
      console.error('Error marking notification as read:', error);
      notifyError(error, { fallbackMessage: error?.message });
    }
  };

  const handleMarkAllRead = useCallback(() => {
    if (!notifications.length) return;
    setNotifications((prev) => prev.map((item) => ({ ...item, is_read: true, read_at: new Date().toISOString() })));
    setUnreadCount(0);
    notifySuccess('messages.success.action_completed');
  }, [notifications.length, notifySuccess]);

  const handleMarkAllUnread = useCallback(() => {
    if (!notifications.length) return;
    setNotifications((prev) => prev.map((item) => ({ ...item, is_read: false, read_at: null })));
    setUnreadCount(notifications.length);
    notifySuccess('messages.success.action_completed');
  }, [notifications.length, notifySuccess]);

  const openQuickPanel = useCallback(
    (notification: any) => {
      setSelectedNotification(notification);
      setQuickPanelOpen(true);
    },
    []
  );

  const closeQuickPanel = useCallback(() => {
    setQuickPanelOpen(false);
    setSelectedNotification(null);
  }, []);

  const openRelatedResource = useCallback(() => {
    const target = selectedNotification?.metadata?.related_resource;
    if (target) {
      closeQuickPanel();
      router.push(target);
    }
  }, [closeQuickPanel, router, selectedNotification]);

  const filteredNotifications = useMemo(() => {
    const keyword = searchTerm.trim().toLowerCase();

    return notifications.filter((notification) => {
      if (filterState === 'unread' && notification.is_read) {
        return false;
      }
      if (filterState === 'read' && !notification.is_read) {
        return false;
      }
      if (typeFilter !== 'all' && notification.type !== typeFilter) {
        return false;
      }
      if (keyword) {
        const haystack = `${notification.title ?? ''} ${notification.message ?? ''}`.toLowerCase();
        return haystack.includes(keyword);
      }
      return true;
    });
  }, [filterState, notifications, searchTerm, typeFilter]);

  const toggleSelection = useCallback((id: number) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((current) => current !== id) : [...prev, id]
    );
  }, []);

  const selectAllVisible = useCallback(() => {
    setSelectedIds(filteredNotifications.map((notification) => notification.id));
  }, [filteredNotifications]);

  const clearSelection = useCallback(() => {
    setSelectedIds([]);
  }, []);

  const handleBulkMarkRead = useCallback(async () => {
    if (!selectedIds.length) return;
    try {
      await Promise.all(selectedIds.map((id) => notificationsAPI.markRead(id)));
      notifySuccess('messages.success.action_completed');
      setSelectedIds([]);
      loadNotifications();
      loadUnreadCount();
    } catch (error) {
      notifyError(error);
    }
  }, [loadNotifications, loadUnreadCount, notifyError, notifySuccess, selectedIds]);

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'success':
        return 'success';
      case 'warning':
        return 'warning';
      case 'danger':
        return 'danger';
      default:
        return 'info';
    }
  };

  const getTypeStyles = (type: string) => {
    switch (type) {
      case 'success':
        return {
          card: 'border border-emerald-200 bg-emerald-50/70',
          badge: 'bg-emerald-100 text-emerald-700',
        };
      case 'warning':
        return {
          card: 'border border-amber-200 bg-amber-50/70',
          badge: 'bg-amber-100 text-amber-700',
        };
      case 'danger':
        return {
          card: 'border border-rose-200 bg-rose-50/70',
          badge: 'bg-rose-100 text-rose-700',
        };
      default:
        return {
          card: 'border border-blue-200 bg-blue-50/70',
          badge: 'bg-blue-100 text-blue-700',
        };
    }
  };

  const stats = useMemo(() => {
    const total = notifications.length;
    const unread = notifications.filter((n) => !n.is_read).length;
    const byType: Record<string, number> = notifications.reduce((acc, notification) => {
      const type = notification.type || 'info';
      acc[type] = (acc[type] || 0) + 1;
      return acc;
    }, {} as Record<string, number>);

    return {
      total,
      unread,
      success: byType.success || 0,
      warning: byType.warning || 0,
      danger: byType.danger || 0,
      info: byType.info || 0,
    };
  }, [notifications]);

  const emptyState = filteredNotifications.length === 0;
  const hasNotifications = notifications.length > 0;
  const unreadRate = hasNotifications ? Math.round((stats.unread / stats.total) * 100) : 0;
  return (
    <ErrorBoundary>
      <div className="container mx-auto px-4 py-10 max-w-6xl space-y-12">
        {/* Hero Section */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 text-white p-10">
          <div className="absolute inset-0 opacity-20">
            <div className="absolute -top-32 -right-24 h-72 w-72 rounded-full bg-white/20 blur-3xl" />
            <div className="absolute -bottom-20 left-1/3 h-64 w-64 rounded-full bg-blue-400/20 blur-3xl" />
          </div>
          <div className="relative z-10 flex flex-col gap-8 lg:flex-row lg:items-start">
            <div className="flex-1">
              <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-2 text-sm font-semibold uppercase tracking-wide text-white/90">
                {t('notifications.hero_badge')}
              </span>
              <h1 className="mt-6 text-4xl font-bold leading-tight lg:text-5xl">
                {t('notifications.hero_title', { count: stats.total })}
              </h1>
              <p className="mt-4 max-w-2xl text-lg text-white/80">{t('notifications.hero_subtitle')}</p>
              <div className="mt-8 flex flex-wrap gap-4">
                <button
                  onClick={handleMarkAllRead}
                  className="rounded-xl bg-white px-6 py-3 font-semibold text-blue-700 shadow-lg transition-all duration-200 hover:shadow-xl disabled:opacity-60"
                  disabled={!stats.unread}
                >
                  {t('notifications.mark_all_read')}
                </button>
                <button
                  onClick={handleMarkAllUnread}
                  className="rounded-xl border border-white/40 bg-white/10 px-6 py-3 font-semibold text-white transition-all duration-200 hover:bg-white/20"
                >
                  {t('notifications.mark_all_unread')}
                </button>
              </div>
            </div>
            <div className="w-full max-w-sm space-y-4 rounded-2xl border border-white/20 bg-white/10 p-6 backdrop-blur-sm">
              {[
                {
                  label: t('notifications.summary_total'),
                  value: stats.total,
                  hint: t('notifications.summary_total_hint'),
                },
                {
                  label: t('notifications.summary_unread'),
                  value: stats.unread,
                  hint: t('notifications.summary_unread_hint', { rate: `${unreadRate}%` }),
                },
                {
                  label: t('notifications.summary_types'),
                  value: (
                    <span className="inline-flex items-center gap-1">
                      {stats.success}
                      <Icon name="success" className="h-4 w-4" />
                      <span className="mx-1">·</span>
                      {stats.warning}
                      <Icon name="warning" className="h-4 w-4" />
                      <span className="mx-1">·</span>
                      {stats.danger}
                      <Icon name="close" className="h-4 w-4" />
                    </span>
                  ),
                  hint: t('notifications.summary_types_hint'),
                },
              ].map((item) => (
                <div key={item.label} className="border-b border-white/15 pb-4 last:border-none last:pb-0">
                  <p className="text-sm text-white/70">{item.label}</p>
                  <p className="mt-2 text-2xl font-semibold">{item.value}</p>
                  <p className="mt-1 text-xs text-white/60">{item.hint}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Quick Actions */}
        <section className="grid grid-cols-1 gap-8 xl:grid-cols-3">
          <div className="space-y-8 xl:col-span-2">
            <div className="rounded-2xl border border-gray-100 bg-white shadow-lg">
              <div className="flex flex-col gap-6 border-b border-gray-100 px-6 py-6 md:flex-row md:items-center md:justify-between">
                <div>
                  <h2 className="text-2xl font-semibold text-gray-900">{t('notifications.quick_actions_title')}</h2>
                  <p className="mt-2 max-w-2xl text-sm text-gray-500">{t('notifications.quick_actions_subtitle')}</p>
                </div>
              </div>
              <div className="grid grid-cols-1 gap-6 p-6 md:grid-cols-2">
                {[
                  {
                    title: t('notifications.quick_action_reports'),
                    description: t('notifications.quick_action_reports_hint'),
                    accent: 'from-blue-600 to-indigo-600',
                    icon: 'chart',
                    onClick: () => router.push('/reports'),
                  },
                  {
                    title: t('notifications.quick_action_goals'),
                    description: t('notifications.quick_action_goals_hint'),
                    accent: 'from-emerald-500 to-teal-500',
                    icon: 'goals',
                    onClick: () => router.push('/goals'),
                  },
                  {
                    title: t('notifications.quick_action_budget'),
                    description: t('notifications.quick_action_budget_hint'),
                    accent: 'from-amber-500 to-orange-500',
                    icon: 'budget',
                    onClick: () => router.push('/budget'),
                  },
                  {
                    title: t('notifications.quick_action_settings'),
                    description: t('notifications.quick_action_settings_hint'),
                    accent: 'from-purple-500 to-pink-500',
                    icon: 'settings',
                    onClick: () => router.push('/profile'),
                  },
                ].map((action) => (
                  <button
                    key={action.title}
                    onClick={action.onClick}
                    className="group flex gap-4 rounded-2xl border border-gray-100 bg-gradient-to-br from-white to-gray-50 p-5 text-left transition-all duration-200 hover:border-blue-200 hover:shadow-lg"
                  >
                    <Icon name={action.icon} className="h-6 w-6" />
        <div>
                      <p className="text-lg font-semibold text-gray-900 transition-colors group-hover:text-blue-700">
                        {action.title}
                      </p>
                      <p className="mt-2 text-sm text-gray-500">{action.description}</p>
                    </div>
                  </button>
                ))}
              </div>
            </div>

            {/* Filters */}
            <div className="flex flex-wrap items-center gap-3">
              <div className="relative flex-1 min-w-[200px] max-w-sm">
                <input
                  type="search"
                  placeholder={t('notifications.search_placeholder')}
                  value={searchTerm}
                  onChange={(event) => setSearchTerm(event.target.value)}
                  className="w-full rounded-xl border border-gray-200 bg-white px-4 py-2.5 text-sm text-gray-700 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
                <span
                  className={`pointer-events-none absolute inset-y-0 ${
                    dir === 'rtl' ? 'left-4' : 'right-4'
                  } flex items-center text-gray-400`}
                >
                  <Icon name="search" className="h-4 w-4" />
                </span>
              </div>
              {['all', 'unread', 'read'].map((state) => (
                <button
                  key={state}
                  onClick={() => setFilterState(state as typeof filterState)}
                  className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors ${
                    filterState === state
                      ? 'bg-blue-600 text-white shadow'
                      : 'bg-white text-gray-600 border border-gray-200 hover:bg-gray-50'
                  }`}
                >
                  {t(`notifications.filter.${state}`)}
                </button>
              ))}
              <div className="flex flex-wrap gap-2">
                {['all', 'success', 'warning', 'danger', 'info'].map((type) => (
                  <button
                    key={type}
                    onClick={() => setTypeFilter(type as typeof typeFilter)}
                    className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors ${
                      typeFilter === type
                        ? 'bg-indigo-600 text-white shadow'
                        : 'bg-white text-gray-600 border border-gray-200 hover:bg-gray-50'
                    }`}
                  >
                    {t(`notifications.filter_type.${type}`)}
                  </button>
                ))}
        </div>
      </div>

            {selectedIds.length > 0 && (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-blue-100 bg-blue-50 p-4 text-sm text-blue-700">
                <span>
                  {t('notifications.bulk_summary', { count: selectedIds.length })}
                </span>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={handleBulkMarkRead}
                    className="rounded-xl bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white shadow hover:bg-blue-700"
                  >
                    {t('notifications.bulk_mark_read')}
                  </button>
                  <button
                    type="button"
                    onClick={selectAllVisible}
                    className="rounded-xl border border-blue-200 px-3 py-1.5 text-xs font-semibold text-blue-700 hover:border-blue-300"
                  >
                    {t('notifications.bulk_select_all')}
                  </button>
                  <button
                    type="button"
                    onClick={clearSelection}
                    className="rounded-xl border border-transparent px-3 py-1.5 text-xs font-semibold text-blue-700 hover:underline"
                  >
                    {t('notifications.bulk_clear')}
                  </button>
                </div>
              </div>
            )}

            {/* Notifications List */}
      <div className="space-y-4">
              {emptyState ? (
                <div className="rounded-2xl border border-gray-200 bg-white p-12 text-center shadow-lg">
                  <Icon name="notifications" className="mx-auto mb-4 h-16 w-16 text-gray-300" />
                  <p className="text-lg font-semibold text-gray-600">{t('notifications.no_notifications')}</p>
                  <p className="text-sm text-gray-500">{t('notifications.all_caught_up')}</p>
          </div>
        ) : (
                filteredNotifications.map((notification: any, index: number) => {
                  const styles = getTypeStyles(notification.type || 'info');
                  return (
            <div
              key={notification.id}
                      className={`rounded-2xl bg-white p-6 shadow-lg transition-all duration-200 hover:shadow-xl ${styles.card} ${
                        !notification.is_read ? 'ring-2 ring-blue-200' : ''
              }`}
                      style={{ animationDelay: `${index * 50}ms` }}
            >
                      <div className="flex items-start justify-between">
                        <div className="flex flex-1 gap-4">
                          <div className="pt-1">
                            <input
                              type="checkbox"
                              checked={selectedIds.includes(notification.id)}
                              onChange={() => toggleSelection(notification.id)}
                              className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                              aria-label={t('notifications.bulk_checkbox_label', { title: notification.title })}
                            />
                          </div>
                          <Icon name={getTypeIcon(notification.type)} className="h-6 w-6 flex-shrink-0" />
                <div className="flex-1">
                            <div className="mb-2 flex items-center gap-2">
                              <h3 className={`text-lg ${!notification.is_read ? 'font-bold' : 'font-semibold'} text-gray-900`}>
                                {notification.title}
                              </h3>
                              {!notification.is_read && (
                                <span className="rounded-full bg-blue-600 px-2 py-0.5 text-xs font-semibold text-white">
                                  {t('notifications.new')}
                                </span>
                              )}
                              <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${styles.badge}`}>
                                {t(`notifications.type.${notification.type || 'info'}`)}
                              </span>
                </div>
                            <p className="mb-3 text-gray-700">{notification.message}</p>
                            <div className="flex flex-wrap items-center gap-3 text-xs text-gray-500">
                              <span>{formatDateTime(notification.created_at)}</span>
                              {notification.metadata?.related_resource && (
                                <button
                                  type="button"
                                  onClick={() => openQuickPanel(notification)}
                                  className="rounded-full border border-blue-100 bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-600 hover:bg-blue-100"
                                >
                                  {t('notifications.view_related')}
                                </button>
                  )}
                            </div>
                          </div>
                        </div>
                  {!notification.is_read && (
                    <button
                      onClick={() => handleMarkRead(notification.id)}
                            className="ml-4 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white shadow-md transition-colors hover:bg-blue-700 hover:shadow-lg"
                    >
                            {t('notifications.mark_read')}
                    </button>
                  )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {/* Summary Sidebar */}
          <div className="space-y-8">
            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
              <h2 className="text-xl font-semibold text-gray-900">{t('notifications.summary_title')}</h2>
              <p className="mt-2 text-sm text-gray-500">{t('notifications.summary_subtitle')}</p>
              <div className="mt-6 space-y-3 text-sm text-gray-600">
                <div className="flex items-center justify-between">
                  <span>{t('notifications.summary_total_label')}</span>
                  <span className="font-semibold text-gray-900">{stats.total}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>{t('notifications.summary_unread_label')}</span>
                  <span className="font-semibold text-blue-600">{stats.unread}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>{t('notifications.summary_success_label')}</span>
                  <span className="font-semibold text-emerald-600">{stats.success}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>{t('notifications.summary_warning_label')}</span>
                  <span className="font-semibold text-amber-600">{stats.warning}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>{t('notifications.summary_danger_label')}</span>
                  <span className="font-semibold text-rose-600">{stats.danger}</span>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-lg">
              <h2 className="text-xl font-semibold text-gray-900">{t('notifications.tips_title')}</h2>
              <p className="mt-2 text-sm text-gray-500">{t('notifications.tips_subtitle')}</p>
              <ul className="mt-4 space-y-3 text-sm text-gray-600">
                <li>{t('notifications.tip_reports')}</li>
                <li>{t('notifications.tip_filters')}</li>
                <li>{t('notifications.tip_auto')}</li>
              </ul>
            </div>
          </div>
        </section>
        <QuickPanel
          isOpen={isQuickPanelOpen}
          title={selectedNotification?.title || t('notifications.quick_panel.title')}
          onClose={closeQuickPanel}
        >
          {selectedNotification ? (
            <div className="space-y-4">
              <p className="text-sm text-gray-500">
                {t('notifications.quick_panel.timestamp', {
                  value: formatDateTime(selectedNotification.created_at),
                })}
              </p>
              <p className="rounded-2xl bg-gray-50 p-4 text-gray-700">
                {selectedNotification.message}
              </p>
              {selectedNotification.metadata?.context && (
                <div className="rounded-2xl border border-gray-200 p-4 text-sm text-gray-600">
                  <p className="font-semibold text-gray-900">
                    {t('notifications.quick_panel.context')}
                  </p>
                  <p className="mt-2 leading-relaxed">
                    {selectedNotification.metadata.context}
                  </p>
                </div>
              )}
              <div className="flex flex-wrap gap-3">
                <button
                  type="button"
                  onClick={() => handleMarkRead(selectedNotification.id)}
                  className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white shadow hover:bg-blue-700"
                >
                  {t('notifications.mark_read')}
                </button>
                {selectedNotification.metadata?.related_resource && (
                  <button
                    type="button"
                    onClick={openRelatedResource}
                    className="rounded-xl border border-gray-200 px-4 py-2 text-sm font-semibold text-gray-700 transition hover:border-blue-200 hover:text-blue-700"
                  >
                    {t('notifications.quick_panel.open_full')}
                  </button>
        )}
      </div>
    </div>
          ) : (
            <p className="text-sm text-gray-500">{t('notifications.quick_panel.subtitle')}</p>
          )}
        </QuickPanel>
      </div>
    </ErrorBoundary>
  );
}
