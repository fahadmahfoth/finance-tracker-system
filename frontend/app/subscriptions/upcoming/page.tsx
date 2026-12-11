'use client';

import { useEffect, useState } from 'react';
import { recurringInvoicesAPI } from '@/lib/api';
import UpcomingSubscriptionsList from '@/components/UpcomingSubscriptionsList';
import Loading from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { usePreferences } from '@/contexts/PreferencesContext';

export default function UpcomingSubscriptionsPage() {
  const { preferences } = usePreferences();
  const [subscriptions, setSubscriptions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [days, setDays] = useState(7);

  const { execute: loadUpcoming } = useApi({ showErrorToast: true });

  useEffect(() => {
    loadData();
  }, [days]);

  const loadData = async () => {
    try {
      const data = await loadUpcoming(() => recurringInvoicesAPI.upcoming(days));
      if (data) setSubscriptions(data.results || data);
    } catch (error) {
      console.error('Error loading upcoming subscriptions:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <Loading />;
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">الاشتراكات القادمة</h1>
        <select
          value={days}
          onChange={(e) => setDays(parseInt(e.target.value))}
          className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-800 dark:text-white"
        >
          <option value={7}>خلال 7 أيام</option>
          <option value={14}>خلال 14 يوم</option>
          <option value={30}>خلال 30 يوم</option>
        </select>
      </div>

      <UpcomingSubscriptionsList
        subscriptions={subscriptions}
        currency={preferences?.currency || 'USD'}
      />
    </div>
  );
}

